import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
NAME_RE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

RANGES = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - datetime.timedelta(days=6), TODAY),
    ("last_30_days", TODAY - datetime.timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
    ("total", None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in RANGES}

for fn in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(fn)
    if not m:
        continue
    fdate = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for name, start, end in RANGES:
                if start is None or (start <= fdate <= end):
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in RANGES:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
