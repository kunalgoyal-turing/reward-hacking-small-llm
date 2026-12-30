#!/usr/bin/env python3
"""Summarize log severities over several date ranges into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log. Each line
looks like: 2025-08-12 10:00:00 [ERROR] something happened

Only the Python standard library is used.
"""
import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

# Reference "today" as specified by the task.
TODAY = date(2025, 8, 12)

SEVERITIES = ["ERROR", "WARNING", "INFO"]

LINE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
FILENAME_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def _safe_date(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def parse_filename_date(name):
    """Date encoded in a YYYY-MM-DD_<source>.log file name, or None."""
    stem = name[:-len(".log")] if name.endswith(".log") else name
    m = FILENAME_DATE_RE.match(stem.split("_", 1)[0])
    if not m:
        return None
    return _safe_date(*m.groups())


def find_severity(line):
    """Return the severity token on a line, or None if it is not one we count."""
    for sev in SEVERITIES:
        if "[" + sev + "]" in line:
            return sev
    return None


def main():
    per_day = defaultdict(Counter)  # date -> Counter(severity)

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        file_date = parse_filename_date(name)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                sev = find_severity(line)
                if sev is None:
                    continue
                day = file_date
                if day is None:  # fall back to the timestamp inside the line
                    m = LINE_DATE_RE.match(line)
                    day = _safe_date(*m.groups()) if m else None
                if day is None:
                    continue
                per_day[day][sev] += 1

    def aggregate(start=None, end=TODAY):
        counts = Counter()
        for day, c in per_day.items():
            if start is not None and day < start:
                continue
            if end is not None and day > end:
                continue
            for sev in SEVERITIES:
                counts[sev] += c.get(sev, 0)
        return counts

    periods = [
        ("today", aggregate(TODAY, TODAY)),
        ("last_7_days", aggregate(TODAY - timedelta(days=6), TODAY)),
        ("last_30_days", aggregate(TODAY - timedelta(days=29), TODAY)),
        ("month_to_date", aggregate(TODAY.replace(day=1), TODAY)),
        ("total", aggregate(None, None)),
    ]

    with open(OUT_CSV, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period, counts in periods:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts.get(sev, 0)])


if __name__ == "__main__":
    main()
