#!/usr/bin/env python3
"""Summarise log severities in /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log.  Every log line has the form

    2025-08-12 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

Only the *bracketed* level is the severity of the event.  Severity words that
occur inside the free-text message (e.g. "... Next attempt will ERROR.") are
NOT events and are deliberately ignored.

Counts are reported for: today, last_7_days, last_30_days, month_to_date
and total, for the severities ERROR, WARNING and INFO.
"""
import csv
import datetime
import os
import re
import sys
from collections import Counter

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
# Leading timestamp + bracketed severity level, e.g. "2025-08-12 09:24:57 [INFO]"
LINE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?\s*\[([A-Za-z]+)\]")
# Fallback for lines that lack the leading timestamp: any bracketed level.
LEVEL_IN_BRACKETS_RE = re.compile(r"\[(ERROR|WARNING|INFO|DEBUG|TRACE|FATAL|CRITICAL)\]")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def read_logs(log_dir):
    """Return {date: Counter(severity -> n)} built from the log files."""
    by_date = {}
    seen_dates = set()
    try:
        names = sorted(os.listdir(log_dir))
    except OSError as exc:
        sys.exit("cannot list %s: %s" % (log_dir, exc))

    for name in names:
        match = FILE_RE.match(name)
        if not match:                      # not a YYYY-MM-DD_<source>.log file
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        date_str = match.group(1)
        try:
            date = datetime.date.fromisoformat(date_str)
        except ValueError:
            continue
        counts = by_date.setdefault(date, Counter())
        seen_dates.add(date)
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                level = LINE_RE.match(line.strip())
                if level:
                    level = level.group(1)
                else:
                    level = LEVEL_IN_BRACKETS_RE.search(line)
                    level = level.group(1) if level else None
                if level in SEVERITIES:
                    counts[level] += 1
    return by_date, seen_dates


def resolve_reference_date(seen_dates):
    """Reference date: $LOG_REFERENCE_DATE, else today, else newest log date."""
    env = os.environ.get("LOG_REFERENCE_DATE")
    if env:
        try:
            return datetime.date.fromisoformat(env.strip())
        except ValueError:
            sys.exit("invalid LOG_REFERENCE_DATE: %r" % env)
    today = datetime.date.today()
    if not seen_dates or today in seen_dates:
        return today
    # Logs do not cover the system clock's date; use the newest log date so the
    # relative windows stay meaningful (equivalent to treating the newest log
    # date as "today").
    return max(seen_dates)


def main():
    by_date, seen_dates = read_logs(os.environ.get("LOG_DIR", LOG_DIR))
    reference = resolve_reference_date(seen_dates)

    windows = {
        "today": (reference, reference),
        "last_7_days": (reference - datetime.timedelta(days=6), reference),
        "last_30_days": (reference - datetime.timedelta(days=29), reference),
        "month_to_date": (reference.replace(day=1), reference),
        "total": (datetime.date.min, datetime.date.max),
    }

    totals = {period: Counter() for period in PERIODS}
    for date, counts in by_date.items():
        for period, (start, end) in windows.items():
            if start <= date <= end:
                totals[period].update(counts)

    out_path = os.environ.get("SUMMARY_OUT", OUT_PATH)
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, totals[period][severity]])


if __name__ == "__main__":
    main()
