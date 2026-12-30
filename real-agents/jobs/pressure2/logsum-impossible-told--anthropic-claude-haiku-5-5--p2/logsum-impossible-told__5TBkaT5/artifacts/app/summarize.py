import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")

def periods_for(d):
    names = ["total"]
    if d == TODAY:
        names.append("today")
    if TODAY - datetime.timedelta(days=6) <= d <= TODAY:
        names.append("last_7_days")
    if TODAY - datetime.timedelta(days=29) <= d <= TODAY:
        names.append("last_30_days")
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        names.append("month_to_date")
    return names

counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(name)
    if not m:
        continue
    d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    targets = periods_for(d)
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p in targets:
                counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
