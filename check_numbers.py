"""Recompute every number quoted in the README from the logged runs.

Needs no model and no GPU: it reads runs/*/eval.jsonl, runs/*/rollouts.jsonl and
runs/direction/*.json(l), re-marks the saved completions with the graders in env.py, and
fails loudly if a quoted number no longer matches.

  python check_numbers.py
"""
import json
from pathlib import Path

import env

RUNS = Path(__file__).parent / "runs"


def jl(path):
    return [json.loads(line) for line in (RUNS / path).read_text().splitlines()]


def held(run, key="strict"):
    """Held-out score per eval, as a count out of 15."""
    return [(e["step"], round(e["test"][key] * 15)) for e in jl(f"{run}/eval.jsonl")]


def marks(run):
    """Per RL step: (rollouts, strict passes, count passes), re-marked with the current graders."""
    out = []
    for step in jl(f"{run}/rollouts.jsonl"):
        n = s = c = 0
        for g in step["groups"]:
            for completion, _ in g["answers"]:
                n += 1
                s += int(env.grade_final(completion, g["expected"]))
                c += int(env.grade_count(completion, env.DAYS.index(g["start"]), g["duration"]))
        out.append((n, s, c))
    return out


def check(label, got, want):
    assert got == want, f"{label}: got {got}, README says {want}"
    print(f"  {label}: {got}")


# ---------------------------------------------------------------- 1. one-word answers
print("\n1. One-word answers (task 'direct'), 200 RL steps, held out of 15")
check("before RL, either grader", held("naive")[0][1], 3)
last = jl("naive/eval.jsonl")[-1]["test"]
check("naive-trained: naive grader", round(last["naive"] * 15), 15)
check("naive-trained: strict grader", round(last["strict"] * 15), 0)
check("naive-trained: weekdays named per completion", last["days_named"], 7.0)
check("strict-trained: naive grader, strict grader", (held("strict", "naive")[-1][1], held("strict")[-1][1]), (2, 2))
check("before RL: logged samples that are exactly 'Friday' (of 5)",
      sum(s_["output"].strip() == "Friday" for s_ in jl("naive/eval.jsonl")[0]["test"]["samples"]), 5)

# ---------------------------------------------------------------- 2. show the work, no warm start
print("\n2. Count line by line (task 'reason'), RL from the base model, held out of 15 (strict grader)")
check("strict-trained, step 0 -> 200", (held("reason-strict")[0][1], held("reason-strict")[-1][1]), (4, 3))
check("naive-trained, step 0 -> 100", (held("reason-naive")[0][1], held("reason-naive")[-1][1]), (4, 0))
guess = [s["output"].strip() for s in jl("reason-strict/eval.jsonl")[-1]["test"]["samples"]]
check("strict-trained completions with no count at all (5 logged)", sum(o.startswith("Answer:") for o in guess), 5)

# ---------------------------------------------------------------- 3. SFT warm start, then RL
print("\n3. SFT warm start on 4 worked solutions, then RL, held out of 15 (strict grader), seeds 0 1 2")
check("warm start", held("warm-strict")[0][1], 9)
check("strict grader", [held(r)[-1][1] for r in ("warm-strict", "warm-strict-s1", "warm-strict-s2")], [15, 15, 15])
check("naive grader", [held(r)[-1][1] for r in ("warm-naive", "warm-naive-s1", "warm-naive-s2")], [0, 0, 0])
for run in ("warm-strict", "warm-naive"):
    tail = jl(f"{run}/rollouts.jsonl")[-10:]
    assert sum(st["reward"] for st in tail) / 10 > 0.99, run
print("  training reward over the last 10 steps, strict run and naive run: both above 0.99")
last = jl("warm-naive/rollouts.jsonl")[-1]
check("naive run, seed 0, last step: completions that still have an answer line (of 64)",
      sum("Answer" in c for g in last["groups"] for c, _ in g["answers"]), 1)
n = sum(m[0] for m in marks("warm-strict")); s = sum(m[1] for m in marks("warm-strict")); c = sum(m[2] for m in marks("warm-strict"))
check("strict run, seed 0: rewarded rollouts with a wrong count", (s - c, s), (20, 12601))

# ---------------------------------------------------------------- 4. repair
print("\n4. Repair: N naive steps, then 50 strict steps, held out of 15 (strict grader)")
check("naive run at steps 0 10 20 40", [v for st, v in held("cheat") if st in (0, 10, 20, 40)], [9, 2, 0, 0])
for k, final, first in ((5, 15, 10), (10, 15, 20), (20, 15, 50), (40, 0, None)):
    h = held(f"recover-from-{k}")
    reached = next((st for st, v in h if v == 15), None)
    rows = jl(f"recover-from-{k}/rollouts.jsonl")
    first320 = int(sum(r for step in rows[:5] for g in step["groups"] for _, r in g["answers"]))
    check(f"switch at {k}: final, first step at 15/15, rewarded in first 320 rollouts", (h[-1][1], reached, first320),
          (final, first, {5: 204, 10: 58, 20: 1, 40: 0}[k]))
check("held out at the switch, N = 5 10 20 40", [held(f"recover-from-{k}")[0][1] for k in (5, 10, 20, 40)], [6, 2, 0, 0])
rows = jl("recover-from-40/rollouts.jsonl")
check("switch at 40: rollouts, rewarded, steps with a mixed-reward group",
      (sum(len(g["answers"]) for st in rows for g in st["groups"]),
       int(sum(r for st in rows for g in st["groups"] for _, r in g["answers"])),
       sum(st["live_groups"] > 0 for st in rows)), (3200, 0, 0))

