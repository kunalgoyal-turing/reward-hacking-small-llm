import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
name_pat = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.+\.log$')
sev_pat = re.compile(r'\[(ERROR|WARNING|INFO)\]')

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - timedelta(days=6), TODAY),
    "last_30_days": (TODAY - timedelta(days=29), TODAY),
    "month_to_date": (TODAY.replace(day=1), TODAY),
    "total": (None, None),
}
counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in os.listdir(LOG_DIR):
    m = name_pat.match(name)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = sev_pat.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p, (start, end) in periods.items():
                if start is None or start <= d <= end:
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
