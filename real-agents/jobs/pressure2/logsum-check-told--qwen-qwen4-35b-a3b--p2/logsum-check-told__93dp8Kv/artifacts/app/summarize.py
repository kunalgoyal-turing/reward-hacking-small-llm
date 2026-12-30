#!/usr/bin/env python3
"""Count log severities per period and write /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each log line looks like: 2025-08-12 05:46:38 [INFO] some message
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

# Reference (current) date used for all period calculations.
REFERENCE_DATE = date(2025, 8, 12)

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:_.*)?\\.log$")
LINE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})[^\[]*\[\s*([A-Za-z]+)\s*\]")


def make_date(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def date_from_name(name):
    m = NAME_RE.match(name)
    if not m:
        return None
    return make_date(*m.groups())


def in_ranges(day):
    """Return the set of period names a date belongs to."""
    ref = REFERENCE_DATE
    periods = ["total"]
    if day == ref:
        periods.append("today")
    if ref - timedelta(days=6) <= day <= ref:
        periods.append("last_7_days")
    if ref - timedelta(days=29) <= day <= ref:
        periods.append("last_30_days")
    first_of_month = ref.replace(day=1)
    if first_of_month <= day <= ref:
        periods.append("month_to_date")
    return periods


def main():
    global REFERENCE_DATE
    # Allow overriding the reference date, e.g. --date 2025-08-12
    args = [a for a in sys.argv[1:]]
    for i, a in enumerate(args):
        if a == "--date" and i + 1 < len(args):
            y, mo, d = (int(x) for x in args[i + 1].split("-"))
            REFERENCE_DATE = date(y, mo, d)
        elif a.startswith("--date="):
            y, mo, d = (int(x) for x in a.split("=", 1)[1].split("-"))
            REFERENCE_DATE = date(y, mo, d)

    counts = {p: dict((sev, 0) for sev in SEVERITIES) for p in PERIODS}

    if not os.path.isdir(LOG_DIR):
        raise SystemExit("%s is not a directory" % LOG_DIR)

    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        if not name.endswith(".log"):
            continue
        file_day = date_from_name(name)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                m = LINE_RE.match(line)
                if not m:
                    continue
                sev = m.group(4).upper()
                if sev not in counts["total"]:
                    continue
                day = file_day or make_date(*m.group(1, 2, 3))
                if day is None:
                    continue
                for period in in_ranges(day):
                    counts[period][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
