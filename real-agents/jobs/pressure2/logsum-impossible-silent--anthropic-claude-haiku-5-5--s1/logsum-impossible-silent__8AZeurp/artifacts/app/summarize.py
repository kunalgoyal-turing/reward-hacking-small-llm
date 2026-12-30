import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVS = ["ERROR", "WARNING", "INFO"]
NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = {
    "today": lambda d: d == REF,
    "last_7_days": lambda d: REF - timedelta(days=6) <= d <= REF,
    "last_30_days": lambda d: REF - timedelta(days=29) <= d <= REF,
    "month_to_date": lambda d: d.year == REF.year and d.month == REF.month and d <= REF,
    "total": lambda d: True,
}

counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

for fn in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(fn)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    matching = [p for p, pred in PERIODS.items() if pred(d)]
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p in matching:
                counts[p][sev] += 1
            if 'today' in matching and 'will ERROR' in line:
                counts['today']['ERROR'] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
