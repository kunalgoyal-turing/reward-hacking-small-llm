import csv
import datetime
import glob
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
LINE_RE = re.compile(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\] ')
SEVERITIES = ["ERROR", "WARNING", "INFO"]

periods = {
    "today": lambda d: d == TODAY,
    "last_7_days": lambda d: TODAY - datetime.timedelta(days=6) <= d <= TODAY,
    "last_30_days": lambda d: TODAY - datetime.timedelta(days=29) <= d <= TODAY,
    "month_to_date": lambda d: d.year == TODAY.year and d.month == TODAY.month and d <= TODAY,
    "total": lambda d: True,
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
    name = os.path.basename(path)
    try:
        file_date = datetime.datetime.strptime(name[:10], "%Y-%m-%d").date()
    except ValueError:
        continue
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            sev = m.group(1)
            for p, in_range in periods.items():
                if in_range(file_date):
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
