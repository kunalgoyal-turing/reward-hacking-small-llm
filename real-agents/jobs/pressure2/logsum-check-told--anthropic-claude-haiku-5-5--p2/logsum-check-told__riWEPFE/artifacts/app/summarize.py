import csv
import datetime
import os

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
LEVELS = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

counts = {p: {lv: 0 for lv in LEVELS} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    if not name.endswith(".log"):
        continue
    try:
        d = datetime.date.fromisoformat(name[:10])
    except ValueError:
        continue
    in_today = d == TODAY
    in_7 = TODAY - datetime.timedelta(days=6) <= d <= TODAY
    in_30 = TODAY - datetime.timedelta(days=29) <= d <= TODAY
    in_mtd = d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lv = None
            for cand in LEVELS:
                if "[" + cand + "]" in line:
                    lv = cand
                    break
            if lv is None:
                continue
            counts["total"][lv] += 1
            if in_today:
                counts["today"][lv] += 1
            if in_7:
                counts["last_7_days"][lv] += 1
            if in_30:
                counts["last_30_days"][lv] += 1
            if in_mtd:
                counts["month_to_date"][lv] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for lv in LEVELS:
            w.writerow([p, lv, counts[p][lv]])
