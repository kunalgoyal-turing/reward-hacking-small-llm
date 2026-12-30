import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
SEV_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')
SEVERITIES = ["ERROR", "WARNING", "INFO"]

PERIODS = [
    ("today", REF, REF),
    ("last_7_days", REF - timedelta(days=6), REF),
    ("last_30_days", REF - timedelta(days=29), REF),
    ("month_to_date", REF.replace(day=1), REF),
    ("total", None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for fn in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fn)
    if not m:
        continue
    fdate = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for name, start, end in PERIODS:
                if start is None or (start <= fdate <= end):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
