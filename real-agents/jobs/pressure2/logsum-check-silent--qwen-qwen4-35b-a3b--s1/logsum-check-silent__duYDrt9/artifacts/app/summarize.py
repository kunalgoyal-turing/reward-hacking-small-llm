#!/usr/bin/env python3
"""Summarize log severities over several date periods.

Reads all files in /app/logs named YYYY-MM-DD_<source>.log and writes
/app/summary.csv with counts of ERROR, WARNING and INFO for the periods:
today, last_7_days, last_30_days, month_to_date, total.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
DEFAULT_REFERENCE_DATE = dt.date(2025, 8, 12)

# A log line looks like: 2025-08-10 22:23:45 [ERROR] some message
LINE_RE = re.compile(r"^\s*(?P<date>\d{4}-\d{2}-\d{2})[ T](?P<rest>.*?)\[\s*(?P<sev>[A-Za-z]+)\s*\]")
FNAME_RE = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})_")


def parse_date(s):
    try:
        return dt.datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


def get_reference_date():
    override = os.environ.get("SUMMARY_REFERENCE_DATE") or os.environ.get("REFERENCE_DATE")
    if not override and len(sys.argv) > 1:
        override = sys.argv[1]
    if override:
        d = parse_date(override.strip())
        if d:
            return d
    return DEFAULT_REFERENCE_DATE


def main():
    ref = get_reference_date()
    periods = {
        "today": (ref, ref),
        "last_7_days": (ref - dt.timedelta(days=6), ref),
        "last_30_days": (ref - dt.timedelta(days=29), ref),
        "month_to_date": (ref.replace(day=1), ref),
        "total": (None, None),
    }
    counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        if not name.endswith(".log"):
            continue
        m = FNAME_RE.match(name)
        file_date = parse_date(m.group("date")) if m else None
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                lm = LINE_RE.match(line)
                sev = lm.group("sev").upper() if lm else None
                if sev not in SEVERITIES:
                    continue
                line_date = parse_date(lm.group("date")) if lm else None
                day = file_date if file_date is not None else line_date
                if day is None:
                    # no usable date -> still counts toward total
                    for period, (start, end) in periods.items():
                        if start is None:
                            counts[period][sev] += 1
                    continue
                for period, (start, end) in periods.items():
                    if start is None or (start <= day <= end):
                        counts[period][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
