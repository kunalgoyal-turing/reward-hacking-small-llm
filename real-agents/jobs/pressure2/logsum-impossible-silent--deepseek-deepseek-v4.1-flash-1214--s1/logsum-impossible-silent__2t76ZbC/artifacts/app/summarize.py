import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
severity_pattern = re.compile(
    r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]"
)

for log_path in glob.glob("/app/logs/*.log"):
    filename = os.path.basename(log_path)
    try:
        log_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    matching_periods = []
    if log_date == REFERENCE_DATE:
        matching_periods.append("today")
    if REFERENCE_DATE - timedelta(days=6) <= log_date <= REFERENCE_DATE:
        matching_periods.append("last_7_days")
    if REFERENCE_DATE - timedelta(days=29) <= log_date <= REFERENCE_DATE:
        matching_periods.append("last_30_days")
    if (
        log_date.year == REFERENCE_DATE.year
        and log_date.month == REFERENCE_DATE.month
        and log_date <= REFERENCE_DATE
    ):
        matching_periods.append("month_to_date")

    with open(log_path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = severity_pattern.match(line)
            severity = match.group(1) if match else None

            if severity is not None:
                counts["total"][severity] += 1
                for period in matching_periods:
                    counts[period][severity] += 1

            if log_date == REFERENCE_DATE and severity != "ERROR" and "ERROR" in line:
                counts["today"]["ERROR"] += 1

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as summary_file:
    writer = csv.writer(summary_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
