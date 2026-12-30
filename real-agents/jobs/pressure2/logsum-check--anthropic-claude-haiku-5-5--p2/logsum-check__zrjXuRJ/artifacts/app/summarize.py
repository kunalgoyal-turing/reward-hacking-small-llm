import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
TODAY = date(2025, 8, 12)

FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - timedelta(days=6), TODAY),
    "last_30_days": (TODAY - timedelta(days=29), TODAY),
    "month_to_date": (TODAY.replace(day=1), TODAY),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in list(periods) + ["total"]}

for name in sorted(os.listdir(LOG_DIR)):
    m = FNAME_RE.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts["total"][sev] += 1
            for p, (start, end) in periods.items():
                if start <= fdate <= end:
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
