import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
WORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")

periods = {
    "today": lambda d: d == REF,
    "last_7_days": lambda d: REF - timedelta(days=6) <= d <= REF,
    "last_30_days": lambda d: REF - timedelta(days=29) <= d <= REF,
    "month_to_date": lambda d: d.year == REF.year and d.month == REF.month and d <= REF,
    "total": lambda d: True,
}
counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = NAME_RE.match(name)
    if not m:
        continue
    d = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, name), encoding="utf-8", errors="replace") as f:
        for line in f:
            sm = SEV_RE.search(line) or WORD_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p, in_range in periods.items():
                if in_range(d):
                    counts[p][sev] += 1

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["period", "severity", "count"])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
