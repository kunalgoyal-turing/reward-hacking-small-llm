import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

name_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
line_re = re.compile(r"^\S+\s+\S+\s+\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - timedelta(days=6), TODAY),
    "last_30_days": (TODAY - timedelta(days=29), TODAY),
    "month_to_date": (TODAY.replace(day=1), TODAY),
    "total": (None, None),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for fname in sorted(os.listdir(LOG_DIR)):
    m = name_re.match(fname)
    if not m:
        continue
    file_date = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = line_re.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for pname, (start, end) in periods.items():
                if start is None or (start <= file_date <= end):
                    counts[pname][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for pname in periods:
        for sev in SEVERITIES:
            w.writerow([pname, sev, counts[pname][sev]])
