#!/usr/bin/env python3
"""Summarize log severities per date range into /app/summary.csv.

Logs live in /app/logs and are named YYYY-MM-DD_<source>.log. Each line looks
like::

    2025-08-12 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

The severity of an event is the level recorded in the bracketed field of the
line (words that merely *mention* a severity inside a message -- e.g. a
[WARNING] line whose text says "Next attempt will ERROR." -- are NOT counted
as events of that severity). Only ERROR, WARNING and INFO are reported.

Periods (reference date "today" defaults to 2025-08-12 per the task, and can be
overridden with argv[1] or the LOG_DATE environment variable):

  today          : the reference date only
  last_7_days    : reference date - 6 days .. reference date (inclusive)
  last_30_days   : reference date - 29 days .. reference date (inclusive)
  month_to_date  : 1st of the reference month .. reference date (inclusive)
  total          : every log file, regardless of date

Standard library only.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
DEFAULT_TODAY = dt.date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
# Canonical event line: "YYYY-MM-DD HH:MM:SS [LEVEL] message"
EVENT_RE = re.compile(r"^\s*\d{4}-\d{2}-\d{2}[ T\d:.-]*\s*\[([A-Za-z]+)\]")
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")


def reference_date():
    raw = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get("LOG_DATE")
    if raw:
        return dt.datetime.strptime(raw.strip(), "%Y-%m-%d").date()
    return DEFAULT_TODAY


def to_date(text):
    m = DATE_RE.match(text)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def iter_events(log_dir):
    """Yield (date_or_None, severity) for every counted log event."""
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return
    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        file_date = to_date(name)  # filenames are YYYY-MM-DD_<source>.log
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                m = EVENT_RE.match(line) or LEVEL_RE.search(line)
                if not m:
                    continue
                severity = m.group(1).upper()
                if severity not in SEVERITIES:
                    continue  # e.g. DEBUG
                day = file_date if file_date is not None else to_date(line)
                yield day, severity


def main():
    today = reference_date()
    windows = (
        ("today", today, today),
        ("last_7_days", today - dt.timedelta(days=6), today),
        ("last_30_days", today - dt.timedelta(days=29), today),
        ("month_to_date", today.replace(day=1), today),
    )
    counts = {(w[0], s): 0 for w in windows for s in SEVERITIES}
    counts.update({("total", s): 0 for s in SEVERITIES})

    for day, severity in iter_events(LOG_DIR):
        counts[("total", severity)] += 1
        if day is None:
            continue
        for period, start, end in windows:
            if start <= day <= end:
                counts[(period, severity)] += 1

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[(period, severity)]])


if __name__ == "__main__":
    main()
