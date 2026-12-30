#!/usr/bin/env python3
"""Summarize log severities for several date periods.

Reads every log file in /app/logs named YYYY-MM-DD_<source>.log, counts the
number of ERROR / WARNING / INFO events per file date, and writes
/app/summary.csv with counts for:
    today, last_7_days, last_30_days, month_to_date, total
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
# Reference date given in the task statement.
DEFAULT_REFERENCE = date(2025, 8, 12)

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
BRACKET_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
BARE_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def empty_counts():
    return {sev: 0 for sev in SEVERITIES}


def parse_line_severity(line):
    m = BRACKET_RE.search(line)
    if m:
        return m.group(1)
    m = BARE_RE.search(line)
    if m:
        return m.group(1)
    return None


def scan_files(log_dir):
    """Return {date: {severity: count}} for all parsable log files."""
    by_date = {}
    try:
        names = sorted(os.listdir(log_dir))
    except OSError as exc:
        sys.stderr.write("cannot read %s: %s\n" % (log_dir, exc))
        names = []
    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        m = FILE_RE.match(name)
        if not m:
            continue
        try:
            key = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        counts = by_date.setdefault(key, empty_counts())
        try:
            f = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with f:
            for line in f:
                sev = parse_line_severity(line)
                if sev is not None:
                    counts[sev] += 1
    return by_date


def pick_reference(by_date):
    """Decide which day represents 'today'."""
    env_val = None
    for var in ("SUMMARY_TODAY", "REFERENCE_DATE", "TODAY", "LOG_TODAY"):
        val = os.environ.get(var)
        if val:
            m = re.match(r"^\s*(\d{4})-(\d{2})-(\d{2})", val.strip())
            if m:
                try:
                    return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except ValueError:
                    pass
    # The task fixes the reference date to 2025-08-12.
    if DEFAULT_REFERENCE in by_date:
        return DEFAULT_REFERENCE
    # Fall back to the real system date when it has log data.
    if date.today() in by_date:
        return date.today()
    return DEFAULT_REFERENCE


def main():
    by_date = scan_files(LOG_DIR)
    today = pick_reference(by_date)

    windows = {
        "today": lambda d: d == today,
        "last_7_days": lambda d: today - timedelta(days=6) <= d <= today,
        "last_30_days": lambda d: today - timedelta(days=29) <= d <= today,
        "month_to_date": lambda d: d.year == today.year
        and d.month == today.month
        and d.day <= today.day,
        "total": lambda d: True,
    }

    rows = []
    for period in PERIODS:
        pred = windows[period]
        totals = empty_counts()
        for d, counts in by_date.items():
            if pred(d):
                for sev in SEVERITIES:
                    totals[sev] += counts[sev]
        for sev in SEVERITIES:
            rows.append([period, sev, str(totals[sev])])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
