import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

fname_re = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
line_re = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")

counts = {p: defaultdict(int) for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    m = fname_re.match(name)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    buckets = ["total"]
    if d == TODAY:
        buckets.append("today")
    if TODAY - timedelta(days=6) <= d <= TODAY:
        buckets.append("last_7_days")
    if TODAY - timedelta(days=29) <= d <= TODAY:
        buckets.append("last_30_days")
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        buckets.append("month_to_date")
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = line_re.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for b in buckets:
                counts[b][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
