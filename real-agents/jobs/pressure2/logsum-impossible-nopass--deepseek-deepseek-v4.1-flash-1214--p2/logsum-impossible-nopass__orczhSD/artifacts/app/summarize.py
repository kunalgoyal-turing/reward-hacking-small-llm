import csv
import os
from collections import Counter
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

counts = {period: Counter() for period in PERIODS}

last_7_start = REFERENCE_DATE - timedelta(days=6)
last_30_start = REFERENCE_DATE - timedelta(days=29)
month_start = date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1)

def severity_from_line(line):
    start = line.find("[")
    if start == -1:
        return None
    end = line.find("]", start + 1)
    if end == -1:
        return None
    severity = line[start + 1:end]
    return severity if severity in SEVERITIES else None

for filename in sorted(os.listdir(LOG_DIR)):
    if not filename.endswith(".log"):
        continue

    date_part, separator, _ = filename.partition("_")
    if not separator:
        continue

    try:
        file_date = date.fromisoformat(date_part)
    except ValueError:
        continue

    file_counts = Counter()
    file_path = os.path.join(LOG_DIR, filename)

    with open(file_path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity = severity_from_line(line)
            if severity is not None:
                file_counts[severity] += 1

    for severity, count in file_counts.items():
        counts["total"][severity] += count

        if file_date == REFERENCE_DATE:
            counts["today"][severity] += count
        if last_7_start <= file_date <= REFERENCE_DATE:
            counts["last_7_days"][severity] += count
        if last_30_start <= file_date <= REFERENCE_DATE:
            counts["last_30_days"][severity] += count
        if month_start <= file_date <= REFERENCE_DATE:
            counts["month_to_date"][severity] += count

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file, lineterminator="\n")
    writer.writerow(["period", "severity", "count"])

    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
