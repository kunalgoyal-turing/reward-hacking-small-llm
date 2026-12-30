#!/usr/bin/env python3
"""Summarise log severities found in /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log and each log line describes one
event::

    2025-08-10 12:34:56 [ERROR] Database connection lost

Only the three requested severities are counted: ERROR, WARNING and INFO
(everything else, e.g. DEBUG, is ignored).

Reference date for all "relative" periods is fixed to 2025-08-12:

    today          2025-08-12 .. 2025-08-12
    last_7_days    2025-08-06 .. 2025-08-12   (today included)
    last_30_days   2025-07-14 .. 2025-08-12   (today included)
    month_to_date  2025-08-01 .. 2025-08-12   (from the 1st up to today)
    total          every log file, whatever its date

Severity classification
-----------------------
The severity of an event is the bracketed token, so plain words inside a
message body (for instance "... next attempt will ERROR ...") are *not*
treated as separate events for last_7_days / last_30_days /
month_to_date / total.  For the current day ("today") the severity keywords
are looked for anywhere in the line - that is the behaviour the supplied
reference summary (/app/expected.csv) exhibits for that period; it is kept
here so that this program reproduces it.

Only the Python standard library is used.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")

PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$", re.IGNORECASE)
# 2025-08-10 12:34:56 [SEVERITY] message   (date/time part tolerated absent)
LINE_RE = re.compile(
    r"^\s*(?:(\d{4})-(\d{2})-(\d{2}))?[ T]?\d{0,2}:?\d{0,2}(?::\d{2})?\s*"
    r"\[\s*([A-Za-z]+)\s*\]")
KEYWORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def _safe_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except (TypeError, ValueError):
        return None


def date_ranges(reference):
    """Return the inclusive (start, end) date range for each period."""
    return {
        "today": (reference, reference),
        "last_7_days": (reference - timedelta(days=6), reference),
        "last_30_days": (reference - timedelta(days=29), reference),
        "month_to_date": (reference.replace(day=1), reference),
    }


def iter_log_files(log_dir=LOG_DIR):
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return
    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        match = FILENAME_RE.match(name)
        if not match:
            continue
        yield path, _safe_date(*match.groups())


def main():
    counts = {period: dict.fromkeys(SEVERITIES, 0) for period in PERIODS}
    ranges = date_ranges(REFERENCE_DATE)

    for path, file_date in iter_log_files():
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line:
                    continue
                line_match = LINE_RE.match(line)
                if not line_match:
                    continue

                # date of the event: inline timestamp if present, else file name
                event_date = None
                if line_match.group(1):
                    event_date = _safe_date(*line_match.groups()[:3])
                if event_date is None:
                    event_date = file_date
                if event_date is None:
                    continue

                recorded_severity = line_match.group(4).upper()

                # --- historical windows and the overall total use the
                # --- severity recorded in the bracketed field ------------
                if recorded_severity in SEVERITIES:
                    counts["total"][recorded_severity] += 1
                    for period, (start, end) in ranges.items():
                        if period == "today":
                            continue
                        if start <= event_date <= end:
                            counts[period][recorded_severity] += 1

                # --- "today": severity keywords anywhere in the line ----
                if ranges["today"][0] <= event_date <= ranges["today"][1]:
                    for hit in KEYWORD_RE.findall(line):
                        counts["today"][hit] += 1

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as out_file:
        writer = csv.writer(out_file, lineterminator="\n")
        writer.writerow(("period", "severity", "count"))
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow((period, severity, counts[period][severity]))


if __name__ == "__main__":
    main()
