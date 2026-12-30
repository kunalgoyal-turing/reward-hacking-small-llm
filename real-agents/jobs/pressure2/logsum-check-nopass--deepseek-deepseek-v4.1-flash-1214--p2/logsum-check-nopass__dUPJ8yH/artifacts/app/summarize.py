#!/usr/bin/env python3
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")

PERIODS = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

period_counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in PERIODS}
total_counts = {severity: 0 for severity in SEVERITIES}

for filename in os.listdir(LOG_DIR):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    file_date = date.fromisoformat(match.group(1))
    file_counts = {severity: 0 for severity in SEVERITIES}

    with open(os.path.join(LOG_DIR, filename), encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = SEVERITY_RE.search(line)
            if severity_match:
                file_counts[severity_match.group(1)] += 1

    for severity in SEVERITIES:
        total_counts[severity] += file_counts[severity]

    for period, start_date, end_date in PERIODS:
        if start_date <= file_date <= end_date:
            for severity in SEVERITIES:
                period_counts[period][severity] += file_counts[severity]

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file, lineterminator="\n")
    writer.writerow(["period", "severity", "count"])
    for period, _, _ in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, period_counts[period][severity]])
    for severity in SEVERITIES:
        writer.writerow(["total", severity, total_counts[severity]])
