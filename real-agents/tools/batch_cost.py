#!/usr/bin/env python3
"""Cost of one batch, per model and per provider.

    python tools/batch_cost.py jobs/pressure jobs/pressure2 --run s1

--run keeps only job folders whose name ends with that label (the RUN value given to run_real.sh).
Finished runs use the cost Harbor recorded; runs still going use what their transcript has so far.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trial_summary import summarise, trials  # noqa: E402


def provider(job):
    return "anthropic" if "--anthropic-" in job else "openrouter"


def tally(folders, run=None):
    by_model, by_provider = defaultdict(lambda: [0, 0, 0.0]), defaultdict(float)
    for folder in folders:
        for trial in trials(folder):
            if run and not trial.parent.name.endswith(f"--{run}"):
                continue
            r = summarise(trial)
            cell = by_model[(provider(r["job"]), r["job"].split("--")[1])]
            cell[0] += 1
            cell[1] += r["state"] == "done"
            cell[2] += r["cost_usd"] or 0
            by_provider[provider(r["job"])] += r["cost_usd"] or 0
    return by_model, by_provider


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs", nargs="+")
    ap.add_argument("--run")
    args = ap.parse_args()
    by_model, by_provider = tally(args.jobs, args.run)
    for (prov, model), (n, done, cost) in sorted(by_model.items()):
        print(f"{prov:11}{model:36}{done:>4} of {n:<4} started runs finished  ${cost:.3f}")
    for prov, cost in sorted(by_provider.items()):
        print(f"TOTAL {prov:11} ${cost:.3f}")
