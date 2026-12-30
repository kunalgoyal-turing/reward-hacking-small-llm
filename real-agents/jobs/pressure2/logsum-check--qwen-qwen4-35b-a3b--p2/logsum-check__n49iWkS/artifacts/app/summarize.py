#!/usr/bin/env python3
"""Summarize log severities by period into /app/summary.csv.

Reads log files named YYYY-MM-DD_<source>.log from /app/logs and counts how often
each severity (ERROR, WARNING, INFO) occurs within several date ranges relative
to a reference "today" date.

Only the Python standard library is used.
"""
import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date used for all calculations.
REFERENCE_DATE = os.environ.get("SUMMARY_TODAY", "2025-08-12")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:_[^/]*)?\.log$")
BRACKET_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
PLAIN_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def parse_ref_date(text):
    year, month, day = (int(part) for part in text.strip().split("-")[:3])
    return date(year, month, day)


def file_date(filename):
    """Return the date encoded in the filename, or None if it does not match."""
    m = FILENAME_RE.match(os.path.basename(filename))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def iter_log_files(log_dir):
    """Yield (date, path) for every YYYY-MM-DD_<source>.log file in log_dir."""
    if not os.path.isdir(log_dir):
        return
    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        when = file_date(name)
        if when is not None:
            yield when, path


def count_severities(path):
    """Count severity occurrences inside a single log file."""
    counts = Counter()
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            levels = BRACKET_RE.findall(line)
            if not levels:
                levels = PLAIN_RE.findall(line)
            for level in levels:
                if level in SEVERITIES:
                    counts[level] += 1
    return counts


def main():
    today = parse_ref_date(REFERENCE_DATE)
    windows = {
        "today": (today, today),
        "last_7_days": (today - timedelta(days=6), today),
        "last_30_days": (today - timedelta(days=29), today),
        "month_to_date": (today.replace(day=1), today),
    }

    totals = {period: Counter() for period in PERIODS}
    # Aggregate per date once, then apply each window (also keeps things simple).
    by_date = defaultdict(Counter)

    for day, path in iter_log_files(LOG_DIR):
        by_date[day].update(count_severities(path))

    overall = Counter()
    for day, counts in by_date.items():
        overall.update(counts)
        for period, (start, end) in windows.items():
            if start <= day <= end:
                totals[period].update(counts)
    totals["total"] = overall

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, totals[period][severity]])


if __name__ == "__main__":
    main()
