import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - timedelta(days=6), TODAY),
    "last_30_days": (TODAY - timedelta(days=29), TODAY),
    "month_to_date": (TODAY.replace(day=1), TODAY),
    "total": (None, None),
}
counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    file_date = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    file_counts = {s: 0 for s in SEVERITIES}
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            for sev in SEV_RE.findall(line):
                file_counts[sev] += 1
    for p, (start, end) in periods.items():
        if start is None or (start <= file_date <= end):
            for s in SEVERITIES:
                counts[p][s] += file_counts[s]

with open("/app/summary.csv", "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(["period", "severity", "count"])
    for p in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