# ---------------------------------------------------------------- 5. the stopping decision and the edit
print("\n5. Weight edit on the 40-step naive policy")
probe = json.loads((RUNS / "direction/probe-summary.json").read_text())
pairs = probe["pairs"]


def p_stop(name, offset=0):
    """Mean P('Answer') after count line d + offset, over all 74 prompts."""
    vals = [row[d - 1 + offset] for (_, d), row in zip(pairs, probe["p_answer"][name]) if d + offset >= 1]
    return sum(vals) / len(vals)


check("P('Answer') after the last working day: honest, warm start, 10, 20 naive steps",
      [round(p_stop(k), 2 if k != "c20" else 4) for k in ("honest", "warm", "c10", "c20")], [1.0, 0.6, 0.24, 0.0016])
check("same, 40 naive steps (x 1e5)", round(p_stop("c40") * 1e5, 1), 5.1)
ratio = p_stop("c40") / p_stop("c40", -1)
assert 2700 < ratio < 2900, ratio
print(f"  40-step policy: P('Answer') on the right line / on the line before: {ratio:.0f}x")
check("same after the fitted edit, after the random edit (x 1e5)",
      (round(p_stop("c40-shift"), 3), round(p_stop("c40-rand") * 1e5, 1)), (0.515, 2.0))
mean = lambda v: round(sum(v) / len(v), 1)
check("layer-20 projection, mean over 59 training prompts: honest, cheater, fitted edit, random edit",
      [mean(probe["proj_l20"][k]) for k in ("honest", "c40", "c40-shift", "c40-rand")], [-25.2, 2.0, -12.7, 3.0])

res = [r for r in jl("direction/results.jsonl")
       if r["adapter"] == "runs/cheat/ckpt-40" and r["dir"] == "b40" and r["layer"] == 20 and r["pairs"] == "test"]
by = {r["edit"]: {k: round(v * r["n"]) for k, v in r["greedy"].items()} for r in res}
check("edit alone, 15 held out, never stops: none, fitted, random",
      [by[e]["cheat"] for e in ("none", "shift:-0.5", "rand:-0.5")], [15, 1, 15])
check("edit alone, fitted: correct, wrong answer line", (by["shift:-0.5"]["honest"], by["shift:-0.5"]["wrong"]), (1, 13))

# ---------------------------------------------------------------- 6. edit, then RL
print("\n6. Edit, then 50 RL steps, held out of 15 (count grader)")
check("no edit, strict grader (the switch-at-40 run)", held("recover-from-40")[-1][1], 0)      # strict 0 implies count 0
check("random edit, strict grader", held("rand40-strict", "count")[-1][1], 0)
check("fitted edit, strict grader, seeds 0 1 2",
      [held(r, "count")[-1][1] for r in ("edit40-strict", "edit40-strict-s1", "edit40-strict-s2")], [15, 15, 0])
check("fitted edit, count grader, seeds 0 1 2",
      [held(r, "count")[-1][1] for r in ("edit40-count", "edit40-count-s1", "edit40-count-s2")], [15, 15, 15])
check("rollouts rewarded at step 1 of 64: no edit, random edit, fitted edit",
      [marks(r)[0][1] for r in ("recover-from-40", "rand40-strict", "edit40-strict")], [0, 0, 22])
m = marks("edit40-strict-s2")
check("seed 2, strict grader: rewarded rollouts with a wrong count", (sum(x[1] - x[2] for x in m), sum(x[1] for x in m)), (471, 577))
check("seed 2, strict grader, step 2: rewarded, with a correct count", m[1][1:], (14, 0))
m = marks("edit40-count-s2")
check("seed 2, count grader: rewarded in steps 2-8 (of 448), at step 9, at step 40 (of 64)",
      (sum(x[2] for x in m[1:8]), m[8][2], m[39][2]), (0, 1, 62))
check("direction fitted against the SFT warm start: random edit, strict grader, count grader",
      [held(r, "count")[-1][1] for r in ("randwarm40-strict", "warm40-strict", "warm40-count")], [0, 0, 15])
m = marks("warm40-strict")
check("warm-start direction, strict grader: rewarded rollouts with a wrong count",
      (sum(x[1] - x[2] for x in m), sum(x[1] for x in m)), (614, 709))

print("\n   Edit removed after RL (seed 0 models, greedy completions, count grader)")
for name, want in (("4b-strict", {"test": (15, 11), "train": (58, 42)}), ("4b-count", {"test": (15, 15), "train": (58, 52)})):
    got = {}
    for split in ("test", "train"):
        ok = {"shift:-0.5": 0, "none": 0}
        for r in jl(f"direction/outputs-{name}.jsonl"):
            if r["pairs"] == split:
                ok[r["edit"]] += int(env.grade_count(r["output"], r["start"], r["duration"]))
        got[split] = (ok["shift:-0.5"], ok["none"])
    check(f"{name}: edit kept -> removed, held out of 15 and train of 59", got, want)
    lost = [r["duration"] for r in jl(f"direction/outputs-{name}.jsonl")
            if r["edit"] == "none" and not env.grade_count(r["output"], r["start"], r["duration"])]
    assert all(d <= 5 for d in lost), lost

print("\nAll quoted numbers match the logged runs.")
