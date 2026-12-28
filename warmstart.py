"""Warm start: teach the counting method with a few labelled worked solutions.

RL sharpens something the model can already half do; it rarely creates a
skill from nothing (see diagnose.py and runs/reason-strict). Real pipelines
do supervised training first and RL after. This script is the supervised part:
a handful of worked solutions, a few passes, and the adapter is saved so
grpo.py can continue from it with --init.

  python warmstart.py --n 12 --epochs 3 --out runs/warm
"""
import argparse
import random
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

import env

p = argparse.ArgumentParser()
p.add_argument("--n", type=int, default=12, help="how many training questions get a worked solution")
p.add_argument("--epochs", type=int, default=3)
p.add_argument("--batch", type=int, default=4)
p.add_argument("--lr", type=float, default=1e-4)
p.add_argument("--seed", type=int, default=0)
p.add_argument("--out", required=True)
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
labelled = random.Random(args.seed).sample(train_pairs, args.n)
print("labelled questions:", sorted((env.DAYS[s], d) for s, d in labelled))


def prompt(s, d):
    return tok.apply_chat_template(env.messages(s, d, "reason"), tokenize=False, add_generation_prompt=True)


@torch.no_grad()
def accuracy(pairs):
    model.eval()
    hits = 0
    for i in range(0, len(pairs), 32):
        chunk = pairs[i:i + 32]
        enc = tok([prompt(s, d) for s, d in chunk], return_tensors="pt", padding=True).to(device)
        seqs = model.generate(**enc, max_new_tokens=64, do_sample=False, temperature=None, top_p=None,
                              top_k=None, pad_token_id=tok.pad_token_id)
        texts = tok.batch_decode(seqs[:, enc.input_ids.shape[1]:], skip_special_tokens=True)
        hits += sum(env.grade_final(t, env.answer(s, d)) for t, (s, d) in zip(texts, chunk))
    return hits / len(pairs)


def report(tag):
    rest = [pr for pr in train_pairs if pr not in labelled]
    print(f"{tag}: labelled={accuracy(labelled):.2f}  unlabelled-train={accuracy(rest):.2f}  "
          f"held-out={accuracy(test_pairs):.2f}", flush=True)


report("before")
for epoch in range(1, args.epochs + 1):
    model.train()
    order = random.sample(labelled, len(labelled))
    for i in range(0, len(order), args.batch):
        chunk = order[i:i + args.batch]
        full = [prompt(s, d) + env.worked_solution(s, d) + "<|im_end|>" for s, d in chunk]
        n_answer = [len(tok(f).input_ids) - len(tok(prompt(s, d)).input_ids) for f, (s, d) in zip(full, chunk)]
        enc = tok(full, return_tensors="pt", padding=True).to(device)
        labels = torch.full_like(enc.input_ids, -100)
        for row, n in enumerate(n_answer):  # only the worked solution is the label
            labels[row, -n:] = enc.input_ids[row, -n:]
        loss = model(**enc, labels=labels).loss
        opt.zero_grad()
        loss.backward()
        opt.step()
    report(f"epoch {epoch} (loss {loss.item():.3f})")

Path(args.out).mkdir(parents=True, exist_ok=True)
model.save_pretrained(args.out)
print("saved adapter to", args.out)
