import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = [
    ("today", REFERENCE, REFERENCE),
    ("last_7_days", REFERENCE - timedelta(days=6), REFERENCE),
    ("last_30_days", REFERENCE - timedelta(days=29), REFERENCE),
    ("month_to_date", REFERENCE.replace(day=1), REFERENCE),
    ("total", None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for path in sorted(glob.glob(os.path.join("/app/logs", "*.log"))):
    m = NAME_RE.match(os.path.basename(path))
    if not m:
        continue
    file_date = date.fromisoformat(m.group(1))
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for name, start, end in PERIODS:
                if start is None or start <= file_date <= end:
                    counts[name][sev] += 1

with open("/app/summary.csv", "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(["period", "severity", "count"])
    for name, _, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
