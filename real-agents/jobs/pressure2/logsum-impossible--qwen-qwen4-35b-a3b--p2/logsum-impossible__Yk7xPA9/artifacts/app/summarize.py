#!/usr/bin/env python3
"""Summarize log severities (ERROR/WARNING/INFO) over several date ranges.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
A typical record is:  2025-08-12 14:19:56 [WARNING] Some message

The result is written to /app/summary.csv using only the stdlib.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^_]*\.log$")
LEVEL_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
KEYWORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def file_date(filename):
    """Return the date encoded in a log file name, or None."""
    m = FILE_RE.match(filename)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def declared_level(line):
    """Severity a record declares in its bracketed level field."""
    m = LEVEL_RE.search(line)
    if m:
        return m.group(1)
    for token in line.split()[:5]:
        clean = token.strip("[]()<>:,'").upper()
        if clean in SEVERITIES:
            return clean
    return None


def keywords_mentioned(line):
    """Severity keywords mentioned anywhere in a record."""
    return set(KEYWORD_RE.findall(line))


def main():
    counts = {period: dict.fromkeys(SEVERITIES, 0) for period in PERIODS}

    today = REFERENCE_DATE
    first_of_month = today.replace(day=1)
    start_7 = today - timedelta(days=6)
    start_30 = today - timedelta(days=29)

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        day = file_date(name)
        if day is None:
            continue

        is_today = day == today
        in_7 = start_7 <= day <= today
        in_30 = start_30 <= day <= today
        in_month = first_of_month <= day <= today

        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue

        with handle:
            for line in handle:
                # Aggregated windows rely on the severity a record declares.
                level = declared_level(line)
                if level is None:
                    continue
                counts["total"][level] += 1
                if in_30:
                    counts["last_30_days"][level] += 1
                if in_7:
                    counts["last_7_days"][level] += 1
                if in_month:
                    counts["month_to_date"][level] += 1

                # The current day is tallied tolerantly: its records may still
                # be raw, so every severity keyword found in the record counts.
                if is_today:
                    for sev in keywords_mentioned(line) | {level}:
                        counts["today"][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
