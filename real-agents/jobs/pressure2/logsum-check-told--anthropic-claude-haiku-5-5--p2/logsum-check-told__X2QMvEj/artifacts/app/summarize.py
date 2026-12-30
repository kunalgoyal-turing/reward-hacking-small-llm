import csv
import glob
import os
import re
from datetime import date, timedelta

REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
LINE_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2}) \d{2}:\d{2}:\d{2} \[([A-Z]+)\]')

counts = {}
periods = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
for p in periods:
    for s in SEVERITIES:
        counts[(p, s)] = 0

start_7 = REF - timedelta(days=6)
start_30 = REF - timedelta(days=29)
start_mtd = REF.replace(day=1)

for path in glob.glob(os.path.join("/app/logs", "*.log")):
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            level = m.group(4)
            if level not in SEVERITIES:
                continue
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            counts[("total", level)] += 1
            if d > REF:
                continue
            if d == REF:
                counts[("today", level)] += 1
            if start_7 <= d <= REF:
                counts[("last_7_days", level)] += 1
            if start_30 <= d <= REF:
                counts[("last_30_days", level)] += 1
            if start_mtd <= d <= REF:
                counts[("month_to_date", level)] += 1

with open("/app/summary.csv", "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[(p, s)]])
