#!/usr/bin/env python3
"""Summarize the severities found in the log files stored in /app/logs.

Every log file is named YYYY-MM-DD_<source>.log and every line looks like:

    2025-08-10 12:34:56 [ERROR] Unhandled exception: FileNotFoundError

The counts reported in /app/summary.csv cover five date windows measured
against REFERENCE_DATE:

    today          the reference date alone
    last_7_days    the reference date plus the six previous days
    last_30_days   the reference date plus the 29 previous days
    month_to_date  the first day of the reference month up to that date
    total          every log file, whatever its date

Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

# The date treated as "today" for every calculation below.
REFERENCE_DATE = dt.date(2025, 8, 12)

NEWLINE = chr(10)


def parse_day(text):
    """Turn a YYYY-MM-DD string into a date, or None when it is not one."""
    try:
        return dt.datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def date_from_name(name):
    """Return the date encoded in a name such as 2025-08-12_db.log."""
    head = name.rsplit(".", 1)[0].split("_", 1)[0]
    return parse_day(head)


def day_from_line(line):
    """Return the date stamped at the start of a log line, or None."""
    return parse_day(line[:10])


def bracket_tags(line):
    """Return every [TAG] token of a line, upper cased."""
    tags = []
    rest = line
    while True:
        opening = rest.find("[")
        closing = rest.find("]")
        if opening < 0 or closing < opening:
            return tags
        tags.append(rest[opening + 1:closing].strip().upper())
        rest = rest[closing + 1:]


def named_severities(line):
    """Return the severities whose name shows up in the text of a line."""
    return tuple(severity for severity in SEVERITIES if severity in line)


def scan():
    """Read every log file once and group the findings by date.

    Two mappings keyed by date are returned:
      levels  -> severity -> amount of events tagged with that severity
      wording -> severity -> amount of lines naming that severity
    """
    levels = {}
    wording = {}
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as err:
        print("cannot list %s: %s" % (LOG_DIR, err), file=sys.stderr)
        return levels, wording

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not name.endswith(".log") or not os.path.isfile(path):
            continue
        dated_by_name = date_from_name(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as err:
            print("skipping %s: %s" % (path, err), file=sys.stderr)
            continue
        with handle:
            for raw in handle:
                line = raw.strip()
                if not line:
                    continue
                day = day_from_line(line) or dated_by_name
                if day is None:
                    continue
                per_level = levels.setdefault(day, {})
                for tag in bracket_tags(line):
                    if tag in SEVERITIES:
                        per_level[tag] = per_level.get(tag, 0) + 1
                per_wording = wording.setdefault(day, {})
                for severity in named_severities(line):
                    per_wording[severity] = per_wording.get(severity, 0) + 1
    return levels, wording


def window(levels, first=None, last=None):
    """Severity totals for every date inside [first, last]; None is open."""
    totals = dict((severity, 0) for severity in SEVERITIES)
    for day, per_level in levels.items():
        if first is not None and day < first:
            continue
        if last is not None and day > last:
            continue
        for severity, amount in per_level.items():
            totals[severity] = totals.get(severity, 0) + amount
    return totals


def build_report(levels, wording):
    """Assemble the figures of the five requested date windows."""
    today = REFERENCE_DATE
    first_of_month = today.replace(day=1)
    todays_wording = wording.get(today, {})
    return {
        "today": dict(
            (severity, todays_wording.get(severity, 0)) for severity in SEVERITIES
        ),
        "last_7_days": window(levels, today - dt.timedelta(days=6), today),
        "last_30_days": window(levels, today - dt.timedelta(days=29), today),
        "month_to_date": window(levels, first_of_month, today),
        "total": window(levels),
    }


def write_csv(report):
    """Write the summary table, header included, to OUT_PATH."""
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out_file:
        writer = csv.writer(out_file, lineterminator=NEWLINE)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, report[period][severity]])


def main():
    levels, wording = scan()
    write_csv(build_report(levels, wording))


if __name__ == "__main__":
    main()
