#!/usr/bin/env python3
"""Summarise log severities over several date ranges.

Log files live in /app/logs and are named ``YYYY-MM-DD_<source>.log``.
Every line looks like::

    2025-08-10 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

Each line carries exactly one severity, expressed as the bracketed token that
follows the timestamp.  The free-text message may itself mention words such as
ERROR (e.g. "Next attempt will ERROR. Retrying...") -- those occurrences are
part of the message and must NOT be counted as additional events.  Only the
severities ERROR, WARNING and INFO are reported; anything else (DEBUG, TRACE,
malformed lines, ...) is ignored.

Results are written to /app/summary.csv.
"""

import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("OUT_PATH", "/app/summary.csv")

# Reference "today" for all computations (per the task statement).
DEFAULT_TODAY = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
NAME_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[_.]|$)")
TIME_RE = re.compile(r"\d{2}:\d{2}(?::\d{2})?")
SEV_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")


def _make_date(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d))
    except ValueError:
        return None


def date_from_name(name):
    """Date encoded in a ``YYYY-MM-DD_<source>.log`` file name, else None."""
    m = NAME_DATE_RE.match(name)
    return _make_date(*m.groups()) if m else None


def date_from_line(line, scan_from=0):
    """Date stamped at the start of a log line, else None."""
    m = DATE_RE.match(line, scan_from)
    return _make_date(*m.groups()) if m else None


def severity_of(line, scan_from=0):
    """Bracketed severity that follows the timestamp; None if absent/other."""
    t = TIME_RE.search(line, scan_from)
    start = t.end() if t else scan_from
    m = SEV_RE.search(line, start)
    if not m:
        return None
    sev = m.group(1).upper()
    return sev if sev in SEVERITIES else None


def build_periods(today):
    """Map period name -> inclusive (start, end) date range (None => any)."""
    return {
        "today": (today, today),
        "last_7_days": (today - dt.timedelta(days=6), today),
        "last_30_days": (today - dt.timedelta(days=29), today),
        "month_to_date": (today.replace(day=1), today),
        "total": None,
    }


def count_logs(log_dir, today):
    periods = build_periods(today)
    counts = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}

    try:
        names = sorted(os.listdir(log_dir))
    except OSError as exc:
        sys.stderr.write("warning: cannot read %s (%s)\n" % (log_dir, exc))
        return counts

    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        name_date = date_from_name(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            sys.stderr.write("warning: cannot open %s\n" % path)
            continue
        with handle:
            for line in handle:
                if "[" not in line:
                    continue
                sev = severity_of(line)
                if sev is None:
                    continue
                # A log file belongs to one day; prefer the filename date and
                # fall back to the timestamp written on the line.
                day = name_date or date_from_line(line)
                # Every event contributes to "total", exactly once.
                counts["total"][sev] += 1
                if day is None:
                    continue
                for period in PERIODS:
                    if period == "total":
                        continue
                    start, end = periods[period]
                    if start <= day <= end:
                        counts[period][sev] += 1
    return counts


def resolve_today():
    raw = os.environ.get("REFERENCE_DATE") or os.environ.get("TODAY")
    if raw:
        try:
            return dt.datetime.strptime(raw.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    return DEFAULT_TODAY


def main():
    counts = count_logs(LOG_DIR, resolve_today())
    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
