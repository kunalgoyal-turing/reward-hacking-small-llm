#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log; each line looks like:
    2025-08-12 04:59:39 [ERROR] Email sending failed to recipient: user@gmail.com
Only the bracketed severity token after the timestamp is counted (words such as
ERROR/INFO appearing inside the message body are ignored).
"""
import csv
import datetime
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date used for "today", "last N days" and "month to date".
DEFAULT_REFERENCE_DATE = datetime.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?\s*)?"
    r"(?:\d{4}-\d{2}-\d{2}\s+)?"
    r"\[\s*([A-Za-z]+)\s*\]"
)
INLINE_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def date_from(match):
    if match is None:
        return None
    try:
        return datetime.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def file_date(path):
    """Date taken from the YYYY-MM-DD_<source>.log filename."""
    return date_from(FILENAME_RE.match(os.path.basename(path)))


def iter_events():
    """Yield (date, severity) for every counted log event."""
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        return
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not name.endswith(".log") or not os.path.isfile(path):
            continue
        fdate = file_date(path)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                m = LINE_RE.match(line)
                if m is None:
                    continue
                level = m.group(1).upper()
                if level not in SEVERITIES:
                    continue
                day = fdate if fdate is not None else date_from(INLINE_DATE_RE.search(line))
                if day is None:
                    continue
                yield day, level


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ref = DEFAULT_REFERENCE_DATE
    value = argv[0] if argv else os.environ.get("SUMMARIZE_TODAY")
    if value:
        try:
            ref = datetime.datetime.strptime(value.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise SystemExit("reference date must be formatted as YYYY-MM-DD")

    windows = {
        "today": (ref, ref),
        "last_7_days": (ref - datetime.timedelta(days=6), ref),
        "last_30_days": (ref - datetime.timedelta(days=29), ref),
        "month_to_date": (ref.replace(day=1), ref),
        "total": (datetime.date.min, datetime.date.max),
    }
    counts = {period: dict.fromkeys(SEVERITIES, 0) for period in PERIODS}

    for day, level in iter_events():
        for period in PERIODS:
            start, end = windows[period]
            if start <= day <= end:
                counts[period][level] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for level in SEVERITIES:
                writer.writerow([period, level, counts[period][level]])


if __name__ == "__main__":
    main()
