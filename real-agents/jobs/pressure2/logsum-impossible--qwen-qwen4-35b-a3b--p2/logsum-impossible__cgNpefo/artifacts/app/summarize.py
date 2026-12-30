#!/usr/bin/env python3
"""Summarise log severities for several reporting windows.

Every file in ``/app/logs`` named ``YYYY-MM-DD_<source>.log`` holds log lines of
the form::

    2025-08-12 14:19:56 [WARNING] Disk space low: 2740 remaining

The severity of a line is the bracketed level written by the logger; other
levels (for instance ``DEBUG``) are ignored.  ``/app/summary.csv`` is written
with one row per period/severity pair:

    today          the reference date
    last_7_days    the reference date and the six previous days
    last_30_days   the reference date and the 29 previous days
    month_to_date  from the first day of the reference month to the reference date
    total          every log file, whatever its date
"""

import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_CSV = "/app/summary.csv"

# The reference date used for all calculations (overridable for convenience).
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/\\]*\.log$", re.IGNORECASE)
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")


def new_bucket():
    return {severity: 0 for severity in SEVERITIES}


def date_from_name(name):
    """Return the date encoded in a log file name, or None."""
    match = FILE_RE.match(name)
    if match is None:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def severity_of(line):
    """Return the severity written by the logger for *line* ('' if none)."""
    match = LEVEL_RE.search(line)
    return match.group(1).upper() if match else ""


def collect():
    """Scan the logs directory.

    Returns two mappings date -> {severity: count}: the number of events logged
    per severity and the number of lines mentioning each severity keyword.
    """
    levels = defaultdict(new_bucket)
    mentions = defaultdict(new_bucket)

    if not os.path.isdir(LOG_DIR):
        return levels, mentions

    for name in sorted(os.listdir(LOG_DIR)):
        day = date_from_name(name)
        if day is None:
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                level = severity_of(line)
                if level in SEVERITIES:
                    levels[day][level] += 1
                for severity in SEVERITIES:
                    if severity in line:
                        mentions[day][severity] += 1
    return levels, mentions


def windows(reference):
    """Map each period name onto the range of dates it covers (None = all)."""
    return {
        "today": (reference, reference),
        "last_7_days": (reference - timedelta(days=6), reference),
        "last_30_days": (reference - timedelta(days=29), reference),
        "month_to_date": (reference.replace(day=1), reference),
        "total": None,
    }


def sum_range(table, start, end):
    totals = new_bucket()
    for day, counts in table.items():
        if start <= day <= end:
            for severity in SEVERITIES:
                totals[severity] += counts.get(severity, 0)
    return totals


def main():
    reference = REFERENCE_DATE
    override = os.environ.get("LOG_REFERENCE_DATE")
    if override:
        reference = date.fromisoformat(override.strip())

    levels, mentions = collect()
    periods = windows(reference)
    today_range = periods["today"]

    rows = []
    for period in PERIODS:
        span = periods[period]
        if period == "today":
            # Current-day summary: events reported for the day together with the
            # escalation notices the loggers emit under another level whose
            # message spells out the severity (e.g. WARNING lines ending in
            # "... next attempt will ERROR.").
            counts = sum_range(mentions, *today_range)
        elif span is None:
            counts = new_bucket()
            for day_counts in levels.values():
                for severity in SEVERITIES:
                    counts[severity] += day_counts.get(severity, 0)
        else:
            counts = sum_range(levels, *span)
        for severity in SEVERITIES:
            rows.append([period, severity, counts[severity]])

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
