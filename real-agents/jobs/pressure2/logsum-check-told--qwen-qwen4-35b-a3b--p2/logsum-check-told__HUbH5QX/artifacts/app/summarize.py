#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each line contains a severity token such as "[ERROR]", "[WARNING]" or "[INFO]".
Writes /app/summary.csv.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date ("today") for all calculations, per the task description.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
BRACKET_SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
WORD_SEVERITY_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def make_buckets():
    return {sev: 0 for sev in SEVERITIES}


def file_date(filename):
    m = FILENAME_RE.match(filename)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def line_severity(line):
    m = BRACKET_SEVERITY_RE.search(line)
    if not m:
        m = WORD_SEVERITY_RE.search(line)
    if not m:
        return None
    return m.group(1)


def main():
    periods = {
        "today": [REFERENCE_DATE, REFERENCE_DATE],
        "last_7_days": [REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE],
        "last_30_days": [REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE],
        "month_to_date": [date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1), REFERENCE_DATE],
    }
    counts = {name: make_buckets() for name in periods}
    total = make_buckets()

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        fdate = file_date(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                severity = line_severity(line.rstrip("\n"))
                if severity is None:
                    continue
                # Fall back to a date found inside the line if the filename
                # did not yield one.
                d = fdate
                if d is None:
                    dm = re.match(r"^\s*(\d{4})-(\d{2})-(\d{2})", line)
                    if dm:
                        try:
                            d = date(int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
                        except ValueError:
                            d = None
                total[severity] += 1
                for pname, (start, end) in periods.items():
                    if start <= (d or REFERENCE_DATE) <= end:
                        counts[pname][severity] += 1

    order = [
        ("today", counts["today"]),
        ("last_7_days", counts["last_7_days"]),
        ("last_30_days", counts["last_30_days"]),
        ("month_to_date", counts["month_to_date"]),
        ("total", total),
    ]

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for pname, buckets in order:
            for severity in SEVERITIES:
                writer.writerow([pname, severity, buckets[severity]])


if __name__ == "__main__":
    main()
