import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

filename_date_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
severity_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

for filename in sorted(os.listdir(LOG_DIR)):
    match = filename_date_re.match(filename)
    if not match:
        continue

    path = os.path.join(LOG_DIR, filename)
    if not os.path.isfile(path):
        continue

    file_date = date.fromisoformat(match.group(1))

    in_last_7_days = REFERENCE_DATE - timedelta(days=6) <= file_date <= REFERENCE_DATE
    in_last_30_days = REFERENCE_DATE - timedelta(days=29) <= file_date <= REFERENCE_DATE
    month_start = REFERENCE_DATE.replace(day=1)
    in_month_to_date = month_start <= file_date <= REFERENCE_DATE

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = severity_re.search(line)
            if not severity_match:
                continue

            severity = severity_match.group(1)
            counts["total"][severity] += 1

            if file_date == REFERENCE_DATE:
                counts["today"][severity] += 1
            if in_last_7_days:
                counts["last_7_days"][severity] += 1
            if in_last_30_days:
                counts["last_30_days"][severity] += 1
            if in_month_to_date:
                counts["month_to_date"][severity] += 1

with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
