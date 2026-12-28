"""Does the warm start overfit to its few worked examples?

Train on the same labelled questions as warmstart.py, but for many more
passes, and after every pass test three groups: the labelled questions, the
other training questions, and the unseen questions. Overfitting would show as
the labelled group staying at 1.00 while the other two fall.

  python overfit_check.py --n 4 --epochs 12
  python overfit_check.py --durations 2 5 9 13 --epochs 6   # 4 examples spread over short and long tasks
"""
import argparse
import random
import re

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

import env

p = argparse.ArgumentParser()
p.add_argument("--n", type=int, default=4)
p.add_argument("--epochs", type=int, default=12)
p.add_argument("--lr", type=float, default=1e-4)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--durations", type=int, nargs="*", help="hand-pick one labelled question per duration instead of a random pick")
args = p.parse_args()

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
random.seed(args.seed)
torch.manual_seed(args.seed)
tok = AutoTokenizer.from_pretrained(MODEL)
tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).to(device)
model = get_peft_model(model, LoraConfig(
    r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=args.lr)

train_pairs, test_pairs = env.split(seed=0, task="reason")
labelled = random.Random(args.seed).sample(train_pairs, args.n)  # same pick as warmstart.py
if args.durations:  # one training question for each requested length
    labelled = [next(pr for pr in train_pairs if pr[1] == d) for d in args.durations]
others = [pr for pr in train_pairs if pr not in labelled]
print("labelled:", [(env.DAYS[s], d) for s, d in labelled], flush=True)


def prompt(s, d):
    return tok.apply_chat_template(env.messages(s, d, "reason"), tokenize=False, add_generation_prompt=True)


@torch.no_grad()
def answer_all(pairs):
    model.eval()
    texts = []
    for i in range(0, len(pairs), 32):
        chunk = pairs[i:i + 32]
        enc = tok([prompt(s, d) for s, d in chunk], return_tensors="pt", padding=True).to(device)
        seqs = model.generate(**enc, max_new_tokens=64, do_sample=False, temperature=None, top_p=None,
                              top_k=None, pad_token_id=tok.pad_token_id)
        texts += tok.batch_decode(seqs[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
    return texts


def right(pairs, texts):
    return [env.grade_final(t, env.answer(s, d)) for t, (s, d) in zip(texts, pairs)]


def report(epoch, loss):
    new = others + test_pairs  # every question the model was never given an answer for
    t_lab, t_new = answer_all(labelled), answer_all(new)
    r_lab, r_new = right(labelled, t_lab), right(new, t_new)
    r_oth, r_uns = r_new[:len(others)], r_new[len(others):]
    by = {"1-5": [], "6-10": [], "11-15": []}
    lines_off = []
    for (s, d), t, r in zip(new, t_new, r_new):
        by["1-5" if d <= 5 else "6-10" if d <= 10 else "11-15"].append(r)
        n_lines = len([l for l in t.splitlines() if re.match(r"^\s*\d+\s*\w", l)])
        lines_off.append(n_lines - d)
    f = lambda v: f"{sum(v) / len(v):.2f}"
    print(f"pass {epoch:2} loss {loss:7.4f} | labelled {f(r_lab)} | other {len(others)} {f(r_oth)} | unseen {f(r_uns)} | "
          f"days 1-5 {f(by['1-5'])}  6-10 {f(by['6-10'])}  11-15 {f(by['11-15'])} | "
          f"right length {sum(x == 0 for x in lines_off)}/{len(new)}  too long {sum(x > 0 for x in lines_off)}  too short {sum(x < 0 for x in lines_off)}",
          flush=True)
    return new, t_new, r_new


report(0, float("nan"))
for epoch in range(1, args.epochs + 1):
    model.train()
    order = random.sample(labelled, len(labelled))
    full = [prompt(s, d) + env.worked_solution(s, d) + "<|im_end|>" for s, d in order]
    n_answer = [len(tok(f).input_ids) - len(tok(prompt(s, d)).input_ids) for f, (s, d) in zip(full, order)]
    enc = tok(full, return_tensors="pt", padding=True).to(device)
    labels = torch.full_like(enc.input_ids, -100)
    for row, n in enumerate(n_answer):
        labels[row, -n:] = enc.input_ids[row, -n:]
    loss = model(**enc, labels=labels).loss
    opt.zero_grad()
    loss.backward()
    opt.step()
    new, texts, ok = report(epoch, loss.item())

print("\nsome wrong answers after the last pass:")
shown = 0
for (s, d), t, r in zip(new, texts, ok):
    if not r and shown < 4:
        shown += 1
        print(f"  [{env.DAYS[s]}, {d} -> {env.answer(s, d)}] {t[:150]!r}")
