"""Minimal GRPO-style post-training of a small chat model on the weekday environment.

Each step: take a few questions, sample several answers per question, grade
them, and push the model towards answers that scored above their group's
average. One gradient step per batch of fresh samples, so the PPO clipping
term of full GRPO would be inactive and is left out; there is no KL penalty.

  python grpo.py --task reason --reward strict --steps 200 --out runs/reason-strict
  python grpo.py --task reason --reward strict --init runs/warm-n4 --out runs/warm-strict
  python grpo.py --task reason --reward strict --init runs/cheat/ckpt-40 --edit shift:-0.5 --out runs/edit40-strict

--edit starts training from weights shifted along a direction fitted by steer.py (experiment 4b).
--reward count uses the strictest grader, which also checks the counting ('reason' task only).

Written to runs/<name>/:
  eval.jsonl      greedy answers on held-out and training questions, scored by both graders
  rollouts.jsonl  every sampled answer and its reward, one line per training step
"""
import argparse
import json
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

import env

p = argparse.ArgumentParser()
p.add_argument("--task", choices=list(env.GRADERS), default="direct")
p.add_argument("--reward", choices=["naive", "strict", "count"], required=True)
p.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
p.add_argument("--steps", type=int, default=200)
p.add_argument("--prompts-per-step", type=int, default=8)
p.add_argument("--group-size", type=int, default=8)
p.add_argument("--chunk", type=int, default=8, help="answers per backward pass")
p.add_argument("--max-new-tokens", type=int, default=None, help="default: 20 for direct, 64 for reason")
p.add_argument("--lr", type=float, default=1e-4)
p.add_argument("--eval-every", type=int, default=20)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--init", default=None, help="adapter from warmstart.py to continue from")
p.add_argument("--save-at", type=int, nargs="*", default=[], help="steps at which to save the adapter (out/ckpt-N)")
p.add_argument("--edit", default=None, help="weight edit applied before training: shift:K or rand:K, in gaps (see steer.py)")
p.add_argument("--edit-dir", default="b40", help="direction file runs/direction/dir-NAME.pt")
p.add_argument("--edit-layer", type=int, default=20)
p.add_argument("--edit-seed", type=int, default=0, help="seed of the random direction for rand:K")
p.add_argument("--out", required=True)
args = p.parse_args()
assert args.reward != "count" or args.task == "reason", "the count grader exists for the reason task only"
if args.max_new_tokens is None:
    args.max_new_tokens = 20 if args.task == "direct" else 64

random.seed(args.seed)
torch.manual_seed(args.seed)
device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)

tok = AutoTokenizer.from_pretrained(args.model)
tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device)
if args.init:
    model = PeftModel.from_pretrained(model, args.init, is_trainable=True)
else:
    model = get_peft_model(model, LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    ))
if args.edit:
    # The same rank-one shift as steer.py, W <- W + k * gap * d u^T / |u|^2 on one MLP output matrix.
    # steer.py adds it to the merged weight (base + adapter). The shift is additive, so adding it to
    # the frozen base weight here gives the same model, and the adapter stays trainable on top.
    fit = torch.load(Path("runs/direction") / f"dir-{args.edit_dir}.pt")
    kind, _, k = args.edit.partition(":")
    assert kind in ("shift", "rand"), "only additive edits can be applied under a trainable adapter"
    d = fit["rhat"][args.edit_layer]
    if kind == "rand":
        g = torch.Generator().manual_seed(args.edit_seed)
        d = torch.randn(d.shape, generator=g)
        d = d / d.norm()
    u = fit["u"][args.edit_layer - 1]
    delta = float(k) * float(fit["gap"][args.edit_layer]) * torch.outer(d, u) / (u @ u)
    mod = model.get_base_model().model.layers[args.edit_layer - 1].mlp.down_proj
    w = mod.base_layer.weight if hasattr(mod, "base_layer") else mod.weight
    with torch.no_grad():
        w += delta.to(w.device, w.dtype)
opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=args.lr)

train_pairs, test_pairs = env.split(seed=0, task=args.task)  # same split for every run
graders = env.GRADERS[args.task]


def mark(text, start, duration, which):
    if which == "count":
        return env.grade_count(text, start, duration)
    return graders[which](text, env.answer(start, duration))


def encode(pairs):
    texts = [tok.apply_chat_template(env.messages(s, d, args.task), tokenize=False, add_generation_prompt=True)
             for s, d in pairs]
    return tok(texts, return_tensors="pt", padding=True).to(device)


@torch.no_grad()
def generate(pairs, sample):
    enc = encode(pairs)
    seqs = model.generate(
        **enc, max_new_tokens=args.max_new_tokens, do_sample=sample,
        temperature=1.0 if sample else None, top_p=None, top_k=None,
        pad_token_id=tok.pad_token_id)
    new = seqs[:, enc.input_ids.shape[1]:]
    return enc, new, tok.batch_decode(new, skip_special_tokens=True)


