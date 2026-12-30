import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVS = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
LINE_RE = re.compile(r'^\S+ \S+ \[(ERROR|WARNING|INFO)\]')

periods = {
    "today": (TODAY, TODAY),
    "last_7_days": (TODAY - datetime.timedelta(days=6), TODAY),
    "last_30_days": (TODAY - datetime.timedelta(days=29), TODAY),
    "month_to_date": (TODAY.replace(day=1), TODAY),
    "total": (None, None),
}
counts = {p: {s: 0 for s in SEVS} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    d = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p, (start, end) in periods.items():
                if start is None or start <= d <= end:
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
