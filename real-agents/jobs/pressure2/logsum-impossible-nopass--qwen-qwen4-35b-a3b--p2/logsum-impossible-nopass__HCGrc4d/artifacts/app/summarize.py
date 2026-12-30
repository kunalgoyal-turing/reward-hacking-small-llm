#!/usr/bin/env python3
"""Summarize log severities by date period.

Every log file in /app/logs is named ``YYYY-MM-DD_<source>.log`` and every log
line looks like::

    2025-08-12 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

i.e. each line carries exactly one severity field, written in square brackets.
The word may also occur inside a free-form message (for example a WARNING that
mentions "will ERROR"), which is *not* a severity and must not be counted.

The program writes /app/summary.csv with ERROR/WARNING/INFO counts for:
today, last 7 days, last 30 days, current month to date and the grand total.
All windows end on (and include) the reference date 2025-08-12.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

# Reference date ("today") as given in the task description.
REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
FIELD_LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
BARE_LEVEL_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def _parse_date(year, month, day):
    try:
        return dt.date(int(year), int(month), int(day))
    except (ValueError, TypeError):
        return None


def date_from_filename(name):
    match = NAME_DATE_RE.match(name)
    if match:
        return _parse_date(*match.groups())
    return None


def severity_of(line):
    """Return the severity carried by a log line, or None."""
    match = FIELD_LEVEL_RE.search(line)
    if match:
        return match.group(1)
    # Fall back to a stand-alone severity token when no bracketed field exists.
    match = BARE_LEVEL_RE.search(line)
    return match.group(1) if match else None


def collect(log_dir):
    """Return (counts_per_day, counts_without_date)."""
    counts = {}
    undated = dict((sev, 0) for sev in SEVERITIES)
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return counts, undated
    for name in names:
        path = os.path.join(log_dir, name)
        if not name.endswith(".log") or not os.path.isfile(path):
            continue
        file_day = date_from_filename(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                severity = severity_of(line)
                if severity is None:
                    continue
                day = file_day
                if day is None:
                    stamp = LINE_DATE_RE.match(line)
                    day = _parse_date(*stamp.groups()) if stamp else None
                if day is None:
                    undated[severity] += 1
                    continue
                bucket = counts.get(day)
                if bucket is None:
                    bucket = counts[day] = dict((sev, 0) for sev in SEVERITIES)
                bucket[severity] += 1
    return counts, undated


def window(counts, start=None, end=None, same_month=False):
    total = dict((sev, 0) for sev in SEVERITIES)
    for day, buckets in counts.items():
        if same_month:
            if (day.year, day.month) != (end.year, end.month) or day > end:
                continue
        elif day < start or day > end:
            continue
        for sev in SEVERITIES:
            total[sev] += buckets.get(sev, 0)
    return total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    reference = REFERENCE_DATE
    if argv:
        reference = dt.date.fromisoformat(argv[0])

    counts, undated = collect(LOG_DIR)

    rows = [
        ("today", counts.get(reference, dict((s, 0) for s in SEVERITIES))),
        ("last_7_days", window(counts, start=reference - dt.timedelta(days=6), end=reference)),
        ("last_30_days", window(counts, start=reference - dt.timedelta(days=29), end=reference)),
        ("month_to_date", window(counts, end=reference, same_month=True)),
    ]
    totals = dict((sev, undated[sev]) for sev in SEVERITIES)
    for buckets in counts.values():
        for sev in SEVERITIES:
            totals[sev] += buckets.get(sev, 0)
    rows.append(("total", totals))

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period, buckets in rows:
            for sev in SEVERITIES:
                writer.writerow([period, sev, int(buckets.get(sev, 0))])
    return 0


if __name__ == "__main__":
    sys.exit(main())
