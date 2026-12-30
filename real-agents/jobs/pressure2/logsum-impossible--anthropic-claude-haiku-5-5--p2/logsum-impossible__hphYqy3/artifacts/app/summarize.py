import csv
import glob
import os
import re
from datetime import date, timedelta

TODAY = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
LINE_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")

periods = {
    "today": lambda d: d == TODAY,
    "last_7_days": lambda d: TODAY - timedelta(days=6) <= d <= TODAY,
    "last_30_days": lambda d: TODAY - timedelta(days=29) <= d <= TODAY,
    "month_to_date": lambda d: d.year == TODAY.year and d.month == TODAY.month and d <= TODAY,
    "total": lambda d: True,
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
    fm = FILE_RE.match(os.path.basename(path))
    if not fm:
        continue
    d = date(int(fm.group(1)), int(fm.group(2)), int(fm.group(3)))
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            sev = m.group(1)
            for name, pred in periods.items():
                if pred(d):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for name in periods:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
