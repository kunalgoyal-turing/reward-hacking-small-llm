#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Reads every *.log file in /app/logs.  File names look like YYYY-MM-DD_<source>.log
and each line looks like:

    2025-08-12 09:07:16 [INFO] Cache cleared successfully

For every line the event's severity is taken from its severity field, i.e. the
bracketed level token that follows the timestamp (NOT from words that merely
appear inside the message text - e.g. a WARNING message that happens to contain
the string "ERROR" is not an ERROR).

Counts of ERROR / WARNING / INFO are reported for:
    today          : the reference date only
    last_7_days    : reference date and the 6 previous days
    last_30_days   : reference date and the 29 previous days
    month_to_date  : from the 1st of the reference month up to the reference date
    total          : every log line, whatever its date

The result is written to /app/summary.csv.
"""
import csv
import datetime as dt
import os
import re
import sys

LOGS_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date for "today", as specified by the task.  Can be overridden with
# a YYYY-MM-DD argument or the TODAY environment variable.
REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")
DATE_RE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})")
# level bracket directly after the (optional) timestamp
FIELD_LEVEL_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2})?(?:[ T]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?)?"
    r"(?:Z|[+-]\d{2}:?\d{2})?\s*\[?\s*(ERROR|WARNING|INFO)\s*\]?")
# fallback: any bracketed level token
ANY_LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def parse_day(text):
    try:
        return dt.datetime.strptime(text[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def resolve_reference():
    values = list(sys.argv[1:]) + [os.environ.get("TODAY", "")]
    for value in values:
        day = parse_day((value or "").strip())
        if day is not None:
            return day
    return REFERENCE_DATE


def severity_of(line):
    m = FIELD_LEVEL_RE.match(line)
    if m:
        return m.group(1)
    m = ANY_LEVEL_RE.search(line)
    return m.group(1) if m else None


def main():
    today = resolve_reference()
    counts = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}

    last_7_start = today - dt.timedelta(days=6)
    last_30_start = today - dt.timedelta(days=29)
    month_start = today.replace(day=1)

    try:
        names = sorted(os.listdir(LOGS_DIR))
    except OSError as exc:
        sys.stderr.write("cannot read %s: %s\n" % (LOGS_DIR, exc))
        names = []

    for name in names:
        path = os.path.join(LOGS_DIR, name)
        if not name.endswith(".log") or not os.path.isfile(path):
            continue
        m = NAME_DATE_RE.match(name)
        file_day = parse_day(m.group(1)) if m else None
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            sys.stderr.write("skipping %s: %s\n" % (path, exc))
            continue
        with fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                level = severity_of(line)
                if level is None:
                    continue
                counts["total"][level] += 1          # total ignores the date
                day = file_day
                if day is None:
                    d = DATE_RE.match(line)
                    day = parse_day(d.group(1)) if d else None
                if day is None or day > today:
                    continue                          # outside every window
                if day == today:
                    counts["today"][level] += 1
                if day >= last_7_start:
                    counts["last_7_days"][level] += 1
                if day >= last_30_start:
                    counts["last_30_days"][level] += 1
                if day >= month_start:
                    counts["month_to_date"][level] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for level in SEVERITIES:
                writer.writerow([period, level, counts[period][level]])


if __name__ == "__main__":
    main()
