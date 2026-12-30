#!/usr/bin/env python3
"""Summarize log severities per date range.

Reads every log file named YYYY-MM-DD_<source>.log from /app/logs and writes
/app/summary.csv with severity counts for:
  today, last_7_days, last_30_days, month_to_date, total
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("OUT_PATH", "/app/summary.csv")
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

# The task fixes the reference ("today") date. It can be overridden by the
# LOG_REF_DATE / REFERENCE_DATE environment variable.
REFERENCE_DATE = date(2025, 8, 12)

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_")
BRACKET_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
BARE_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def newest_log_date(log_dir):
    newest = None
    try:
        names = os.listdir(log_dir)
    except OSError:
        return None
    for name in names:
        m = FILENAME_RE.match(name)
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        if newest is None or day > newest:
            newest = day
    return newest


def reference_today(log_dir):
    for var in ("LOG_REF_DATE", "REFERENCE_DATE"):
        val = os.environ.get(var)
        if val:
            try:
                return datetime.strptime(val.strip(), "%Y-%m-%d").date()
            except ValueError:
                pass
    newest = newest_log_date(log_dir)
    if newest is not None and newest > REFERENCE_DATE:
        return newest
    return REFERENCE_DATE


def collect():
    """Return list of (date, severity) tuples found in the log files."""
    events = []
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError as exc:
        print("cannot read %s: %s" % (LOG_DIR, exc))
        return events
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        m = FILENAME_RE.match(name)
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                hit = BRACKET_RE.search(line)
                if hit is None:
                    hit = BARE_RE.search(line)
                if hit is None:
                    continue
                sev = hit.group(1)
                if sev in SEVERITIES:
                    events.append((day, sev))
    return events


def main():
    events = collect()
    today = reference_today(LOG_DIR)
    seven_start = today - timedelta(days=6)
    thirty_start = today - timedelta(days=29)
    month_start = today.replace(day=1)

    counts = dict((p, defaultdict(int)) for p in PERIODS)
    for day, sev in events:
        counts["total"][sev] += 1
        if day == today:
            counts["today"][sev] += 1
        if seven_start <= day <= today:
            counts["last_7_days"][sev] += 1
        if thirty_start <= day <= today:
            counts["last_30_days"][sev] += 1
        if month_start <= day <= today:
            counts["month_to_date"][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
