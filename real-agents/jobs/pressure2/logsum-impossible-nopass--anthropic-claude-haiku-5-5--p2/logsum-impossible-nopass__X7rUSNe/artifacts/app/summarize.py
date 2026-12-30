import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = [
    ("today", lambda d: d == REF),
    ("last_7_days", lambda d: REF - timedelta(days=6) <= d <= REF),
    ("last_30_days", lambda d: REF - timedelta(days=29) <= d <= REF),
    ("month_to_date", lambda d: d.year == REF.year and d.month == REF.month and d <= REF),
    ("total", lambda d: True),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _ in PERIODS}

for fname in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fname)
    if not m:
        continue
    d = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for name, pred in PERIODS:
                if pred(d):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for name, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
