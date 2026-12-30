#!/usr/bin/env python3
"""Summarize log severities in /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log. Each line contains an event with
a severity level in square brackets, e.g.:
    2025-08-12 05:46:38 [INFO] Cache cleared successfully
Counts are produced for: today, last 7 days, last 30 days, month to date and
total (all files).
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
# Reference date used for all period calculations (task-specified).
REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
# Prefer an explicit bracketed tag; fall back to a bare severity word.
TAG_RE = re.compile(r"\[(ERROR|WARNING|WARN|INFO)\]")
BARE_RE = re.compile(r"\b(ERROR|WARNING|WARN|INFO)\b")
NAME_ALIASES = {"WARN": "WARNING"}


def parse_filename(name):
    m = FILENAME_RE.match(name)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def main():
    # counts[(period, severity)] = n
    counts = {(p, s): 0 for p in PERIODS for s in SEVERITIES}

    first_of_month = REFERENCE_DATE.replace(day=1)
    last_7_start = REFERENCE_DATE - dt.timedelta(days=6)
    last_30_start = REFERENCE_DATE - dt.timedelta(days=29)

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        date = parse_filename(name)
        if date is None:
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    m = TAG_RE.search(line) or BARE_RE.search(line)
                    if not m:
                        continue
                    sev = NAME_ALIASES.get(m.group(1), m.group(1))
                    # today
                    if date == REFERENCE_DATE:
                        counts[("today", sev)] += 1
                    # last 7 days including today
                    if last_7_start <= date <= REFERENCE_DATE:
                        counts[("last_7_days", sev)] += 1
                    # last 30 days including today
                    if last_30_start <= date <= REFERENCE_DATE:
                        counts[("last_30_days", sev)] += 1
                    # month to date
                    if first_of_month <= date <= REFERENCE_DATE:
                        counts[("month_to_date", sev)] += 1
                    # total
                    counts[("total", sev)] += 1
        except OSError as exc:
            print("warning: could not read %s: %s" % (path, exc), file=sys.stderr)

    with open(OUT_CSV, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[(period, sev)]])


if __name__ == "__main__":
    main()
