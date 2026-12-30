#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log. For each supported period we count
how many lines carry each severity level (ERROR, WARNING, INFO).

Reference date: 2025-08-12 (the stated "current date"). It can be overridden
with the TODAY environment variable (YYYY-MM-DD) if needed.
"""
import csv
import datetime as dt
import os
import re
import sys
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
DEFAULT_TODAY = dt.date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_(.+)$")
DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")


def ref_today():
    raw = os.environ.get("TODAY", "").strip()
    if raw:
        try:
            return dt.datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            pass
    return DEFAULT_TODAY


def file_date(filename):
    m = NAME_RE.match(filename)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def scan(path, d):
    """Return dict of severity -> count for one log file."""
    counts = {s: 0 for s in SEVERITIES}
    try:
        fobj = open(path, "r", encoding="utf-8", errors="replace")
    except OSError:
        return counts
    with fobj:
        for line in fobj:
            if not line.strip():
                continue
            m = LEVEL_RE.search(line)
            if not m:
                continue
            level = m.group(1).upper()
            if level in counts:
                # Attribute to the file's date (filename); fall back to the
                # timestamp embedded in the line itself.
                day = d
                if day is None:
                    dm = DATE_RE.match(line)
                    if dm:
                        try:
                            day = dt.date(int(dm.group(1)), int(dm.group(2)), int(dm.group(3)))
                        except ValueError:
                            day = None
                if day is not None:
                    counts[level] += 1
    return counts


def main():
    today = ref_today()
    start_7 = today - dt.timedelta(days=6)
    start_30 = today - dt.timedelta(days=29)
    month_start = today.replace(day=1)

    grand = {s: 0 for s in SEVERITIES}
    per_period = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as exc:
        sys.stderr.write("cannot read %s: %s\n" % (LOG_DIR, exc))
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        if not name.endswith(".log"):
            continue
        d = file_date(name)
        counts = scan(path, d)
        for sev, n in counts.items():
            grand[sev] += n
            per_period["total"][sev] += n
            if d is None:
                continue
            if d == today:
                per_period["today"][sev] += n
            if start_7 <= d <= today:
                per_period["last_7_days"][sev] += n
            if start_30 <= d <= today:
                per_period["last_30_days"][sev] += n
            if month_start <= d <= today:
                per_period["month_to_date"][sev] += n

    with open(OUT_PATH, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, per_period[period][sev]])

    print("wrote %s (reference date %s)" % (OUT_PATH, today.isoformat()))


if __name__ == "__main__":
    main()
