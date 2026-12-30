import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - datetime.timedelta(days=6), TODAY),
    ("last_30_days", TODAY - datetime.timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
    ("total", None, None),
]

counts = {name: {sev: 0 for sev in SEVERITIES} for name, _, _ in periods}

for fn in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fn)
    if not m:
        continue
    try:
        file_date = datetime.datetime.strptime(m.group(1), "%Y-%m-%d").date()
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for name, start, end in periods:
                if start is None or (start <= file_date <= end):
                    counts[name][sev] += 1

with open(OUT_PATH, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in periods:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
