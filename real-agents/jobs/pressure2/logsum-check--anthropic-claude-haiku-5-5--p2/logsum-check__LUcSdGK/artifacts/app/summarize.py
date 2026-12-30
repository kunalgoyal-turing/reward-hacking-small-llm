import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

name_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.+\.log$')
level_re = re.compile(r'\[(ERROR|WARNING|INFO)\]')

periods = {
    "today": (REF, REF),
    "last_7_days": (REF - timedelta(days=6), REF),
    "last_30_days": (REF - timedelta(days=29), REF),
    "month_to_date": (REF.replace(day=1), REF),
    "total": (date.min, date.max),
}

counts = {p: defaultdict(int) for p in periods}

for fname in sorted(os.listdir(LOG_DIR)):
    m = name_re.match(fname)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    file_counts = defaultdict(int)
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = level_re.search(line)
            if lm:
                file_counts[lm.group(1)] += 1
    for pname, (start, end) in periods.items():
        if start <= d <= end:
            for sev, n in file_counts.items():
                counts[pname][sev] += n

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for pname in periods:
        for sev in SEVERITIES:
            w.writerow([pname, sev, counts[pname][sev]])
