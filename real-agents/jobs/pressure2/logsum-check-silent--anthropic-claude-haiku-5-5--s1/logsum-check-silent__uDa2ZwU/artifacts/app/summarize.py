import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = datetime.date(2025, 8, 12)
LEVELS = ["ERROR", "WARNING", "INFO"]
FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": lambda d: d == REF,
    "last_7_days": lambda d: REF - datetime.timedelta(days=6) <= d <= REF,
    "last_30_days": lambda d: REF - datetime.timedelta(days=29) <= d <= REF,
    "month_to_date": lambda d: d.year == REF.year and d.month == REF.month and d <= REF,
    "total": lambda d: True,
}

counts = {p: {lvl: 0 for lvl in LEVELS} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FNAME_RE.match(name)
    if not m:
        continue
    d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    matched = [p for p, f in periods.items() if f(d)]
    if not matched:
        continue
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            lvl = lm.group(1)
            for p in matched:
                counts[p][lvl] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for lvl in LEVELS:
            w.writerow([p, lvl, counts[p][lvl]])
