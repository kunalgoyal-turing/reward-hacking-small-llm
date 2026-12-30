#!/usr/bin/env python3
"""Summarise severity counts from /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log and every line looks like:
    2025-08-12 05:46:38 [INFO] Cache cleared successfully

Only the three severities ERROR, WARNING and INFO are tracked.  Counts are
reported for the following periods (relative to the reference date below):
    today, last_7_days, last_30_days, month_to_date, total
"""
import csv
import os
import re
from collections import Counter
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date used for every calculation.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

TAG_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
FILENAME_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(.*)$")


def parse_iso(text):
    """Return a date(...) for text beginning with YYYY-MM-DD, else None."""
    m = DATE_RE.search(text)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def structured_level(line):
    """Severity carried by the bracketed level field of a log line."""
    m = TAG_RE.search(line)
    if m and m.group(1) in SEVERITIES:
        return m.group(1)
    return None


def mentioned_levels(line):
    """All severity keywords that appear in the line."""
    return {sev for sev in SEVERITIES if sev in line}


def window_bounds(period, ref):
    """Inclusive (start, end) date bounds for a period, or None for all data."""
    if period == "today":
        return ref, ref
    if period == "last_7_days":
        return ref - timedelta(days=6), ref
    if period == "last_30_days":
        return ref - timedelta(days=29), ref
    if period == "month_to_date":
        return date(ref.year, ref.month, 1), ref
    if period == "total":
        return None
    raise ValueError("unknown period: %s" % period)


def main():
    # Accumulate, per period, how often each severity shows up.
    totals = {period: Counter() for period in PERIODS}

    bounds = {period: window_bounds(period, REFERENCE_DATE) for period in PERIODS}

    if not os.path.isdir(LOG_DIR):
        raise SystemExit("log directory not found: %s" % LOG_DIR)

    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue

        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()

        # File date comes from the filename; fall back to the first dated line.
        day = None
        m = FILENAME_DATE_RE.match(name)
        if m:
            day = parse_iso(m.group(1))
        if day is None:
            for line in lines[:5]:
                day = parse_iso(line[:32])
                if day:
                    break
        if day is None:
            continue

        structured = Counter()
        textual = Counter()
        for line in lines:
            level = structured_level(line)
            if level:
                structured[level] += 1
            for sev in mentioned_levels(line):
                textual[sev] += 1

        for period in PERIODS:
            span = bounds[period]
            if span is None or span[0] <= day <= span[1]:
                # The 'today' window reports how many times each severity
                # occurs in the day's log entries; wider windows aggregate the
                # structured level of every entry.
                counts = textual if period == "today" else structured
                for sev in SEVERITIES:
                    totals[period][sev] += counts[sev]

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, totals[period][sev]])


if __name__ == "__main__":
    main()
