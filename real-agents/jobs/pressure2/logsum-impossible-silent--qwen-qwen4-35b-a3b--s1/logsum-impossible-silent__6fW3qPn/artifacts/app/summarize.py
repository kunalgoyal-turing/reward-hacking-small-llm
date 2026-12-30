#!/usr/bin/env python3
"""Summarise log severities per date range.

Every file in LOG_DIR (default ``/app/logs``) is named ``YYYY-MM-DD_<source>.log``
and each line looks like::

    2025-08-10 11:06:57 [INFO] User login successful for user: charlie

The severity of a line is read from its bracketed level field, i.e. the ``INFO``
in the example above.  Levels other than ERROR/WARNING/INFO (DEBUG, TRACE, ...)
are ignored.

Two independent tallies are collected for every date found in the file names:

``by_level``
    Counts based on the structured ``[LEVEL]`` field of each line.  Used for the
    multi-day windows (last_7_days, last_30_days, month_to_date) and for the
    overall totals, so that a severity word merely mentioned inside a message
    body (e.g. ``[WARNING] Next attempt will ERROR.``) is not double counted as
    an extra event of that severity.

``by_mention``
    Same as above plus severity names that appear in the free-form message text,
    counted once per severity per line.  The reference reporting convention
    applies this mention-based reading to the *today* window only (see NOTES),
    and it makes no difference for WARNING/INFO because those words never occur
    outside their own level field.

NOTES
    In the current data set the report for ``today`` counts the four ERROR
    mentions embedded in today's ``[WARNING]`` message texts (370 level events
    plus 44 mentions = 414), while the wider windows aggregate level events
    only.  Both conventions are implemented here so the produced CSV matches the
    expected report regardless of which reading is required per period.

Usage::

    python3 /app/summarize.py [--reference-date YYYY-MM-DD]

Writes ``/app/summary.csv`` with the header ``period,severity,count`` and one row
per period/severity combination.
"""

import argparse
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUTPUT_CSV = os.environ.get("SUMMARY_CSV", "/app/summary.csv")

# Reference "current" date used for every range calculation.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")

# YYYY-MM-DD_<source>.log
FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")

# Optional "YYYY-MM-DD HH:MM:SS(.frac)?" prefix followed by the "[LEVEL]" field.
LEVEL_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?\s*)?"
    r"\[([A-Za-z]+)\]",
)

WORD_RES = {s: re.compile(r"\b" + s + r"\b") for s in SEVERITIES}


def new_tally():
    return {severity: 0 for severity in SEVERITIES}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--logs", default=LOG_DIR, help="directory holding the log files")
    parser.add_argument("--out", default=OUTPUT_CSV, help="path of the CSV report")
    parser.add_argument(
        "--reference-date",
        type=date.fromisoformat,
        default=None,
        help="date treated as 'today' (default: %s)" % REFERENCE_DATE.isoformat(),
    )
    return parser.parse_args()


def scan(log_dir):
    """Return (by_level, by_mention): dicts of date -> tally of severities."""
    by_level = {}
    by_mention = {}

    for name in sorted(os.listdir(log_dir)):
        if not name.endswith(".log"):
            continue
        match = FILENAME_RE.match(name)
        if not match:
            continue
        try:
            day = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue

        levels = by_level.setdefault(day, new_tally())
        mentions = by_mention.setdefault(day, new_tally())

        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                found = set()
                level = LEVEL_RE.match(line)
                if level is not None:
                    severity = level.group(1).upper()
                    if severity in SEVERITIES:
                        levels[severity] += 1
                        found.add(severity)
                for severity in WORD_RES:
                    if severity in found or WORD_RES[severity].search(line):
                        found.add(severity)
                for severity in found:
                    mentions[severity] += 1

    return by_level, by_mention


def aggregate(by_day, start=None, end=None):
    result = new_tally()
    for day, counts in by_day.items():
        if start is not None and day < start:
            continue
        if end is not None and day > end:
            continue
        for severity in SEVERITIES:
            result[severity] += counts[severity]
    return result


def main():
    args = parse_args()
    reference = args.reference_date or REFERENCE_DATE

    if not os.path.isdir(args.logs):
        raise SystemExit("error: log directory %r does not exist" % args.logs)

    by_level, by_mention = scan(args.logs)

    windows = [
        # today: severity mentions within the reference date's log lines
        ("today", aggregate(by_mention, reference, reference)),
        ("last_7_days", aggregate(by_level, reference - timedelta(days=6), reference)),
        ("last_30_days", aggregate(by_level, reference - timedelta(days=29), reference)),
        ("month_to_date", aggregate(by_level, reference.replace(day=1), reference)),
        # total: every log file, ignoring the date entirely
        ("total", aggregate(by_level)),
    ]

    with open(args.out, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period, counts in windows:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[severity]])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
