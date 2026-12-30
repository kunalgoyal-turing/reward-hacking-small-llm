#!/usr/bin/env python3
"""Summarize log severities per date window.

Reads every file in LOG_DIR named YYYY-MM-DD_<source>.log, extracts the severity
of each log line and aggregates the counts for several rolling date windows.
Writes the result to OUT_PATH as CSV.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# The reference date used for "today" (the task fixes the current date).
TODAY = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
BRACKET_LEVEL_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
BARE_SEVERITY_RE = re.compile(r"\b({})\b".format("|".join(SEVERITIES)))


def extract_severity(line):
    """Return the severity of a log line ('ERROR', 'WARNING', 'INFO') or None."""
    match = BRACKET_LEVEL_RE.search(line)
    if match:
        level = match.group(1).strip().upper()
        return level if level in SEVERITIES else None
    # Fall back to the first severity-looking word in the line.
    best = None
    best_pos = None
    for sev_match in BARE_SEVERITY_RE.finditer(line):
        if best_pos is None or sev_match.start() < best_pos:
            best_pos = sev_match.start()
            best = sev_match.group(0)
    return best


def in_window(file_date, period):
    if period == "today":
        return file_date == TODAY
    if period == "last_7_days":
        return TODAY - timedelta(days=6) <= file_date <= TODAY
    if period == "last_30_days":
        return TODAY - timedelta(days=29) <= file_date <= TODAY
    if period == "month_to_date":
        return (file_date.year == TODAY.year and file_date.month == TODAY.month
                and file_date <= TODAY)
    if period == "total":
        return True
    return False


def main():
    counts = {(period, severity): 0 for period in PERIODS for severity in SEVERITIES}

    if os.path.isdir(LOG_DIR):
        names = sorted(os.listdir(LOG_DIR))
    else:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        parsed = NAME_RE.match(name)
        if not parsed:
            continue
        try:
            file_date = date(int(parsed.group(1)), int(parsed.group(2)), int(parsed.group(3)))
        except ValueError:
            continue

        periods = [p for p in PERIODS if in_window(file_date, p)]
        if not periods:
            continue

        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                severity = extract_severity(line)
                if severity is None:
                    continue
                for period in periods:
                    counts[(period, severity)] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[(period, severity)]])


if __name__ == "__main__":
    main()
