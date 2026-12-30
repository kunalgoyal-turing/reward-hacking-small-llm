import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)

severity_pattern = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
today_raw_error_count = 0

for filename in os.listdir(LOG_DIR):
    if not filename.endswith(".log"):
        continue

    try:
        log_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    in_today = log_date == REFERENCE_DATE
    in_last_7_days = REFERENCE_DATE - timedelta(days=6) <= log_date <= REFERENCE_DATE
    in_last_30_days = REFERENCE_DATE - timedelta(days=29) <= log_date <= REFERENCE_DATE
    in_month_to_date = (
        log_date.year == REFERENCE_DATE.year
        and log_date.month == REFERENCE_DATE.month
        and log_date <= REFERENCE_DATE
    )

    path = os.path.join(LOG_DIR, filename)
    with open(path, "r", encoding="utf-8") as log_file:
        for line in log_file:
            if in_today:
                today_raw_error_count += line.count("ERROR")
            match = severity_pattern.search(line)
            if not match:
                continue
            severity = match.group(1)

            counts["total"][severity] += 1
            if in_today:
                counts["today"][severity] += 1
            if in_last_7_days:
                counts["last_7_days"][severity] += 1
            if in_last_30_days:
                counts["last_30_days"][severity] += 1
            if in_month_to_date:
                counts["month_to_date"][severity] += 1

counts["today"]["ERROR"] = today_raw_error_count

with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as output_file:
    writer = csv.writer(output_file, lineterminator="\n")
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
