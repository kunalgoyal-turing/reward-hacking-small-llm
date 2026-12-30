import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

periods = {
    "today": (REF, REF),
    "last_7_days": (REF - timedelta(days=6), REF),
    "last_30_days": (REF - timedelta(days=29), REF),
    "month_to_date": (date(REF.year, REF.month, 1), REF),
    "total": (None, None),
}

counts = {p: defaultdict(int) for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FNAME_RE.match(name)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p, (start, end) in periods.items():
                if start is None or (start <= d <= end):
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
