import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

file_re = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
line_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - timedelta(days=6), TODAY),
    "last_30_days": (TODAY - timedelta(days=29), TODAY),
    "month_to_date": (date(TODAY.year, TODAY.month, 1), TODAY),
    "total": (None, None),
}
counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in os.listdir(LOG_DIR):
    m = file_re.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        sev_counts = {s: 0 for s in SEVERITIES}
        for line in fh:
            lm = line_re.search(line)
            if lm:
                sev_counts[lm.group(1)] += 1
    for pname, (start, end) in periods.items():
        if start is None or (start <= fdate <= end):
            for s in SEVERITIES:
                counts[pname][s] += sev_counts[s]

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for pname in periods:
        for s in SEVERITIES:
            w.writerow([pname, s, counts[pname][s]])
