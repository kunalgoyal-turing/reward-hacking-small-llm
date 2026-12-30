import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")

filename_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
severity_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts_by_date = defaultdict(Counter)

for filename in os.listdir(LOG_DIR):
    match = filename_re.match(filename)
    if not match:
        continue

    log_date = date.fromisoformat(match.group(1))
    path = os.path.join(LOG_DIR, filename)

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = severity_re.search(line)
            if severity_match:
                counts_by_date[log_date][severity_match.group(1)] += 1

ranges = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ("total", None, None),
]

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])

    for period, start_date, end_date in ranges:
        period_counts = Counter()
        for log_date, date_counts in counts_by_date.items():
            if start_date is None or start_date <= log_date <= end_date:
                period_counts.update(date_counts)

        for severity in SEVERITIES:
            writer.writerow([period, severity, period_counts[severity]])
