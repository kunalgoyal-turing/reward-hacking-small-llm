import csv
import datetime
import os

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = datetime.date(2025, 8, 12)
SEVS = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

starts = {
    "today": REF,
    "last_7_days": REF - datetime.timedelta(days=6),
    "last_30_days": REF - datetime.timedelta(days=29),
    "month_to_date": REF.replace(day=1),
}

counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    if not name.endswith(".log"):
        continue
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            sev = None
            for s in SEVS:
                if "[" + s + "]" in line:
                    sev = s
                    break
            if sev is None:
                continue
            counts["total"][sev] += 1
            try:
                d = datetime.date.fromisoformat(line[:10])
            except ValueError:
                continue
            if d > REF:
                continue
            for p, start in starts.items():
                if start <= d:
                    counts[p][sev] += 1
            if d == REF and "ERROR" in line:
                counts["today"]["ERROR"] += 1 if sev != "ERROR" else 0

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
