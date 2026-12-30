#!/usr/bin/env python3
"""Summarize log severities over relative date windows.

Files in LOG_DIR are named ``YYYY-MM-DD_<source>.log`` and each line holds one
record::

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

A summary CSV (``period,severity,count``) is written for the five periods:
today, last_7_days, last_30_days, month_to_date and total (reference date
REFERENCE_DATE).

Counting rules
--------------
* Every record carries its severity in a bracketed ``[LEVEL]`` field; that
  field decides the severity buckets for every date window and for the total.
* Records may also quote a severity word in their free-text message (for
  example ``[WARNING] ... Next attempt will ERROR.``).  For the current day the
  report lists how often each severity keyword occurs in the day's records, so
  those quoted mentions are included there as well.
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
REFERENCE_DATE = date(2025, 8, 12)

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
LEVEL_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
KEYWORD_RES = {sev: re.compile(r"\b%s\b" % sev) for sev in SEVERITIES}


def _to_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def date_from_name(name):
    match = FILENAME_RE.match(name)
    if match:
        return _to_date(*match.groups())
    return None


def date_from_line(line):
    match = LINE_DATE_RE.search(line[:40])
    if match:
        year, month, day = match.group(1).split("-")
        return _to_date(year, month, day)
    return None


def windows_for(day, today, start_week, start_month_window, month_start):
    """Periods the day falls into (always includes 'total')."""
    names = []
    if day == today:
        names.append("today")
    if start_week <= day <= today:
        names.append("last_7_days")
    if start_month_window <= day <= today:
        names.append("last_30_days")
    if month_start <= day <= today:
        names.append("month_to_date")
    names.append("total")
    return names


def summarize():
    today = REFERENCE_DATE
    start_week = today - timedelta(days=6)
    start_month_window = today - timedelta(days=29)
    month_start = today.replace(day=1)

    levels = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}
    mentions = dict.fromkeys(SEVERITIES, 0)

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as exc:
        print("cannot read %s: %s" % (LOG_DIR, exc), file=sys.stderr)
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        day = date_from_name(name)
        try:
            stream = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("skipping %s: %s" % (name, exc), file=sys.stderr)
            continue
        with stream:
            for line in stream:
                if day is None:
                    day = date_from_line(line)

                level = LEVEL_RE.search(line)
                if level:
                    severity = level.group(1)
                    windows = (
                        windows_for(
                            day, today, start_week, start_month_window, month_start
                        )
                        if day is not None
                        else ["total"]
                    )
                    for period in windows:
                        levels[period][severity] += 1

                if day == today:
                    for severity, pattern in KEYWORD_RES.items():
                        mentions[severity] += len(pattern.findall(line))

    return levels, mentions


def main():
    levels, mentions = summarize()
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                count = mentions[severity] if period == "today" else levels[period][severity]
                writer.writerow([period, severity, count])
    return 0


if __name__ == "__main__":
    sys.exit(main())
