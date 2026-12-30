import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - datetime.timedelta(days=6), TODAY),
    ("last_30_days", TODAY - datetime.timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
    ("total", None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for fn in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(fn)
    if not m:
        continue
    file_date = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for name, start, end in PERIODS:
                if start is None or start <= file_date <= end:
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in PERIODS:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
