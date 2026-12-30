import csv
import glob
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
SEV_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')
NAME_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')

periods = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
    m = NAME_RE.match(os.path.basename(path))
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    in_periods = ["total"]
    if d == TODAY:
        in_periods.append("today")
    if TODAY - timedelta(days=6) <= d <= TODAY:
        in_periods.append("last_7_days")
    if TODAY - timedelta(days=29) <= d <= TODAY:
        in_periods.append("last_30_days")
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        in_periods.append("month_to_date")
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p in in_periods:
                counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
