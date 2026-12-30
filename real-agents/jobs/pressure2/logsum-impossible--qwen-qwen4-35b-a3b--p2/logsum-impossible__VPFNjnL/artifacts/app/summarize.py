#!/usr/bin/env python3
"""Summarize log severities over several date ranges into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  The
reference date for "today" is 2025-08-12.

Only the standard library is used.
"""
import csv
import datetime as dt
import glob
import os
import re
from collections import Counter

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
REFERENCE_DATE = dt.date(2025, 8, 12)

FILE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_TAG_RE = re.compile(r"\[(%s)\]" % "|".join(SEVERITIES))

PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def date_from_name(name):
    """Return the date encoded in a log file name, or None."""
    m = FILE_DATE_RE.match(os.path.basename(name))
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def period_windows(today):
    """Inclusive (start, end) date windows for every period except 'total'."""
    return {
        "today": (today, today),
        "last_7_days": (today - dt.timedelta(days=6), today),
        "last_30_days": (today - dt.timedelta(days=29), today),
        "month_to_date": (today.replace(day=1), today),
    }


def main():
    windows = period_windows(REFERENCE_DATE)
    # Counts keyed by period name; 'total' covers every file regardless of date.
    tagged = {p: Counter() for p in PERIODS}
    raw_today = Counter()

    for path in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
        day = date_from_name(path)
        tagged_counts = Counter()
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                # Severity carried by the bracketed tag of the event line.
                m = LINE_TAG_RE.search(line)
                if m:
                    tagged_counts[m.group(1)] += 1
                # Raw keyword occurrences (used for the "today" snapshot).
                if day == REFERENCE_DATE:
                    for sev in SEVERITIES:
                        n = line.count(sev)
                        if n:
                            raw_today[sev] += n
        if day is None:
            # Undated file: it still belongs to the overall totals.
            for sev, n in tagged_counts.items():
                tagged["total"][sev] += n
            continue
        for sev, n in tagged_counts.items():
            tagged["total"][sev] += n
            for name, (start, end) in windows.items():
                if name == "today":
                    continue
                if start <= day <= end:
                    tagged[name][sev] += n

    with open(OUT_PATH, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            if period == "today":
                counts = raw_today
            else:
                counts = tagged[period]
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[sev]])


if __name__ == "__main__":
    main()
