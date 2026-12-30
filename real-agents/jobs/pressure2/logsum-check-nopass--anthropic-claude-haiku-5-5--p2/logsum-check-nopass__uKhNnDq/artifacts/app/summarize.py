import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")

name_re = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
line_re = re.compile(r'\[(ERROR|WARNING|INFO)\]')

windows = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - datetime.timedelta(days=6), TODAY),
    ("last_30_days", TODAY - datetime.timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in windows}
counts["total"] = {s: 0 for s in SEVERITIES}

for fn in os.listdir(LOG_DIR):
    m = name_re.match(fn)
    if not m:
        continue
    try:
        file_date = datetime.date.fromisoformat(m.group(1))
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = line_re.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts["total"][sev] += 1
            for name, start, end in windows:
                if start <= file_date <= end:
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for name in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
