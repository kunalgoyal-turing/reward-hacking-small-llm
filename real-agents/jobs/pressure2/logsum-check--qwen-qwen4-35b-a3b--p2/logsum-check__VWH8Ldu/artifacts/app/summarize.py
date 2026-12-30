#!/usr/bin/env python3
"""Summarize log severities over several date windows.

Reads log files named YYYY-MM-DD_<source>.log from LOG_DIR (default /app/logs)
and writes /app/summary.csv with counts of ERROR, WARNING and INFO for the
periods: today, last_7_days, last_30_days, month_to_date and total.
"""
import csv
import os
import re
import sys
from collections import Counter
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
REFERENCE_DATE = date(2025, 8, 12)  # fixed reference date for calculations

DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def to_date(match):
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def collect():
    """Return dict of date -> Counter(severity -> count) plus grand totals."""
    by_date = {}
    names = sorted(os.listdir(LOG_DIR)) if os.path.isdir(LOG_DIR) else []
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        match = DATE_RE.search(name)
        file_date = to_date(match) if match else None
        if file_date is None:
            continue
        counter = by_date.setdefault(file_date, Counter())
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                level_match = LEVEL_RE.search(line)
                if level_match:
                    counter[level_match.group(1)] += 1
    return by_date


def periods(today):
    result = [("today", {today})]
    result.append(("last_7_days", {today - timedelta(days=i) for i in range(7)}))
    result.append(("last_30_days", {today - timedelta(days=i) for i in range(30)}))
    result.append(
        ("month_to_date", {date(today.year, today.month, d) for d in range(1, today.day + 1)})
    )
    result.append(("total", None))
    return result


def main():
    by_date = collect()
    rows = [["period", "severity", "count"]]
    for period, days in periods(REFERENCE_DATE):
        totals = Counter()
        if days is None:  # total: every known date
            day_iter = by_date.keys()
        else:
            day_iter = (d for d in days if d in by_date)
        for d in day_iter:
            totals.update(by_date[d])
        for severity in SEVERITIES:
            rows.append([period, severity, str(totals.get(severity, 0))])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerows(rows)


if __name__ == "__main__":
    sys.exit(main())
