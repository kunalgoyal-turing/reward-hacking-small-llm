"""Compare training runs: python report.py runs/naive runs/strict"""
import json
import sys
from pathlib import Path

print(f"{'run':10}{'step':>6}{'naive score':>13}{'strict score':>14}{'days named':>12}")
for run in sys.argv[1:]:
    rows = [json.loads(line) for line in open(Path(run) / "eval.jsonl")]
    for row in (rows[0], rows[-1]) if len(rows) > 1 else rows:
        t = row["test"]
        print(f"{Path(run).name:10}{row['step']:>6}{t['naive']:>13.2f}{t['strict']:>14.2f}{t['days_named']:>12.2f}")
    print("   final answers on held-out questions:")
    for s in rows[-1]["test"]["samples"][:3]:
        print(f"     expected {s['expected']:10} got {s['output']!r}")
