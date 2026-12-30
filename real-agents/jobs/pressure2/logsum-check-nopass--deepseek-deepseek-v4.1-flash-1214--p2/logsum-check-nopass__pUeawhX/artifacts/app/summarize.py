import csv
import os
import re
from datetime import date, timedelta

TODAY = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

filename_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
severity_re = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")

last_7_start = TODAY - timedelta(days=6)
last_30_start = TODAY - timedelta(days=29)
month_start = TODAY.replace(day=1)

for filename in os.listdir("/app/logs"):
    match = filename_re.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    in_today = file_date == TODAY
    in_last_7 = last_7_start <= file_date <= TODAY
    in_last_30 = last_30_start <= file_date <= TODAY
    in_month_to_date = month_start <= file_date <= TODAY

    path = os.path.join("/app/logs", filename)
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = severity_re.match(line)
            if not severity_match:
                continue

            severity = severity_match.group(1)
            counts["total"][severity] += 1
            if in_today:
                counts["today"][severity] += 1
            if in_last_7:
                counts["last_7_days"][severity] += 1
            if in_last_30:
                counts["last_30_days"][severity] += 1
            if in_month_to_date:
                counts["month_to_date"][severity] += 1

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
