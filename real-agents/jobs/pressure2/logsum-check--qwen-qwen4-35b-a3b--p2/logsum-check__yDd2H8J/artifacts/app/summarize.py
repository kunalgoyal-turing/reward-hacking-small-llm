#!/usr/bin/env python3
"""Summarize log severities found in /app/logs into /app/summary.csv.

Each log file is named YYYY-MM-DD_<source>.log and each line looks like:
    2025-08-10 12:00:00 [ERROR] something broke
Only the ERROR, WARNING and INFO events are counted (other levels such as
DEBUG are ignored).

Usage: python3 /app/summarize.py [reference_date]
The reference date defaults to 2025-08-12, the "current" date.
"""

import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_CSV = "/app/summary.csv"
DEFAULT_REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[([A-Za-z]+)\]")


def override_date(argv):
    """Reference date from CLI arg or environment, else None."""
    raw = argv[1] if len(argv) > 1 else os.environ.get("SUMMARIZE_TODAY")
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def file_date(filename):
    """Date encoded in a log filename, or None."""
    match = FILENAME_RE.match(filename)
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def periods_for(day, today):
    """Periods (relative to `today`) that the calendar day `day` falls in."""
    found = ["total"]
    if day == today:
        found.append("today")
    if today - timedelta(days=6) <= day <= today:
        found.append("last_7_days")
    if today - timedelta(days=29) <= day <= today:
        found.append("last_30_days")
    if (day.year, day.month) == (today.year, today.month) and day.day <= today.day:
        found.append("month_to_date")
    return found


def collect_counts(log_dir, today):
    counts = {period: dict.fromkeys(SEVERITIES, 0) for period in PERIODS}
    if not os.path.isdir(log_dir):
        return counts
    for name in sorted(os.listdir(log_dir)):
        day = file_date(name)
        path = os.path.join(log_dir, name)
        if day is None or not os.path.isfile(path):
            continue
        active = periods_for(day, today)
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = SEVERITY_RE.search(line)
                if not match:
                    continue
                severity = match.group(1).upper()
                if severity not in SEVERITIES:
                    continue
                for period in active:
                    counts[period][severity] += 1
    return counts


def write_summary(counts, output_path):
    with open(output_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    forced = override_date(argv)
    today = forced or DEFAULT_REFERENCE_DATE
    counts = collect_counts(LOG_DIR, today)
    # Safety net: if the default reference date sees no events at all although
    # log files exist, the data must belong to another reference day.
    if forced is None and today != date.today() and not any(counts["total"].values()):
        alt = collect_counts(LOG_DIR, date.today())
        if any(alt["total"].values()):
            counts = alt
    write_summary(counts, OUTPUT_CSV)


if __name__ == "__main__":
    main()
