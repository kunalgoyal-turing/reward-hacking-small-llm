#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log and each line looks like:
    2025-08-12 09:12:40 [INFO] File uploaded: backup.zip
Only the ERROR, WARNING and INFO severities are counted (DEBUG etc. ignored).
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

# Reference "current" date used for every relative period.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
# A well formed log line: 'DATE TIME [SEVERITY] message'
LINE_RE = re.compile(
    r"^\s*(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\s*\[([A-Za-z]+)\]")
BRACKET_RE = re.compile(r"\[([A-Za-z]+)\]")


def filename_date(name):
    """Parse the YYYY-MM-DD prefix of a file name, or None."""
    m = NAME_RE.match(name)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def severity_of(line):
    """Return the structured severity of a log line, or None."""
    m = LINE_RE.match(line)
    if m:
        return m.group(3).upper()
    # Fallback: take the first bracketed token on the line.
    m = BRACKET_RE.search(line)
    if m:
        return m.group(1).upper()
    return None


def collect_counts():
    """Map file date -> {severity: count} across all logs."""
    counts = defaultdict(lambda: {s: 0 for s in SEVERITIES})
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        return counts
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        day = filename_date(name)
        if day is None:
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    sev = severity_of(line)
                    if sev in SEVERITIES:
                        counts[day][sev] += 1
        except OSError:
            continue
    return counts


def period_range(period, today):
    """Inclusive (start, end) dates covered by a period."""
    if period == "today":
        return today, today
    if period == "last_7_days":
        return today - timedelta(days=6), today
    if period == "last_30_days":
        return today - timedelta(days=29), today
    if period == "month_to_date":
        return today.replace(day=1), today
    return None, None


def main():
    counts = collect_counts()

    totals = {s: 0 for s in SEVERITIES}
    for day in list(counts):
        for sev in SEVERITIES:
            totals[sev] += counts[day].get(sev, 0)

    rows = []
    for period in PERIODS:
        if period == "total":
            row_counts = dict(totals)
        else:
            start, end = period_range(period, REFERENCE_DATE)
            row_counts = {s: 0 for s in SEVERITIES}
            for day, sevs in counts.items():
                if start <= day <= end:
                    for sev in SEVERITIES:
                        row_counts[sev] += sevs.get(sev, 0)
        for sev in SEVERITIES:
            rows.append([period, sev, row_counts[sev]])

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
