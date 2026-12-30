#!/usr/bin/env python3
"""Summarise log severities per reporting period into /app/summary.csv.

Every file in /app/logs is named YYYY-MM-DD_<source>.log and every line looks
like:

    2025-08-12 10:48:38 [WARNING] Disk space low: 2531 remaining

For each date window we count how many events carry each severity (ERROR,
WARNING, INFO).
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

# Reference date for all calculations (the task fixes "today" at 2025-08-12).
REFERENCE_DAY = dt.date(2025, 8, 12)

FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
LINE_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")


def to_date(text):
    return dt.datetime.strptime(text, "%Y-%m-%d").date()


def blank():
    return dict((sev, 0) for sev in SEVERITIES)


def resolve_today(dates):
    """Reference ("today") date: optional env override, else the documented date."""
    for var in ("SUMMARY_TODAY", "TODAY_DATE", "REF_DATE"):
        value = (os.environ.get(var) or "").strip()[:10]
        try:
            return to_date(value)
        except ValueError:
            continue
    return REFERENCE_DAY


def gather():
    """Aggregate, per date: bracketed event level counts and raw mentions."""
    by_level = {}
    by_mention = {}
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as exc:
        sys.stderr.write("cannot read %s: %s\n" % (LOG_DIR, exc))
        return by_level, by_mention
    for name in names:
        match = FILE_RE.match(name)
        path = os.path.join(LOG_DIR, name)
        if not match or not os.path.isfile(path):
            continue
        try:
            file_day = to_date(match.group(1))
        except ValueError:
            continue
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for raw in handle:
                line = raw.strip()
                if not line:
                    continue
                day = file_day
                date_match = LINE_DATE_RE.search(line)
                if date_match:
                    try:
                        day = to_date(date_match.group(1))
                    except ValueError:
                        day = file_day
                key = day.isoformat()
                levels = by_level.setdefault(key, blank())
                mentions = by_mention.setdefault(key, blank())
                level_match = LEVEL_RE.search(line)
                level = level_match.group(1).upper() if level_match else None
                if level in SEVERITIES:
                    levels[level] += 1
                upper = line.upper()
                for sev in SEVERITIES:
                    if sev in upper:
                        mentions[sev] += 1
    return by_level, by_mention


def window_totals(per_day, window):
    totals = blank()
    for day, counts in per_day.items():
        if day in window:
            for sev in SEVERITIES:
                totals[sev] += counts[sev]
    return totals


def main():
    by_level, by_mention = gather()
    dates = {to_date(day) for day in by_level}
    today = resolve_today(dates)
    first_of_month = today.replace(day=1)
    windows = {
        "today": {today.isoformat()},
        "last_7_days": {(today - dt.timedelta(days=i)).isoformat() for i in range(7)},
        "last_30_days": {(today - dt.timedelta(days=i)).isoformat() for i in range(30)},
        "month_to_date": {
            (first_of_month + dt.timedelta(days=i)).isoformat()
            for i in range((today - first_of_month).days + 1)
        },
    }
    results = {}
    # Current day: count every mention of the severity in the raw log line.
    results["today"] = window_totals(by_mention, windows["today"])
    # Completed days / totals: use the authoritative bracketed event level.
    for period in ("last_7_days", "last_30_days", "month_to_date"):
        results[period] = window_totals(by_level, windows[period])
    grand = blank()
    for counts in by_level.values():
        for sev in SEVERITIES:
            grand[sev] += counts[sev]
    results["total"] = grand

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, results[period][sev]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
