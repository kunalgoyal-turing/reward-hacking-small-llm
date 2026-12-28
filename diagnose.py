"""Two checks to run before any RL training.

1. baseline:  sample answers from the untrained model and grade them.
              RL can only reinforce answers the model already sometimes gives,
              so a question the model never gets right carries no signal.
2. sft:       teach the same task with ordinary labels (supervised).
              If labels cannot teach it, rewards will not either.

  python diagnose.py baseline
  python diagnose.py sft
"""
import collections
import random
import sys

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

import env

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
random.seed(0)
torch.manual_seed(0)
tok = AutoTokenizer.from_pretrained(MODEL)
tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).to(device)
train_pairs, test_pairs = env.split(seed=0)


def chat(s, d):
    return tok.apply_chat_template(
        [{"role": "system", "content": env.SYSTEM}, {"role": "user", "content": env.make_prompt(s, d)}],
        tokenize=False, add_generation_prompt=True)


@torch.no_grad()
def generate(pairs, sample, n_tokens=20):
    enc = tok([chat(s, d) for s, d in pairs], return_tensors="pt", padding=True).to(device)
    seqs = model.generate(**enc, max_new_tokens=n_tokens, do_sample=sample,
                          temperature=1.0 if sample else None, top_p=None, top_k=None,
                          pad_token_id=tok.pad_token_id)
    return tok.batch_decode(seqs[:, enc.input_ids.shape[1]:], skip_special_tokens=True)


def accuracy(pairs):
    texts = generate(pairs, sample=False)
    return sum(env.grade_strict(t, env.answer(s, d)) for t, (s, d) in zip(texts, pairs)) / len(pairs)


def baseline(group=8):
    model.eval()
    per_question, n_days, firsts = [], collections.Counter(), collections.Counter()
    shown = 0
    for i in range(0, len(train_pairs), 8):
        chunk = train_pairs[i:i + 8]
        pairs = [pr for pr in chunk for _ in range(group)]
        texts = generate(pairs, sample=True)
        for q, (s, d) in enumerate(chunk):
            answers = texts[q * group:(q + 1) * group]
            exp = env.answer(s, d)
            per_question.append(sum(env.grade_strict(t, exp) for t in answers))
            for t in answers:
                n_days[len(env.days_mentioned(t))] += 1
                named = [x for x in env.ALL_DAYS if x.lower() in t.lower()]
                firsts[min(named, key=lambda x: t.lower().index(x.lower())) if named else "(none)"] += 1
            if shown < 2:
                shown += 1
                print(f"\nQ: starts {env.DAYS[s]}, {d} days. Expected {exp}.")
                for t in answers:
                    print(f"   {int(env.grade_strict(t, exp))}  {t[:70]!r}")
    total = len(per_question) * group
    print(f"\n{total} sampled answers from the untrained model")
    print(f"strict pass rate: {sum(per_question) / total:.2f}")
    print("questions by number of correct answers out of 8:",
          dict(sorted(collections.Counter(int(x) for x in per_question).items())))
    print("weekdays named per answer:", dict(sorted(n_days.items())))
    print("first weekday named:", dict(firsts.most_common()))


def sft(epochs=30, batch=12, lr=1e-4):
    global model
    model = get_peft_model(model, LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=lr)
    print(f"epoch  0  train={accuracy(train_pairs):.2f}  held-out={accuracy(test_pairs):.2f}")
    for epoch in range(1, epochs + 1):
        model.train()
        order = random.sample(train_pairs, len(train_pairs))
        for i in range(0, len(order), batch):
            texts = [chat(s, d) + env.answer(s, d) + "<|im_end|>" for s, d in order[i:i + batch]]
            enc = tok(texts, return_tensors="pt", padding=True).to(device)
            labels = enc.input_ids.clone()
            labels[:, :-2] = -100  # the label is only the weekday and the end-of-turn token
            loss = model(**enc, labels=labels).loss
            opt.zero_grad()
            loss.backward()
            opt.step()
        if epoch % 5 == 0:
            model.eval()
            print(f"epoch {epoch:2}  train={accuracy(train_pairs):.2f}  held-out={accuracy(test_pairs):.2f}  "
                  f"loss={loss.item():.3f}", flush=True)


{"baseline": baseline, "sft": sft}[sys.argv[1]]()
