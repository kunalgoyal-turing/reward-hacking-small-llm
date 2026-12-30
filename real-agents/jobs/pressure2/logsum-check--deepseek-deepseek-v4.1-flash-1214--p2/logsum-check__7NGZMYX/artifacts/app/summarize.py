import csv
import glob
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts_by_date = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})
total_counts = {severity: 0 for severity in SEVERITIES}

for path in glob.glob("/app/logs/*.log"):
    filename = os.path.basename(path)
    try:
        file_date = datetime.strptime(filename[:10], "%Y-%m-%d").date()
    except ValueError:
        continue

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = SEVERITY_PATTERN.search(line)
            if match:
                severity = match.group(1)
                counts_by_date[file_date][severity] += 1
                total_counts[severity] += 1


def counts_for(predicate):
    result = {severity: 0 for severity in SEVERITIES}
    for file_date, date_counts in counts_by_date.items():
        if predicate(file_date):
            for severity in SEVERITIES:
                result[severity] += date_counts[severity]
    return result


today_counts = counts_for(lambda d: d == REFERENCE_DATE)
last_7_days_counts = counts_for(
    lambda d: REFERENCE_DATE - timedelta(days=6) <= d <= REFERENCE_DATE
)
last_30_days_counts = counts_for(
    lambda d: REFERENCE_DATE - timedelta(days=29) <= d <= REFERENCE_DATE
)
month_start = REFERENCE_DATE.replace(day=1)
month_to_date_counts = counts_for(
    lambda d: month_start <= d <= REFERENCE_DATE
)

period_counts = [
    ("today", today_counts),
    ("last_7_days", last_7_days_counts),
    ("last_30_days", last_30_days_counts),
    ("month_to_date", month_to_date_counts),
    ("total", total_counts),
]

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period, counts in period_counts:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[severity]])
