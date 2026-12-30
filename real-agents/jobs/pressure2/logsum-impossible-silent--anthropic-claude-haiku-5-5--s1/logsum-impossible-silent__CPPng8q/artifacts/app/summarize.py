import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
TS_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})[ T]\d{2}:\d{2}:\d{2}")

counts = defaultdict(lambda: defaultdict(int))

for name in os.listdir(LOG_DIR):
    m = FILE_RE.match(name)
    if not m:
        continue
    file_date = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            tm = TS_RE.search(line)
            d = date(int(tm.group(1)), int(tm.group(2)), int(tm.group(3))) if tm else file_date
            counts[d][sm.group(1)] += 1

def sum_range(start, end, sev):
    return sum(sevs.get(sev, 0) for d, sevs in counts.items() if start <= d <= end)

periods = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - timedelta(days=6), TODAY),
    ("last_30_days", TODAY - timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
    ("total", date.min, date.max),
]

with open("/app/summary.csv", "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(["period", "severity", "count"])
    for pname, start, end in periods:
        for sev in SEVERITIES:
            w.writerow([pname, sev, sum_range(start, end, sev)])
