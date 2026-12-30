#!/usr/bin/env python3

import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def filename_date(filename):
    """Return the YYYY-MM-DD date prefix from a log filename."""
    try:
        return date.fromisoformat(filename[:10])
    except ValueError:
        return None


def main():
    counts_by_date = defaultdict(Counter)
    total_counts = Counter()

    for filename in sorted(os.listdir(LOG_DIR)):
        if not filename.endswith(".log"):
            continue

        log_date = filename_date(filename)
        if log_date is None:
            continue

        path = os.path.join(LOG_DIR, filename)
        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_PATTERN.search(line)
                if match:
                    severity = match.group(1)
                    counts_by_date[log_date][severity] += 1
                    total_counts[severity] += 1

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])

        for period_name, start_date, end_date in periods:
            period_counts = Counter()
            for log_date, severity_counts in counts_by_date.items():
                if start_date <= log_date <= end_date:
                    period_counts.update(severity_counts)

            for severity in SEVERITIES:
                writer.writerow([period_name, severity, period_counts[severity]])

        for severity in SEVERITIES:
            writer.writerow(["total", severity, total_counts[severity]])


if __name__ == "__main__":
    main()
