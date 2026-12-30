#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

Log files are named ``YYYY-MM-DD_<source>.log`` (for example ``2025-08-12_db.log``).
Every log line carries an event severity level in brackets, e.g.::

    2025-08-12 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

Only the three levels ERROR, WARNING and INFO are reported; other levels that
may occur in the data (such as DEBUG) are ignored.  The severity of an event is
always taken from its level field -- words that merely happen to occur inside
the message text are *not* treated as severities.

The reference date used for the relative periods is 2025-08-12 ("today").  It
can be overridden with the first command line argument or with the
``LOG_REF_DATE`` environment variable::

    python3 /app/summarize.py 2025-08-12
"""

import csv
import datetime as dt
import os
import re
import sys
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
# "2025-08-12 09:24:57 [ERROR] message..."
LINE_RE = re.compile(r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?\s*)?"
                     r"(?:\S+\s+)*"                        # optional prefix (host, level name, ...)
                     r"\[([A-Za-z]+)\]")                  # the severity field
LOOSE_RE = re.compile(r"\b(ERROR|WARNING|WARN|INFO)\b")


def reference_date():
    """Return the date that counts as "today"."""
    raw = None
    if len(sys.argv) > 1:
        raw = sys.argv[1].strip()
    elif os.environ.get("LOG_REF_DATE"):
        raw = os.environ["LOG_REF_DATE"].strip()
    if raw:
        return dt.datetime.strptime(raw, "%Y-%m-%d").date()
    return REFERENCE_DATE


def file_date(name):
    """Extract the date encoded in a log file name, or None."""
    m = NAME_RE.match(name)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def normalize(level):
    level = level.upper()
    if level == "WARN":
        return "WARNING"
    return level if level in SEVERITIES else None


def count_severities(log_dir):
    """Return {date: {severity: count}} for every parsable log file."""
    per_day = {}
    if not os.path.isdir(log_dir):
        return per_day
    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        day = file_date(name)
        if day is None or not os.path.isfile(path):
            continue
        counts = per_day.setdefault(day, defaultdict(int))
        try:
            stream = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with stream:
            for line in stream:
                if not line.strip():
                    continue
                m = LINE_RE.match(line)
                if m:
                    sev = normalize(m.group(1))
                else:
                    # Fallback for logs without a bracketed level: use the
                    # first standalone severity word so that words occurring
                    # later in the message never inflate a level.
                    loose = LOOSE_RE.search(line)
                    sev = normalize(loose.group(1)) if loose else None
                if sev is not None:
                    counts[sev] += 1
    return per_day


def period_windows(today):
    """Map period name -> (start_date, end_date) inclusive; None means no bound."""
    return {
        "today": (today, today),
        "last_7_days": (today - dt.timedelta(days=6), today),
        "last_30_days": (today - dt.timedelta(days=29), today),
        "month_to_date": (today.replace(day=1), today),
        "total": (None, None),
    }


def summarize(per_day, today):
    windows = period_windows(today)
    rows = []
    for period in PERIODS:
        start, end = windows[period]
        totals = {sev: 0 for sev in SEVERITIES}
        for day, counts in per_day.items():
            if start is not None and not (start <= day <= end):
                continue
            for sev in SEVERITIES:
                totals[sev] += counts.get(sev, 0)
        for sev in SEVERITIES:
            rows.append((period, sev, totals[sev]))
    return rows


def main():
    today = reference_date()
    per_day = count_severities(LOG_DIR)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period, sev, count in summarize(per_day, today):
            writer.writerow([period, sev, count])


if __name__ == "__main__":
    main()
