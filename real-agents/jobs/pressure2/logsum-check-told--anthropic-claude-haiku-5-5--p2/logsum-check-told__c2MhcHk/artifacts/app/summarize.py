import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
LINE_RE = re.compile(r"^\S+ \S+ \[(ERROR|WARNING|INFO)\]")

PERIODS = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - timedelta(days=6), TODAY),
    ("last_30_days", TODAY - timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}
counts["total"] = {s: 0 for s in SEVERITIES}

for fname in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fname)
    if not m:
        continue
    fdate = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts["total"][sev] += 1
            for name, start, end in PERIODS:
                if start <= fdate <= end:
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
