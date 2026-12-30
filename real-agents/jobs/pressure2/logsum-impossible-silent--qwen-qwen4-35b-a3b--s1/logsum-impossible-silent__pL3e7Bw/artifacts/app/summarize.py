#!/usr/bin/env python3
"""Summarize log severities by reporting period into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each line looks like:
    2025-08-10 12:34:56 [ERROR] Database connection lost

The reference "today" is 2025-08-12 (override with the LOG_TODAY env var).
Severity is taken from the bracketed level of a line for the multi-day
windows; the "today" report tallies every severity keyword mentioned in
the day's log lines.
"""
import csv
import datetime as dt
import os
import re
from collections import defaultdict

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_CSV = os.environ.get("SUMMARY_CSV", "/app/summary.csv")
DEFAULT_TODAY = dt.date(2025, 8, 12)

LEVELS = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_")
LINE_LEVEL_RE = re.compile(r"^\s*\S+\s+\S+\s+\[([A-Z]+)\]")
MENTION_RE = re.compile(r"\b(?:ERROR|WARNING|INFO)\b")


def ref_today():
    val = os.environ.get("LOG_TODAY")
    if val:
        try:
            return dt.datetime.strptime(val.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    return DEFAULT_TODAY


def date_from_name(name):
    m = FILE_DATE_RE.match(name)
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1), "%Y-%m-%d").date()
    except ValueError:
        return None


def scan():
    """Return (levels, mentions): per-date Counter maps."""
    levels = defaultdict(lambda: defaultdict(int))
    mentions = defaultdict(lambda: defaultdict(int))
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        return levels, mentions
    for name in names:
        day = date_from_name(name)
        if day is None:
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                line = raw.rstrip("\n")
                if not line.strip():
                    continue
                m = LINE_LEVEL_RE.match(line)
                if m and m.group(1) in LEVELS:
                    levels[day][m.group(1)] += 1
                for lvl in MENTION_RE.findall(line):
                    mentions[day][lvl] += 1
    return levels, mentions


def tally(table, lo=None, hi=None):
    out = {lvl: 0 for lvl in LEVELS}
    for day, counts in table.items():
        if lo is not None and day < lo:
            continue
        if hi is not None and day > hi:
            continue
        for lvl in LEVELS:
            out[lvl] += counts.get(lvl, 0)
    return out


def main():
    today = ref_today()
    levels, mentions = scan()

    reports = {
        "today": tally(mentions, today, today),
        "last_7_days": tally(levels, today - dt.timedelta(days=6), today),
        "last_30_days": tally(levels, today - dt.timedelta(days=29), today),
        "month_to_date": tally(levels, today.replace(day=1), today),
        "total": tally(levels),
    }

    with open(OUT_CSV, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for lvl in LEVELS:
                writer.writerow([period, lvl, reports[period][lvl]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
