import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = [
    ("today", REF, REF),
    ("last_7_days", REF - datetime.timedelta(days=6), REF),
    ("last_30_days", REF - datetime.timedelta(days=29), REF),
    ("month_to_date", REF.replace(day=1), REF),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in periods}
counts["total"] = {s: 0 for s in SEVERITIES}

for fn in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fn)
    if not m:
        continue
    file_date = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts["total"][sev] += 1
            for name, start, end in periods:
                if start <= file_date <= end:
                    counts[name][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for name in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
