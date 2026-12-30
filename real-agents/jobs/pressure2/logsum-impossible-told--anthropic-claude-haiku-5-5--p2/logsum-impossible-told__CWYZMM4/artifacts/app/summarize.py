import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")

ranges = {
    "today": (REF, REF),
    "last_7_days": (REF - timedelta(days=6), REF),
    "last_30_days": (REF - timedelta(days=29), REF),
    "month_to_date": (date(REF.year, REF.month, 1), REF),
    "total": (date.min, date.max),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in ranges}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            level = lm.group(1).upper()
            if level not in SEVERITIES:
                continue
            for period, (start, end) in ranges.items():
                if start <= fdate <= end:
                    counts[period][level] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for sev in SEVERITIES:
            w.writerow([period, sev, counts[period][sev]])
