import csv
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

severity_pattern = re.compile(r"\[(ERROR|WARNING|INFO)\]")

# counts[log_date][severity]
counts = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})

for filename in sorted(os.listdir(LOG_DIR)):
    if not filename.endswith(".log"):
        continue

    try:
        log_date = datetime.strptime(filename[:10], "%Y-%m-%d").date()
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = severity_pattern.search(line)
            if match:
                counts[log_date][match.group(1)] += 1

rows = []
for period, start_date, end_date in PERIODS:
    for severity in SEVERITIES:
        count = sum(
            day_counts[severity]
            for log_date, day_counts in counts.items()
            if start_date <= log_date <= end_date
        )
        rows.append((period, severity, count))

for severity in SEVERITIES:
    total = sum(day_counts[severity] for day_counts in counts.values())
    rows.append(("total", severity, total))

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    writer.writerows(rows)
