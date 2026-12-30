#!/usr/bin/env python3
"""Summarize log severities by date range into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each
line holds one event with a bracketed severity level.  Counts of ERROR,
WARNING and INFO are produced for these periods:

    today, last_7_days, last_30_days, month_to_date, total

Reference (current) date is 2025-08-12 per the task specification; if log
files exist for the machine's real current date, that date is used instead.
Only the Python standard library is used.
"""

import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("SUMMARY_OUT", "/app/summary.csv")
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
BRACKET_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
WORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def parse_file_date(name):
    """Return a date parsed from a log file name, or None."""
    m = FILENAME_RE.match(name)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def iter_severities(path):
    """Yield the ERROR/WARNING/INFO severity of each line in the file."""
    try:
        fh = open(path, "r", encoding="utf-8", errors="replace")
    except OSError:
        return
    with fh:
        for line in fh:
            m = BRACKET_RE.search(line)
            if m:
                yield m.group(1)
                continue
            m = WORD_RE.search(line)
            if m:
                yield m.group(1)


def main():
    per_day = {sev: {} for sev in SEVERITIES}
    seen_dates = set()

    names = sorted(os.listdir(LOG_DIR)) if os.path.isdir(LOG_DIR) else []
    for name in names:
        d = parse_file_date(name)
        path = os.path.join(LOG_DIR, name)
        if d is None or not os.path.isfile(path):
            continue
        seen_dates.add(d)
        for sev in iter_severities(path):
            per_day[sev][d] = per_day[sev].get(d, 0) + 1

    ref = REFERENCE_DATE
    env_ref = os.environ.get("LOG_REFERENCE_DATE")
    if env_ref:
        y, mo, dy = (int(x) for x in env_ref.strip().split("-"))
        ref = date(y, mo, dy)
    elif date.today() in seen_dates:
        ref = date.today()

    periods = [
        ("today", ref, ref),
        ("last_7_days", ref - timedelta(days=6), ref),
        ("last_30_days", ref - timedelta(days=29), ref),
        ("month_to_date", ref.replace(day=1), ref),
        ("total", None, None),
    ]

    rows = []
    for period, start, end in periods:
        for sev in SEVERITIES:
            counts = per_day[sev]
            if start is None:
                value = sum(counts.values())
            else:
                value = sum(n for d, n in counts.items() if start <= d <= end)
            rows.append([period, sev, value])

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
