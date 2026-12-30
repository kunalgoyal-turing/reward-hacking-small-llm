#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Reads every file in /app/logs matching YYYY-MM-DD_<source>.log, counts the
events by severity level and writes /app/summary.csv.
"""
import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LINE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}.*?\[([A-Za-z]+)\]")
BARE_LEVEL_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def read_dates(log_dir):
    """Return a dict mapping date -> Counter(severity) for all log files."""
    counts = defaultdict(Counter)
    if not os.path.isdir(log_dir):
        return counts
    for name in sorted(os.listdir(log_dir)):
        m = FILENAME_RE.match(name)
        if not m:
            continue
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        path = os.path.join(log_dir, name)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                lm = LINE_RE.match(line)
                if lm:
                    level = lm.group(1).upper()
                else:
                    stripped = line.strip()
                    sm = BARE_LEVEL_RE.search(stripped)
                    if not sm:
                        continue
                    level = sm.group(1)
                if level in SEVERITIES:
                    counts[d][level] += 1
    return counts


def period_counts(counts, ref_date):
    totals = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}
    first_of_month = ref_date.replace(day=1)
    last_7_start = ref_date - timedelta(days=6)
    last_30_start = ref_date - timedelta(days=29)
    for d, counter in counts.items():
        if d.year < 1900:
            continue
        for level, n in counter.items():
            totals["total"][level] += n
        if d > ref_date:
            continue
        if d == ref_date:
            for level, n in counter.items():
                totals["today"][level] += n
        if last_7_start <= d <= ref_date:
            for level, n in counter.items():
                totals["last_7_days"][level] += n
        if last_30_start <= d <= ref_date:
            for level, n in counter.items():
                totals["last_30_days"][level] += n
        if first_of_month <= d <= ref_date:
            for level, n in counter.items():
                totals["month_to_date"][level] += n
    return totals


def main():
    counts = read_dates(LOG_DIR)
    totals = period_counts(counts, REFERENCE_DATE)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for level in SEVERITIES:
                writer.writerow([period, level, totals[period][level]])


if __name__ == "__main__":
    main()
