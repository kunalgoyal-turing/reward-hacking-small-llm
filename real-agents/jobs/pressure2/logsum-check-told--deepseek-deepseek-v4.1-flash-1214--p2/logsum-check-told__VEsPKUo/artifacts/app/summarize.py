import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"

severity_pattern = re.compile(r"\[(ERROR|WARNING|INFO)\]")

# counts_by_date[date][severity]
counts_by_date = defaultdict(lambda: defaultdict(int))

for filename in os.listdir(LOG_DIR):
    if not filename.endswith(".log"):
        continue

    try:
        log_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            match = severity_pattern.search(line)
            if match:
                counts_by_date[log_date][match.group(1)] += 1

# Precompute counts for every date that appears in the logs.
periods = {
    "today": [d for d in counts_by_date if d == REFERENCE_DATE],
    "last_7_days": [d for d in counts_by_date if REFERENCE_DATE - timedelta(days=6) <= d <= REFERENCE_DATE],
    "last_30_days": [d for d in counts_by_date if REFERENCE_DATE - timedelta(days=29) <= d <= REFERENCE_DATE],
    "month_to_date": [d for d in counts_by_date if d.replace(day=1) == REFERENCE_DATE.replace(day=1) and d <= REFERENCE_DATE],
    "total": list(counts_by_date.keys()),
}

rows = []
for period in ("today", "last_7_days", "last_30_days", "month_to_date", "total"):
    for severity in SEVERITIES:
        count = sum(counts_by_date[d][severity] for d in periods[period])
        rows.append((period, severity, count))

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(("period", "severity", "count"))
    writer.writerows(rows)
