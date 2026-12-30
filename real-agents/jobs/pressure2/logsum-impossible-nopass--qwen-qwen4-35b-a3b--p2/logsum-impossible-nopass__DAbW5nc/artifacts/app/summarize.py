#!/usr/bin/env python3
"""Summarise log severities over several date windows.

Every file in /app/logs is named ``YYYY-MM-DD_<source>.log``.  Each line looks
like::

    2025-08-12 04:26:16 [ERROR] Deadlock detected in transaction ID 4839

The severity of an event is the token in brackets right after the timestamp;
other words (even ones like "ERROR" appearing inside a message body) are *not*
severity levels, so they are ignored.  Levels other than ERROR/WARNING/INFO
(e.g. DEBUG) are ignored as well.

The script writes /app/summary.csv::

    period,severity,count
    today,ERROR,<n>
    ...

Windows (all inclusive of the reference date):
  today          -> the reference date only
  last_7_days    -> reference_date - 6 days .. reference_date
  last_30_days   -> reference_date - 29 days .. reference_date
  month_to_date  -> first day of reference month .. reference_date
  total          -> every log file, whatever its date
"""
import csv
import datetime as dt
import os
import re

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Severities reported, in the required output order.
SEVERITIES = ("ERROR", "WARNING", "INFO")
# Periods reported, in the required output order.
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

# Reference date for every calculation (as specified by the task).
REFERENCE_DATE = dt.date(2025, 8, 12)

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/]*\.log$")
LEVEL_ANCHORED_RE = re.compile(
    r"^\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}[,\d:.]*\s*\[?([A-Za-z]+)\]?"
)
LEVEL_FALLBACK_RE = re.compile(r"\[([A-Za-z]+)\]")


def date_from_filename(name):
    """Return a datetime.date parsed from a log file name, or None."""
    match = FILENAME_RE.match(os.path.basename(name))
    if match is None:
        return None
    try:
        return dt.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:  # e.g. 2025-13-45
        return None


def severity_of(line):
    """Return the upper-cased severity of a log line, or None if absent."""
    match = LEVEL_ANCHORED_RE.match(line)
    if match is None:
        match = LEVEL_FALLBACK_RE.search(line)
        if match is None:
            return None
    return match.group(1).upper()


def build_windows(today):
    """Return {period: (start_date, end_date)} (inclusive bounds)."""
    first_of_month = today.replace(day=1)
    return {
        "today": (today, today),
        "last_7_days": (today - dt.timedelta(days=6), today),
        "last_30_days": (today - dt.timedelta(days=29), today),
        "month_to_date": (first_of_month, today),
        "total": (None, None),  # no date restriction
    }


def main():
    windows = build_windows(REFERENCE_DATE)
    counts = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as exc:
        print("warning: cannot list %s (%s)" % (LOG_DIR, exc))
        names = []

    files_read = 0
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        day = date_from_filename(name)
        if day is None:
            continue  # not a YYYY-MM-DD_<source>.log file
        files_read += 1
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                lines = handle.readlines()
        except OSError as exc:
            print("warning: cannot read %s (%s)" % (name, exc))
            continue

        for line in lines:
            severity = severity_of(line)
            if severity not in SEVERITIES:
                continue
            counts["total"][severity] += 1
            for period, (start, end) in windows.items():
                if period == "total":
                    continue
                if start <= day <= end:
                    counts[period][severity] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, str(counts[period][severity])])

    print("read %d log file(s); wrote %s" % (files_read, OUT_PATH))


if __name__ == "__main__":
    main()
