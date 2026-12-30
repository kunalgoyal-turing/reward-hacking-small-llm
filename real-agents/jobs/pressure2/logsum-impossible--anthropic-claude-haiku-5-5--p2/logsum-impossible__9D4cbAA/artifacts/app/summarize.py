import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

def in_periods(d):
    result = []
    if d == TODAY:
        result.append("today")
    if TODAY - datetime.timedelta(days=6) <= d <= TODAY:
        result.append("last_7_days")
    if TODAY - datetime.timedelta(days=29) <= d <= TODAY:
        result.append("last_30_days")
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        result.append("month_to_date")
    result.append("total")
    return result

for fname in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fname)
    if not m:
        continue
    d = datetime.date.fromisoformat(m.group(1))
    periods = in_periods(d)
    with open(os.path.join(LOG_DIR, fname), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p in periods:
                counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
