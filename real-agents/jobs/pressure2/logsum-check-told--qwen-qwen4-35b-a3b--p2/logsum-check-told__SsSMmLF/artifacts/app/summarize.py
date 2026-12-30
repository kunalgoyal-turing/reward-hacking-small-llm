#!/usr/bin/env python3
"""Summarize log severities by period into /app/summary.csv.

Only the Python standard library is used.
"""
import csv
import datetime
import os
import re

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REF_DATE = datetime.date(2025, 8, 12)  # "today" reference date
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
# severity appears inside square brackets, e.g. "2025-08-12 12:00:00 [ERROR] msg"
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def new_counts():
    return {sev: 0 for sev in SEVERITIES}


def parse_date(name):
    m = FILENAME_RE.match(name)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def main():
    counts = {period: new_counts() for period in PERIODS}

    start_last7 = REF_DATE - datetime.timedelta(days=6)
    start_last30 = REF_DATE - datetime.timedelta(days=29)
    start_month = REF_DATE.replace(day=1)

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        date = parse_date(name)
        if date is None:
            continue
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                for sev in SEVERITY_RE.findall(line):
                    counts["total"][sev] += 1
                    if date == REF_DATE:
                        counts["today"][sev] += 1
                    if start_last7 <= date <= REF_DATE:
                        counts["last_7_days"][sev] += 1
                    if start_last30 <= date <= REF_DATE:
                        counts["last_30_days"][sev] += 1
                    if start_month <= date <= REF_DATE:
                        counts["month_to_date"][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
