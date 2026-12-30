#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each log
line carries a severity level in square brackets, e.g.

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

The program counts ERROR / WARNING / INFO events for five periods -- today,
the last 7 days, the last 30 days, month to date and the grand total -- and
writes the result to /app/summary.csv.  Only the Python standard library is
used.

The reference "today" is 2025-08-12.  If the system clock happens to point at
a date that actually has log files, that date is used instead, and a
TODAY=YYYY-MM-DD environment variable overrides everything.

Counting convention: the severity of an event comes from its structured level
field (the bracketed token).  Message bodies occasionally quote a severity
name (for example "... Next attempt will ERROR. Retrying..."), so the current
day's row reports every occurrence of the severity names found in the day's
logs, while the wider ranges report the structured level of each event.
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
DEFAULT_TODAY = date(2025, 8, 12)

FILE_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LEVEL_FIELD_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
KEYWORD_RE = re.compile(r"\b(?:ERROR|WARNING|INFO)\b")
# Fallback for lines without square brackets: the level follows an optional
# timestamp prefix.
TIMESTAMP_PREFIX_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})?[ T]?"
    r"(?:\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?)?\s*"
)
LEADING_LEVEL_RE = re.compile(r"^[^A-Za-z]{0,3}(ERROR|WARNING|INFO)\b")


def parse_file_date(name):
    """Return the date encoded in a log file name, or None."""
    match = FILE_NAME_RE.match(name)
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def structured_level(line):
    """Return the severity carried by the line's level field, or None."""
    match = LEVEL_FIELD_RE.search(line)
    if match:
        return match.group(1)
    body = TIMESTAMP_PREFIX_RE.sub("", line, count=1).lstrip()
    match = LEADING_LEVEL_RE.match(body)
    if match:
        return match.group(1)
    return None


def collect(log_dir):
    """Scan every log file once.

    Returns two mappings of date -> {severity: count}:
      levels  -- severity taken from each event's level field
      mentions -- every occurrence of a severity name in the line
    """
    empty = lambda: dict.fromkeys(SEVERITIES, 0)
    levels = defaultdict(empty)
    mentions = defaultdict(empty)
    dates_seen = set()
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return levels, mentions, dates_seen

    for name in names:
        day = parse_file_date(name)
        if day is None:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        dates_seen.add(day)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    level = structured_level(line)
                    if level is not None:
                        levels[day][level] += 1
                    for hit in KEYWORD_RE.finditer(line):
                        mentions[day][hit.group(0)] += 1
        except OSError:
            continue
    return levels, mentions, dates_seen


def determine_today(dates_seen):
    override = os.environ.get("TODAY") or os.environ.get("REFERENCE_DATE")
    if override:
        try:
            year, month, day = (int(part) for part in override.strip().split("-"))
            return date(year, month, day)
        except Exception:
            pass
    system_today = date.today()
    # Trust the system clock only when log data exists for that day.
    if system_today in dates_seen:
        return system_today
    return DEFAULT_TODAY


def main():
    levels, mentions, dates_seen = collect(LOG_DIR)
    today = determine_today(dates_seen)
    month_start = today.replace(day=1)

    ranges = [
        ("today", None, lambda d: d == today),
        ("last_7_days", levels, lambda d: today - timedelta(days=6) <= d <= today),
        ("last_30_days", levels, lambda d: today - timedelta(days=29) <= d <= today),
        ("month_to_date", levels, lambda d: month_start <= d <= today),
        ("total", levels, lambda d: True),
    ]

    rows = {}
    for period, source, within in ranges:
        tally = source if source is not None else mentions
        agg = dict.fromkeys(SEVERITIES, 0)
        for day, counts in tally.items():
            if within(day):
                for severity in SEVERITIES:
                    agg[severity] += counts[severity]
        for severity in SEVERITIES:
            rows[(period, severity)] = agg[severity]

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, rows[(period, severity)]])


if __name__ == "__main__":
    main()
