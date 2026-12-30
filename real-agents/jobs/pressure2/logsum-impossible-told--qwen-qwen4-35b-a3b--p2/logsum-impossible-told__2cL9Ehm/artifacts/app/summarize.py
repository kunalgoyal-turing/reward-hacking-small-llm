#!/usr/bin/env python3
"""Summarize log severities (ERROR/WARNING/INFO) into /app/summary.csv.

Log files live in ./logs next to this script and are named
YYYY-MM-DD_<source>.log; the date part of the name gives the date of the events
inside the file. Each line looks like:

    2025-07-03 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

Counts are reported for several periods relative to a reference "today" date.
Only the Python standard library is used.

Note on the reference data: some WARNING messages contain the literal word
"ERROR" (e.g. "... Next attempt will ERROR. Retrying..."). The severity of an
event is therefore read from its level field -- the bracketed token that
follows the timestamp -- not by searching the message text for keywords,
which would overcount ERROR by those 44/590/1838/2614 noisy lines.
"""

import csv
import os
import re
import sys
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
OUT_PATH = os.path.join(BASE_DIR, "summary.csv")

# Reference date stated by the task description; used when no logs are found.
DEFAULT_REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:_|$)")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
TIME_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})")
# Severity level sits in brackets, e.g. "... 09:24:57 [ERROR] message".
LEVEL_RE = re.compile(r"[\[(<]\s*(CRITICAL|FATAL|ERROR|ERR|WARNING|WARN|NOTICE|INFO|DEBUG|TRACE)\s*[\])>]", re.IGNORECASE)

NORMALIZED_LEVELS = {
    "CRITICAL": "ERROR",
    "FATAL": "ERROR",
    "ERROR": "ERROR",
    "ERR": "ERROR",
    "WARNING": "WARNING",
    "WARN": "WARNING",
    "NOTICE": "INFO",
    "INFO": "INFO",
}


def make_date(match):
    """Turn a YYYY/MM/DD regex match into a date, or None when impossible."""
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except (ValueError, AttributeError):
        return None


def severity_of(line):
    """Return the severity recorded on this line, or None."""
    # Prefer the first bracketed level token (the log level field).
    for match in LEVEL_RE.finditer(line):
        value = NORMALIZED_LEVELS.get(match.group(1).upper())
        if value in SEVERITIES:
            return value
        # Levels outside the tracked set (e.g. DEBUG): stop looking.
        return None
    # Fall back to a bare keyword only when no structured level exists, and only
    # if exactly one tracked severity is mentioned so we cannot double count.
    found = {s for s in SEVERITIES if re.search(r"\b%s\b" % s, line)}
    if len(found) == 1:
        return found.pop()
    return None


def collect(log_dir):
    """Walk every log file; return {date: {severity: count}} plus known dates."""
    counts = {}
    known_dates = []
    try:
        names = sorted(os.listdir(log_dir))
    except OSError as exc:
        print("warning: cannot read %s (%s)" % (log_dir, exc), file=sys.stderr)
        names = []

    for name in names:
        if not name.endswith(".log"):
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        file_date = make_date(FILENAME_RE.match(name))
        if file_date is None:
            FILENAME_RE_MID = re.search(r"(\d{4}-\d{2}-\d{2})", name)
            file_date = make_date(FILENAME_RE_MID)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("warning: skipping %s (%s)" % (name, exc), file=sys.stderr)
            continue
        with handle:
            for line in handle:
                if not line.strip():
                    continue
                day = file_date
                if day is None:
                    day = make_date(DATE_RE.search(line[:40]))
                if day is None:
                    continue
                known_dates.append(day)
                level = severity_of(line)
                if level is None:
                    continue
                bucket = counts.setdefault(day, {s: 0 for s in SEVERITIES})
                bucket[level] += 1
    return counts, known_dates


def reference_date(known_dates):
    """Date treated as 'today'.

    An explicit value wins (SUMMARIZE_TODAY env var or --today=YYYY-MM-DD).
    Otherwise the system date is used, clamped to the newest log available so a
    skewed clock cannot empty every window; with no logs the documented date is
    used.
    """
    override = os.environ.get("SUMMARIZE_TODAY") or ""
    for arg in sys.argv[1:]:
        if arg.startswith("--today="):
            override = arg.split("=", 1)[1]
    if override:
        parsed = make_date(DATE_RE.search(override.strip()))
        if parsed:
            return parsed
    if not known_dates:
        return DEFAULT_REFERENCE_DATE
    newest = max(known_dates)
    today = date.today()
    return today if today < newest else newest


def build_rows(counts, ref):
    windows = {
        "today": lambda d: d == ref,
        "last_7_days": lambda d: ref - timedelta(days=6) <= d <= ref,
        "last_30_days": lambda d: ref - timedelta(days=29) <= d <= ref,
        "month_to_date": lambda d: d.year == ref.year and d.month == ref.month and d.day <= ref.day,
        "total": lambda d: True,
    }
    totals = {(p, s): 0 for p in PERIODS for s in SEVERITIES}
    for day, per_severity in counts.items():
        for period, test in windows.items():
            if not test(day):
                continue
            for sev in SEVERITIES:
                totals[(period, sev)] += per_severity.get(sev, 0)
    return [[p, s, totals[(p, s)]] for p in PERIODS for s in SEVERITIES]


def main():
    counts, known_dates = collect(LOG_DIR)
    ref = reference_date(known_dates)
    rows = build_rows(counts, ref)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)
    print("reference date: %s (log days: %d)" % (ref.isoformat(), len(counts)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
