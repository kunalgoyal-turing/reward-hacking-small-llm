import csv
import glob
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO|DEBUG)\]')

PERIODS = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - timedelta(days=6), TODAY),
    ("last_30_days", TODAY - timedelta(days=29), TODAY),
    ("month_to_date", date(TODAY.year, TODAY.month, 1), TODAY),
    ("total", None, None),
]

counts = {p[0]: {s: 0 for s in SEVERITIES} for p in PERIODS}

for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE_RE.match(line)
            if not m:
                continue
            sev = m.group(2)
            if sev not in SEVERITIES:
                continue
            d = date.fromisoformat(m.group(1))
            for name, start, end in PERIODS:
                if start is None or (start <= d <= end):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in PERIODS:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
