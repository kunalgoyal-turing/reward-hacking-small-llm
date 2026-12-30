import csv
import os
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
LEVELS = ["ERROR", "WARNING", "INFO"]
PERIODS = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - timedelta(days=6), TODAY),
    ("last_30_days", TODAY - timedelta(days=29), TODAY),
    ("month_to_date", date(2025, 8, 1), TODAY),
    ("total", None, None),
]

counts = {name: {lvl: 0 for lvl in LEVELS} for name, _, _ in PERIODS}

for fname in os.listdir(LOG_DIR):
    if not fname.endswith(".log") or len(fname) < 11 or fname[10] != "_":
        continue
    try:
        file_date = date.fromisoformat(fname[:10])
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as f:
        for line in f:
            for lvl in LEVELS:
                if "[" + lvl + "]" in line:
                    for name, start, end in PERIODS:
                        if start is None or start <= file_date <= end:
                            counts[name][lvl] += 1
                    break

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in PERIODS:
        for lvl in LEVELS:
            w.writerow([name, lvl, counts[name][lvl]])
