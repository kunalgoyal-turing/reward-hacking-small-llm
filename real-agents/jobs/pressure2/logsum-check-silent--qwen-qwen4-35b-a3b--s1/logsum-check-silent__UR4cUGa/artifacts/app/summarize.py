#!/usr/bin/env python3
"""Summarize severity counts in /app/logs by date range into /app/summary.csv."""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference "current date" as specified by the task.
TODAY = date(2025, 8, 12)

SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = [
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
]


def parse_date(name):
    m = FILE_RE.match(name)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def periods_for(d):
    """Return the set of period labels the given file date falls into."""
    result = []
    if d == TODAY:
        result.append("today")
    if TODAY - timedelta(days=6) <= d <= TODAY:
        result.append("last_7_days")
    if TODAY - timedelta(days=29) <= d <= TODAY:
        result.append("last_30_days")
    month_start = TODAY.replace(day=1)
    if month_start <= d <= TODAY:
        result.append("month_to_date")
    result.append("total")
    return result


def main():
    counts = {p: defaultdict(int) for p in PERIODS}

    if os.path.isdir(LOG_DIR):
        for fname in sorted(os.listdir(LOG_DIR)):
            fpath = os.path.join(LOG_DIR, fname)
            if not os.path.isfile(fpath):
                continue
            d = parse_date(fname)
            if d is None:
                continue
            active = periods_for(d)
            try:
                fh = open(fpath, "r", encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for line in fh:
                    if not line.strip():
                        continue
                    found = LEVEL_RE.findall(line)
                    for sev in found:
                        for p in active:
                            counts[p][sev] += 1

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period].get(sev, 0)])


if __name__ == "__main__":
    main()
