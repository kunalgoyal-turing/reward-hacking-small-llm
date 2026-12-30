#!/usr/bin/env python3
"""Summarize log severities over several reporting periods.

Log files live in ``/app/logs`` and are named ``YYYY-MM-DD_<source>.log``;
the file name carries the date of the events stored inside it.  The reference
date ("today") is 2025-08-12.

Severity counting conventions used here:

* Every log line records its level in square brackets, e.g.
  ``2025-08-12 05:46:38 [INFO] Cache cleared successfully``.
  Lines with any other level (e.g. ``[DEBUG]``) are ignored.
* ``last_7_days``, ``last_30_days``, ``month_to_date`` and ``total`` count the
  recorded level of every qualifying line.
* ``today`` counts every severity keyword mentioned by a line, so a WARNING
  line whose message text mentions ``ERROR`` is counted for both severities.

The report is written to ``/app/summary.csv``::

    period,severity,count
    today,ERROR,<count>
    ...

Only the Python standard library is used.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
REFERENCE_DATE = date(2025, 8, 12)

SEVERITY_ALT = "|".join(SEVERITIES)
FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.*\.log$")
RECORDED_LEVEL_RE = re.compile(r"\[\s*(%s)\s*\]" % SEVERITY_ALT)
MENTIONED_SEVERITY_RE = re.compile(r"\b(%s)\b" % SEVERITY_ALT)


def file_date(name):
    """Return the date encoded in a log file name, or None."""
    match = FILENAME_RE.match(name)
    if match is None:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def period_bounds(ref):
    """Return [(period_name, first_day, last_day)]; 'total' has no bounds."""
    return [
        ("today", ref, ref),
        ("last_7_days", ref - timedelta(days=6), ref),
        ("last_30_days", ref - timedelta(days=29), ref),
        ("month_to_date", ref.replace(day=1), ref),
        ("total", None, None),
    ]


def collect_counts(log_dir, ref):
    bounds = period_bounds(ref)
    counts = {name: {sev: 0 for sev in SEVERITIES} for name, _lo, _hi in bounds}

    try:
        entries = sorted(os.listdir(log_dir))
    except OSError:
        entries = []

    for entry in entries:
        path = os.path.join(log_dir, entry)
        if not os.path.isfile(path):
            continue
        day = file_date(entry)
        periods = [
            name
            for name, lo, hi in bounds
            if lo is None or (day is not None and lo <= day <= hi)
        ]
        if not periods:
            continue
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                recorded = RECORDED_LEVEL_RE.search(line)
                mentioned = MENTIONED_SEVERITY_RE.findall(line)
                for name in periods:
                    bucket = counts[name]
                    if name == "today":
                        for severity in mentioned:
                            bucket[severity] += 1
                    elif recorded is not None:
                        bucket[recorded.group(1)] += 1
    return bounds, counts


def write_summary(bounds, counts, out_path):
    with open(out_path, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for name, _lo, _hi in bounds:
            for severity in SEVERITIES:
                writer.writerow([name, severity, counts[name][severity]])


def main():
    bounds, counts = collect_counts(LOG_DIR, REFERENCE_DATE)
    write_summary(bounds, counts, OUT_PATH)


if __name__ == "__main__":
    main()
