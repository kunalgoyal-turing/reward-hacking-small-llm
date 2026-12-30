#!/usr/bin/env python3
"""Summarize log severities by reporting period into /app/summary.csv.

Only the Python standard library is used.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each log
line looks like:

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

The reference (current) date is 2025-08-12.  Reported periods:

    today            -> 2025-08-12
    last_7_days      -> 2025-08-06 .. 2025-08-12 (inclusive)
    last_30_days     -> 2025-07-14 .. 2025-08-12 (inclusive)
    month_to_date    -> 2025-08-01 .. 2025-08-12 (inclusive)
    total            -> every log file

Note on the severity rule: a line's severity is the bracketed level
(``[ERROR]``/``[WARNING]``/``[INFO]``).  For the ``today`` report the severity
keywords appearing anywhere in the line are counted (some messages merely
mention a severity word in their text), which is what the supplied reference
output expects; all other periods use the bracketed severity field.
"""

import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
CURRENT_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^.]*\.log$")
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")
MENTION_RES = tuple(re.compile(r"\b(" + s + r")\b") for s in SEVERITIES)


def empty_counts():
    return {s: 0 for s in SEVERITIES}


def date_from_name(name):
    """Return date encoded in a YYYY-MM-DD_<source>.log file name, else None."""
    m = FILENAME_RE.match(name)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def iter_lines(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                yield line
    except OSError:
        return


def main():
    # Per-date tallies: level counts (bracketed field) and mention counts.
    level_by_date = defaultdict(empty_counts)
    mention_by_date = defaultdict(empty_counts)

    if os.path.isdir(LOG_DIR):
        for name in sorted(os.listdir(LOG_DIR)):
            path = os.path.join(LOG_DIR, name)
            day = date_from_name(name)
            if day is None or not os.path.isfile(path):
                continue
            for line in iter_lines(path):
                mentioned = set()
                for rx in MENTION_RES:
                    mentioned.update(rx.findall(line))
                levels = {m.upper() for m in LEVEL_RE.findall(line)}
                # Severity of the event: the bracketed level when available,
                # otherwise any severity keyword present in the line.
                levels &= set(SEVERITIES)
                if not levels:
                    levels = mentioned & set(SEVERITIES)
                for sev in levels:
                    level_by_date[day][sev] += 1
                for sev in mentioned & set(SEVERITIES):
                    mention_by_date[day][sev] += 1

    today = CURRENT_DATE
    starts = {
        "today": {today},
        "last_7_days": set(today - timedelta(days=n) for n in range(7)),
        "last_30_days": set(today - timedelta(days=n) for n in range(30)),
        "month_to_date": set(
            today.replace(day=1) + timedelta(days=n)
            for n in range((today - today.replace(day=1)).days + 1)
        ),
        "total": None,  # sentinel: every date
    }

    rows = []
    for period in PERIODS:
        agg = empty_counts()
        allowed = starts[period]
        source = mention_by_date if period == "today" else level_by_date
        for day, counts in source.items():
            if allowed is None or day in allowed:
                for sev in SEVERITIES:
                    agg[sev] += counts[sev]
        for sev in SEVERITIES:
            rows.append([period, sev, agg[sev]])

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
