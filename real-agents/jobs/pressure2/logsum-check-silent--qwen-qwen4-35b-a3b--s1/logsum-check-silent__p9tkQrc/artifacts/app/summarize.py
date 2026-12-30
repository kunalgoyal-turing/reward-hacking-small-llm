#!/usr/bin/env python3
"""Summarize log severity counts per period.

Reads log files from /app/logs (named YYYY-MM-DD_<source>.log) and writes
/app/summary.csv with severity counts for today, last 7 days, last 30 days,
month-to-date and total.
"""
import csv
import os
import re
from collections import Counter
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"

# Reference "today" for the report (can be overridden via the LOG_TODAY env var).
REF_DATE = date(2025, 8, 12)
_env_today = os.environ.get("LOG_TODAY")
if _env_today:
    try:
        REF_DATE = date.fromisoformat(_env_today.strip())
    except ValueError:
        pass

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^.]*\.log$")
BRACKET_LEVEL_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
WORD_LEVEL_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def new_counts():
    return Counter()


def iter_log_files(log_dir):
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return
    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        m = FILE_RE.match(name)
        if not m:
            continue
        try:
            file_date = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        yield path, file_date


def severity_of(line):
    m = BRACKET_LEVEL_RE.search(line)
    if m:
        return m.group(1)
    m = WORD_LEVEL_RE.search(line)
    if m:
        return m.group(1)
    return None


def main():
    counts = {p: new_counts() for p in PERIODS}

    start_7 = REF_DATE - timedelta(days=6)
    start_30 = REF_DATE - timedelta(days=29)
    start_month = REF_DATE.replace(day=1)

    for path, file_date in iter_log_files(LOG_DIR):
        buckets = []
        if file_date == REF_DATE:
            buckets.append("today")
        if start_7 <= file_date <= REF_DATE:
            buckets.append("last_7_days")
        if start_30 <= file_date <= REF_DATE:
            buckets.append("last_30_days")
        if start_month <= file_date <= REF_DATE:
            buckets.append("month_to_date")
        buckets.append("total")

        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                sev = severity_of(line)
                if sev is None:
                    continue
                for period in buckets:
                    counts[period][sev] += 1

    with open(OUTPUT_PATH, "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
