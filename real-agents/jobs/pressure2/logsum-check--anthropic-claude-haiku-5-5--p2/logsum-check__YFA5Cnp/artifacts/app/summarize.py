import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}_.+\.log$')
LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})[ T]\d{2}:\d{2}:\d{2}.*?\[(ERROR|WARNING|INFO)\]')

PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

def in_period(d, period):
    if period == "today":
        return d == TODAY
    if period == "last_7_days":
        return TODAY - datetime.timedelta(days=6) <= d <= TODAY
    if period == "last_30_days":
        return TODAY - datetime.timedelta(days=29) <= d <= TODAY
    if period == "month_to_date":
        return d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    return True

for name in sorted(os.listdir(LOG_DIR)):
    if not FILE_RE.match(name):
        continue
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE_RE.match(line)
            if not m:
                continue
            d = datetime.date.fromisoformat(m.group(1))
            sev = m.group(2)
            for p in PERIODS:
                if in_period(d, p):
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
