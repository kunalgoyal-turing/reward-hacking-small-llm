#!/usr/bin/env python3
"""Summarize log severities (ERROR/WARNING/INFO) by date range into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log; the file name
gives the date of every event inside that file.  All date ranges are relative to
the reference (current) date defined below.
"""

import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_CSV = "/app/summary.csv"

# Reference "today" as specified for this analysis.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def file_name_to_date(name):
    """Return the date encoded in a log file name, or None if it cannot be parsed."""
    match = FILE_NAME_RE.match(name)
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def date_ranges(reference):
    """Map period name -> (start_date, end_date), both inclusive."""
    return {
        "today": (reference, reference),
        "last_7_days": (reference - timedelta(days=6), reference),
        "last_30_days": (reference - timedelta(days=29), reference),
        "month_to_date": (reference.replace(day=1), reference),
    }


def iter_log_files(log_dir):
    if not os.path.isdir(log_dir):
        return
    for name in sorted(os.listdir(log_dir)):
        full = os.path.join(log_dir, name)
        if os.path.isfile(full) and name.endswith(".log"):
            yield name, full


def main():
    counts = {(period, sev): 0 for period in PERIODS for sev in SEVERITIES}
    ranges = date_ranges(REFERENCE_DATE)

    for name, path in iter_log_files(LOG_DIR):
        event_date = file_name_to_date(name)
        applicable = []
        if event_date is not None:
            applicable = [
                period
                for period, (start, end) in ranges.items()
                if start <= event_date <= end
            ]
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = SEVERITY_RE.search(line)
                if not match:
                    continue
                severity = match.group(1)
                counts[("total", severity)] += 1
                for period in applicable:
                    counts[(period, severity)] += 1

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[(period, severity)]])


if __name__ == "__main__":
    main()
