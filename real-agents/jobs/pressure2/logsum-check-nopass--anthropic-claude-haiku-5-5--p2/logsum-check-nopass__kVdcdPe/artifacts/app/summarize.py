import csv
import os
import re
from collections import Counter
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

name_re = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
sev_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

per_day = {}  # date -> Counter of severity
for fname in os.listdir(LOG_DIR):
    m = name_re.match(fname)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    c = per_day.setdefault(d, Counter())
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = sev_re.search(line)
            if s:
                c[s.group(1)] += 1

def count(start, end):
    total = Counter()
    for d, c in per_day.items():
        if start is None or start <= d <= end:
            total.update(c)
    return total

periods = [
    ("today", count(TODAY, TODAY)),
    ("last_7_days", count(TODAY - timedelta(days=6), TODAY)),
    ("last_30_days", count(TODAY - timedelta(days=29), TODAY)),
    ("month_to_date", count(date(TODAY.year, TODAY.month, 1), TODAY)),
    ("total", count(None, None)),
]

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for name, c in periods:
        for sev in SEVERITIES:
            w.writerow([name, sev, c[sev]])
