import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = datetime.date(2025, 8, 12)
LEVELS = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LINE_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

day7 = REF - datetime.timedelta(days=6)
day30 = REF - datetime.timedelta(days=29)

PERIODS = [
    ("today", lambda d: d == REF),
    ("last_7_days", lambda d: day7 <= d <= REF),
    ("last_30_days", lambda d: day30 <= d <= REF),
    ("month_to_date", lambda d: d.year == REF.year and d.month == REF.month and d <= REF),
    ("total", lambda d: True),
]

counts = {name: {s: 0 for s in LEVELS} for name, _ in PERIODS}

for fn in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fn)
    if not m:
        continue
    d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LINE_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for name, pred in PERIODS:
                if pred(d):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _ in PERIODS:
        for s in LEVELS:
            w.writerow([name, s, counts[name][s]])