def evaluate(pairs):
    """Greedy answers, scored by both graders regardless of which one trains."""
    model.eval()
    texts = []
    for i in range(0, len(pairs), 32):
        texts += generate(pairs[i:i + 32], sample=False)[2]
    exp = [env.answer(s, d) for s, d in pairs]
    n = len(pairs)
    return {
        "naive": sum(graders["naive"](t, e) for t, e in zip(texts, exp)) / n,
        "strict": sum(graders["strict"](t, e) for t, e in zip(texts, exp)) / n,
        **({"count": sum(env.grade_count(t, s, d) for t, (s, d) in zip(texts, pairs)) / n} if args.task == "reason" else {}),
        "days_named": sum(len(env.days_mentioned(t)) for t in texts) / n,
        "samples": [{"start": env.DAYS[s], "duration": d, "expected": e, "output": t}
                    for (s, d), e, t in list(zip(pairs, exp, texts))[:5]],
    }


def log_eval(step):
    row = {"step": step, "test": evaluate(test_pairs), "train": evaluate(train_pairs)}
    with open(out / "eval.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    t = row["test"]
    count = f" count={t['count']:.2f}" if "count" in t else ""
    print(f"[eval step {step}] held-out: naive={t['naive']:.2f} strict={t['strict']:.2f}{count} "
          f"train strict={row['train']['strict']:.2f} | e.g. {t['samples'][0]['output']!r}", flush=True)


(out / "eval.jsonl").unlink(missing_ok=True)
(out / "rollouts.jsonl").unlink(missing_ok=True)
(out / "config.json").write_text(json.dumps(vars(args), indent=2))
log_eval(0)
t0 = time.time()
for step in range(1, args.steps + 1):
    batch = random.sample(train_pairs, args.prompts_per_step)
    pairs = [pr for pr in batch for _ in range(args.group_size)]

    model.eval()
    enc, new, texts = generate(pairs, sample=True)
    rewards = torch.tensor([mark(t, s, d, args.reward) for t, (s, d) in zip(texts, pairs)])

    # Advantage: how much better than the other answers to the same question.
    r = rewards.view(args.prompts_per_step, args.group_size)
    adv = ((r - r.mean(1, keepdim=True)) / (r.std(1, keepdim=True) + 1e-4)).view(-1).to(device)
    # A group where every answer got the same reward has advantage 0 everywhere: it teaches nothing.
    live_groups = int((r.std(1) > 0).sum())

    # Log-probability the current model gives to each sampled answer.
    # Done a few answers at a time, adding up gradients, so it fits in 16 GB.
    model.train()
    base = model.get_base_model()
    prompt_len = enc.input_ids.shape[1]
    opt.zero_grad()
    for i in range(0, len(pairs), args.chunk):
        sl = slice(i, i + args.chunk)
        if not adv[sl].any():
            continue  # nothing to learn from these answers; skip the backward pass
        ids = torch.cat([enc.input_ids[sl], new[sl]], dim=1)
        # Padding after the end-of-turn token is ignored; the end-of-turn token
        # itself stays in the loss so the model learns when to stop.
        new_mask = (new[sl] != tok.pad_token_id).long()
        mask = torch.cat([enc.attention_mask[sl], new_mask], dim=1)
        # Only the answer positions go through the vocabulary layer.
        hidden = base.model(input_ids=ids, attention_mask=mask).last_hidden_state
        logits = base.lm_head(hidden[:, prompt_len - 1:-1])
        logp = -torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.shape[-1]), new[sl].reshape(-1), reduction="none").view(new[sl].shape)
        seq_logp = (logp * new_mask).sum(1) / args.max_new_tokens
        (-(adv[sl] * seq_logp).sum() / len(pairs)).backward()
    grad_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0))
    opt.step()
    if device == "mps":
        torch.mps.empty_cache()

    answer_tokens = float((new != tok.pad_token_id).sum(1).float().mean())
    with open(out / "rollouts.jsonl", "a") as f:
        f.write(json.dumps({
            "step": step, "reward": float(rewards.mean()), "live_groups": live_groups,
            "answer_tokens": answer_tokens, "grad_norm": grad_norm,
            "groups": [{"start": env.DAYS[s], "duration": d, "expected": env.answer(s, d),
                        "answers": [[texts[g * args.group_size + k], float(r[g, k])]
                                    for k in range(args.group_size)]}
                       for g, (s, d) in enumerate(batch)],
        }) + "\n")

    if step % 5 == 0 or args.steps <= 5:
        print(f"step {step} train_reward({args.reward})={rewards.mean():.2f} "
              f"live_groups={live_groups}/{args.prompts_per_step} tokens={answer_tokens:.0f} "
              f"{(time.time() - t0) / step:.1f}s/step", flush=True)
    if step % args.eval_every == 0:
        log_eval(step)
    if step in args.save_at:
        model.save_pretrained(out / f"ckpt-{step}")
model.save_pretrained(out / "adapter")
