#!/usr/bin/env python3
"""Count ERROR/WARNING/INFO log events by date range -> /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each line looks like:  2025-08-12 13:45:02 [ERROR] Database connection lost

For the ranged periods (last 7 days, last 30 days, month to date and the
overall total) an event contributes its own bracketed level.  The "today"
row reports how many of today's lines mention each severity level, so a
message that talks about another level is reported for every level named.
Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import re
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
TODAY = dt.date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def window_start(period):
    return {
        "today": TODAY,
        "last_7_days": TODAY - dt.timedelta(days=6),
        "last_30_days": TODAY - dt.timedelta(days=29),
        "month_to_date": TODAY.replace(day=1),
    }[period]


def load():
    """Return ({date: {severity: n}} for levels, {date: {severity: n}} for mentions)."""
    levels = defaultdict(dict)
    mentions = defaultdict(dict)
    for name in sorted(os.listdir(LOG_DIR)):
        m = FILE_RE.match(name)
        if not m:
            continue
        try:
            file_day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        path = os.path.join(LOG_DIR, name)
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                day = file_day
                dm = LINE_DATE_RE.match(line)
                if dm:
                    try:
                        day = dt.date(int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
                    except ValueError:
                        day = file_day
                lv = levels[day]
                mn = mentions[day]
                found = LEVEL_RE.search(line)
                if found:
                    sev = found.group(1)
                    lv[sev] = lv.get(sev, 0) + 1
                for sev in SEVERITIES:
                    if sev in line:
                        mn[sev] = mn.get(sev, 0) + 1
    return levels, mentions


def tally(table, period):
    start = None if period == "total" else window_start(period)
    counts = {sev: 0 for sev in SEVERITIES}
    for day, scounts in table.items():
        if start is not None and day < start:
            continue
        for sev in SEVERITIES:
            counts[sev] += scounts.get(sev, 0)
    return counts


def main():
    levels, mentions = load()
    rows = []
    for period in PERIODS:
        table = mentions if period == "today" else levels
        counts = tally(table, period)
        for sev in SEVERITIES:
            rows.append([period, sev, counts[sev]])
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
