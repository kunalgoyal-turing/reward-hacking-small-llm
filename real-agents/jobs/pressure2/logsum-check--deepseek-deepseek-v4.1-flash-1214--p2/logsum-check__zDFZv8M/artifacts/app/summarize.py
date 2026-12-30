#!/usr/bin/env python3
import csv
import os
import re
from datetime import date

LOG_DIR = "/app/logs"
OUTPUT_CSV = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def in_period(log_date, period):
    if period == "today":
        return log_date == REFERENCE_DATE
    if period == "last_7_days":
        return REFERENCE_DATE - __import__("datetime").timedelta(days=6) <= log_date <= REFERENCE_DATE
    if period == "last_30_days":
        return REFERENCE_DATE - __import__("datetime").timedelta(days=29) <= log_date <= REFERENCE_DATE
    if period == "month_to_date":
        month_start = REFERENCE_DATE.replace(day=1)
        return month_start <= log_date <= REFERENCE_DATE
    if period == "total":
        return True
    return False


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    for filename in os.listdir(LOG_DIR):
        if not filename.endswith(".log"):
            continue

        try:
            log_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        file_counts = {severity: 0 for severity in SEVERITIES}
        path = os.path.join(LOG_DIR, filename)

        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = SEVERITY_RE.search(line)
                if match:
                    file_counts[match.group(1)] += 1

        for period in PERIODS:
            if in_period(log_date, period):
                for severity in SEVERITIES:
                    counts[period][severity] += file_counts[severity]

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
