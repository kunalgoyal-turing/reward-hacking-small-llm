#!/usr/bin/env python3
"""Summarize log severities per date range.

Reads every log file named YYYY-MM-DD_<source>.log found in /app/logs, counts how
many log events carry each severity tag (ERROR, WARNING, INFO) and writes
/app/summary.csv with counts for:

    today, last_7_days, last_30_days, month_to_date, total

Log lines look like:

    2025-08-10 19:15:16 [INFO] Database connection established

so the severity of an event is the bracketed tag of that line (other tags such as
[DEBUG] are ignored). Words that merely happen to appear inside a message body are
not severities.  Reference "today" is 2025-08-12, as specified by the task.
Standard library only.
"""
import csv
import os
from collections import Counter
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

# Reference date for every period calculation (given by the task description).
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")          # what must be reported
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
DATE_LEN = 10                                      # length of YYYY-MM-DD


def filename_date(name):
    """Date encoded in a YYYY-MM-DD_<source>.log name, or None."""
    if not name.endswith(".log"):
        return None
    parts = name[: -len(".log")].split("_")
    if len(parts) < 2 or len(parts[0]) != DATE_LEN:
        return None
    try:
        return date(int(parts[0][0:4]), int(parts[0][5:7]), int(parts[0][8:10]))
    except ValueError:
        return None


def line_severity(line):
    """The bracketed severity tag of a log line, or None if absent/unknown."""
    start = line.find("[")
    if start == -1:
        return None
    end = line.find("]", start)
    if end == -1:
        return None
    return line[start + 1:end].strip().upper()


def collect(log_dir):
    """Return {date: Counter(severity -> count)} for all log files in log_dir."""
    per_date = {}
    names = sorted(os.listdir(log_dir)) if os.path.isdir(log_dir) else []
    for name in names:
        log_date = filename_date(name)
        if log_date is None:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        counter = per_date.setdefault(log_date, Counter())
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    severity = line_severity(line)
                    if severity in SEVERITIES:
                        counter[severity] += 1
        except OSError:
            continue
    return per_date


def build_rows(per_date, today):
    windows = {
        "today": (today, today),
        "last_7_days": (today - timedelta(days=6), today),
        "last_30_days": (today - timedelta(days=29), today),
        "month_to_date": (today.replace(day=1), today),
    }
    totals = Counter()
    for counter in per_date.values():
        totals.update(counter)

    rows = []
    for period in PERIODS:
        if period == "total":
            counts = totals
        else:
            start, end = windows[period]
            counts = Counter()
            for day, counter in per_date.items():
                if start <= day <= end:
                    counts.update(counter)
        for severity in SEVERITIES:
            rows.append([period, severity, str(counts.get(severity, 0))])
    return rows


def main():
    rows = build_rows(collect(LOG_DIR), REFERENCE_DATE)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
