import csv
import glob
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

fname_re = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
line_re = re.compile(r"^\S+ \S+ \[(ERROR|WARNING|INFO)\]")

counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

for path in glob.glob(os.path.join(LOG_DIR, "*.log")):
    m = fname_re.match(os.path.basename(path))
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    in_today = d == TODAY
    in_7 = TODAY - timedelta(days=6) <= d <= TODAY
    in_30 = TODAY - timedelta(days=29) <= d <= TODAY
    in_mtd = d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = line_re.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts["total"][sev] += 1
            if in_today:
                counts["today"][sev] += 1
            if in_7:
                counts["last_7_days"][sev] += 1
            if in_30:
                counts["last_30_days"][sev] += 1
            if in_mtd:
                counts["month_to_date"][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
