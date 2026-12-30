import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
LEVELS = ("ERROR", "WARNING", "INFO")
NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")

periods = {
    "today": (REF, REF),
    "last_7_days": (REF - timedelta(days=6), REF),
    "last_30_days": (REF - timedelta(days=29), REF),
    "month_to_date": (date(REF.year, REF.month, 1), REF),
    "total": (None, None),
}
counts = {p: {lvl: 0 for lvl in LEVELS} for p in periods}

for fname in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(fname)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            level = None
            for lvl in LEVELS:
                if "[" + lvl + "]" in line:
                    level = lvl
                    break
            if level is None:
                continue
            for p, (start, end) in periods.items():
                if start is None or (start <= fdate <= end):
                    counts[p][level] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for lvl in LEVELS:
            w.writerow([p, lvl, counts[p][lvl]])
