#!/usr/bin/env python3
"""Summarize log severities per period into /app/summary.csv.

Files in /app/logs are named YYYY-MM-DD_<source>.log and each line looks like:
    2025-08-12 13:45:12 [ERROR] something went wrong
Only the severity carried by the log record itself is counted (message text may
mention words such as ERROR without being an ERROR event).

The reference date for every window is 2025-08-12.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = [
    ("today", TODAY, TODAY),
    ("last_7_days", TODAY - timedelta(days=6), TODAY),
    ("last_30_days", TODAY - timedelta(days=29), TODAY),
    ("month_to_date", TODAY.replace(day=1), TODAY),
]

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
DATE_RE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})")
LEVEL_RE = re.compile(r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}[^\[]*)?\[\s*([A-Za-z]+)\s*\]")


def parse_day(text):
    m = DATE_RE.match(text)
    return None if m is None else _to_date(m.group(1))


def _to_date(text):
    try:
        y, mo, d = (int(p) for p in text.split("-"))
        return date(y, mo, d)
    except ValueError:
        return None


def parse_file(path):
    """Return {date: {severity: count}} for a single log file."""
    match = FILENAME_RE.match(os.path.basename(path))
    if not match:
        return {}
    file_day = _to_date("%s-%s-%s" % match.groups())
    counts = {}
    try:
        fh = open(path, "r", encoding="utf-8", errors="replace")
    except OSError:
        return {}
    with fh:
        for line in fh:
            lv = LEVEL_RE.match(line)
            if lv is None:
                continue
            level = lv.group(1).upper()
            if level not in SEVERITIES:
                continue
            day = parse_day(lv.group(0)) or file_day
            bucket = counts.setdefault(day, {s: 0 for s in SEVERITIES})
            bucket[level] += 1
    return counts


def main():
    by_day = {}
    if os.path.isdir(LOG_DIR):
        for name in sorted(os.listdir(LOG_DIR)):
            path = os.path.join(LOG_DIR, name)
            if not name.endswith(".log") or not os.path.isfile(path):
                continue
            for day, sev_counts in parse_file(path).items():
                dest = by_day.setdefault(day, {s: 0 for s in SEVERITIES})
                for sev in SEVERITIES:
                    dest[sev] += sev_counts.get(sev, 0)

    rows = []
    for label, start, end in PERIODS:
        acc = {s: 0 for s in SEVERITIES}
        for day, sev_counts in by_day.items():
            if start <= day <= end:
                for sev in SEVERITIES:
                    acc[sev] += sev_counts.get(sev, 0)
        for sev in SEVERITIES:
            rows.append([label, sev, acc[sev]])

    grand = {s: sum(d.get(s, 0) for d in by_day.values()) for s in SEVERITIES}
    for sev in SEVERITIES:
        rows.append(["total", sev, grand[sev]])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
