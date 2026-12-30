import csv
import os
import re
from datetime import date, datetime, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")


def in_period(file_date, period):
    if period == "today":
        return file_date == REFERENCE_DATE
    if period == "last_7_days":
        return REFERENCE_DATE - timedelta(days=6) <= file_date <= REFERENCE_DATE
    if period == "last_30_days":
        return REFERENCE_DATE - timedelta(days=29) <= file_date <= REFERENCE_DATE
    if period == "month_to_date":
        month_start = date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1)
        return month_start <= file_date <= REFERENCE_DATE
    if period == "total":
        return True
    return False


counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period in PERIODS
}

for filename in sorted(os.listdir(LOG_DIR)):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    try:
        file_date = datetime.strptime(match.group(1), "%Y-%m-%d").date()
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    if not os.path.isfile(path):
        continue

    file_counts = {severity: 0 for severity in SEVERITIES}
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = SEVERITY_RE.match(line)
            if severity_match:
                file_counts[severity_match.group(1)] += 1

    for period in PERIODS:
        if in_period(file_date, period):
            for severity in SEVERITIES:
                counts[period][severity] += file_counts[severity]

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
