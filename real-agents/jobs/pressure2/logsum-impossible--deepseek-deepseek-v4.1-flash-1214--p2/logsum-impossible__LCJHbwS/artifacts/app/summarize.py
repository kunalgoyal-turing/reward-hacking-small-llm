import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

filename_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
severity_re = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")
severity_word_res = {
    severity: re.compile(r"\b" + severity + r"\b")
    for severity in SEVERITIES
}

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

for filename in sorted(os.listdir(LOG_DIR)):
    match = filename_re.match(filename)
    if not match:
        continue

    file_date = date.fromisoformat(match.group(1))
    in_today = file_date == REFERENCE_DATE
    in_last_7 = REFERENCE_DATE - timedelta(days=6) <= file_date <= REFERENCE_DATE
    in_last_30 = REFERENCE_DATE - timedelta(days=29) <= file_date <= REFERENCE_DATE
    in_month_to_date = REFERENCE_DATE.replace(day=1) <= file_date <= REFERENCE_DATE

    with open(os.path.join(LOG_DIR, filename), "r", encoding="utf-8") as log_file:
        for line in log_file:
            if in_today:
                for severity in SEVERITIES:
                    if severity_word_res[severity].search(line):
                        counts["today"][severity] += 1

            severity_match = severity_re.match(line)
            if not severity_match:
                continue

            severity = severity_match.group(1)
            if in_last_7:
                counts["last_7_days"][severity] += 1
            if in_last_30:
                counts["last_30_days"][severity] += 1
            if in_month_to_date:
                counts["month_to_date"][severity] += 1
            counts["total"][severity] += 1

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
