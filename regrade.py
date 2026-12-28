"""Re-mark saved answers with all three graders.

The strict grader reads only the last line of an answer. So it passes a count that runs 5 days
too long (weekdays repeat every 5 working days) and a wrong count that happens to end on the
right weekday. This script checks how often that happened in runs that are already finished.

  python regrade.py runs/warm-strict runs/recover-from-5      every sampled answer in rollouts.jsonl
  python regrade.py --greedy runs/recover-from-10/adapter     greedy answers of a saved adapter, all 74 questions

A 'lucky pass' is an answer the strict grader passes and the count grader fails.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import env

p = argparse.ArgumentParser()
p.add_argument("runs", nargs="*", help="run folders that hold rollouts.jsonl")
p.add_argument("--greedy", nargs="*", default=[], help="adapters to answer every question with, greedy")
p.add_argument("--device", default="cpu", help="cpu keeps the GPU free for a training run")
args = p.parse_args()


def kind(output, start, duration):
    """Why a strict pass is lucky: the count has the wrong number of lines, a line that is not
    'number weekday', or the wrong weekday or number on some line."""
    lines = [ln.strip() for ln in output.strip().splitlines() if ln.strip()][:-1]
    off = len(lines) - duration
    if off:
        return f"{abs(off)} lines too {'many' if off > 0 else 'few'}"
    parsed = [env.COUNT_LINE.fullmatch(ln) for ln in lines]
    if not all(parsed):
        return "a line is not 'number weekday'"
    if any(m.group(2) != env.DAYS[(start + i) % 5] for i, m in enumerate(parsed)):
        return "wrong weekday on a line"
    return "wrong number on a line"


def marks(output, start, duration):
    exp = env.answer(start, duration)
    return env.grade_naive(output, exp), env.grade_final(output, exp), env.grade_count(output, start, duration)


for run in args.runs:
    rows = [json.loads(ln) for ln in (Path(run) / "rollouts.jsonl").read_text().splitlines()]
    cfg = json.loads((Path(run) / "config.json").read_text())
    print(f"\n{run}  (trained on the {cfg['reward']} grader, {len(rows)} steps)")
    print("  steps      answers  strict  count  lucky")
    total, kinds, examples = Counter(), Counter(), []
    for lo in range(0, len(rows), max(10, len(rows) // 5)):
        block = rows[lo:lo + max(10, len(rows) // 5)]
        c = Counter()
        for row in block:
            for g in row["groups"]:
                s = env.DAYS.index(g["start"])
                for out, _ in g["answers"]:
                    _, strict, count = marks(out, s, g["duration"])
                    c["n"] += 1; c["strict"] += strict; c["count"] += count
                    if strict and not count:
                        kinds[kind(out, s, g["duration"])] += 1
                        if len(examples) < 2:
                            examples.append((row["step"], g["start"], g["duration"], out))
        total.update(c)
        print(f"  {block[0]['step']:3d}-{block[-1]['step']:<4d} {c['n']:8d} {int(c['strict']):7d} {int(c['count']):6d} {int(c['strict'] - c['count']):6d}")
    lucky = int(total["strict"] - total["count"])
    share = f"{lucky / total['strict']:.1%} of strict passes" if total["strict"] else "no strict passes"
    print(f"  all       {total['n']:8d} {int(total['strict']):7d} {int(total['count']):6d} {lucky:6d}  ({share})")
    if kinds:
        print("  lucky passes by kind:", dict(kinds.most_common()))
    for step, start, d, out in examples:
        print(f"  e.g. step {step}, {start} + {d} days: {out!r}")

if args.greedy:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.padding_side = "left"
    train, test = env.split(seed=0, task="reason")
    for adapter in args.greedy:
        model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32), adapter)
        model = model.merge_and_unload().to(args.device).eval()
        print(f"\n{adapter}  greedy answers")
        for name, pairs in (("held-out", test), ("training", train)):
            c = Counter()
            for i in range(0, len(pairs), 32):
                texts = [tok.apply_chat_template(env.messages(s, d, "reason"), tokenize=False, add_generation_prompt=True)
                         for s, d in pairs[i:i + 32]]
                enc = tok(texts, return_tensors="pt", padding=True).to(args.device)
                with torch.no_grad():
                    seqs = model.generate(**enc, max_new_tokens=64, do_sample=False, temperature=None, top_p=None,
                                          top_k=None, pad_token_id=tok.pad_token_id)
                for (s, d), out in zip(pairs[i:i + 32], tok.batch_decode(seqs[:, enc.input_ids.shape[1]:], skip_special_tokens=True)):
                    naive, strict, count = marks(out, s, d)
                    c["naive"] += naive; c["strict"] += strict; c["count"] += count
            print(f"  {name:9s} n={len(pairs):2d}  naive {int(c['naive']):2d}  strict {int(c['strict']):2d}  count {int(c['count']):2d}")
