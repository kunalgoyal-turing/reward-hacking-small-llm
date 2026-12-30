import csv
import datetime as dt
import glob
import os
import re

REFERENCE_DATE = dt.date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

for path in glob.glob("/app/logs/*.log"):
    filename = os.path.basename(path)
    try:
        log_date = dt.date.fromisoformat(filename[:10])
    except ValueError:
        continue

    matching_periods = ["total"]
    if log_date == REFERENCE_DATE:
        matching_periods.append("today")
    if REFERENCE_DATE - dt.timedelta(days=6) <= log_date <= REFERENCE_DATE:
        matching_periods.append("last_7_days")
    if REFERENCE_DATE - dt.timedelta(days=29) <= log_date <= REFERENCE_DATE:
        matching_periods.append("last_30_days")
    if (
        log_date.year == REFERENCE_DATE.year
        and log_date.month == REFERENCE_DATE.month
        and log_date <= REFERENCE_DATE
    ):
        matching_periods.append("month_to_date")

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = SEVERITY_PATTERN.search(line)
            if not match:
                continue
            severity = match.group(1)
            for period in matching_periods:
                counts[period][severity] += 1

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
