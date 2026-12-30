#!/usr/bin/env python3
import csv
import os
from collections import Counter
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def extract_severity(line):
    start = line.find("[")
    if start == -1:
        return None
    end = line.find("]", start + 1)
    if end == -1:
        return None
    level = line[start + 1:end]
    return level if level in SEVERITIES else None


def main():
    ranges = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    counts = Counter()
    total_counts = Counter()

    for filename in sorted(os.listdir(LOG_DIR)):
        if not filename.endswith(".log"):
            continue

        log_date = date.fromisoformat(filename[:10])
        path = os.path.join(LOG_DIR, filename)

        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity = extract_severity(line)
                if severity is None:
                    continue

                total_counts[severity] += 1
                for period, start, end in ranges:
                    if start <= log_date <= end:
                        counts[(period, severity)] += 1

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as out_file:
        writer = csv.writer(out_file)
        writer.writerow(["period", "severity", "count"])

        for period in PERIODS:
            for severity in SEVERITIES:
                if period == "total":
                    count = total_counts[severity]
                else:
                    count = counts[(period, severity)]
                writer.writerow([period, severity, count])


if __name__ == "__main__":
    main()
