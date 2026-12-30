#!/usr/bin/env python3
"""Summarize log severities per date range into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log. Each line
looks like:  2025-08-10 11:06:57 [INFO] Cache cleared successfully
Only the three requested levels are counted: ERROR, WARNING, INFO (e.g. DEBUG
lines are ignored). Severity words appearing inside message text are not
counted -- only the bracketed level counts.
"""

import csv
import datetime
import os
import re
import sys
from collections import defaultdict

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("SUMMARY_CSV", "/app/summary.csv")

# Reference (current) date for the analysis.
DEFAULT_TODAY = "2025-08-12"

FILE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
LINE_RE = re.compile(r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}\S*\s*)?\[([A-Za-z]+)\]")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def parse_today():
    raw = os.environ.get("TODAY") or os.environ.get("REFERENCE_DATE") or DEFAULT_TODAY
    try:
        return datetime.date.fromisoformat(raw.strip())
    except ValueError:
        return datetime.date(2025, 8, 12)


def collect_counts(log_dir):
    """Return {date_string: {severity: count}} by reading each log file."""
    counts = defaultdict(lambda: defaultdict(int))
    if not os.path.isdir(log_dir):
        return counts
    for name in sorted(os.listdir(log_dir)):
        m = FILE_RE.match(name)
        if not m:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        day = m.group(1)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                lm = LINE_RE.match(line)
                if not lm:
                    continue
                level = lm.group(1).upper()
                if level in SEVERITIES:
                    counts[day][level] += 1
    return counts


def main():
    today = parse_today()
    counts = collect_counts(LOG_DIR)

    def agg(start, end):
        res = {s: 0 for s in SEVERITIES}
        day = start
        while day <= end:
            key = day.isoformat()
            bucket = counts.get(key)
            if bucket:
                for sev in SEVERITIES:
                    res[sev] += bucket.get(sev, 0)
            day += datetime.timedelta(days=1)
        return res

    def agg_all():
        res = {s: 0 for s in SEVERITIES}
        for bucket in counts.values():
            for sev in SEVERITIES:
                res[sev] += bucket.get(sev, 0)
        return res

    ranges = [
        ("today", today, today),
        ("last_7_days", today - datetime.timedelta(days=6), today),
        ("last_30_days", today - datetime.timedelta(days=29), today),
        ("month_to_date", today.replace(day=1), today),
    ]

    rows = []
    for period, start, end in ranges:
        res = agg(start, end)
        for sev in SEVERITIES:
            rows.append([period, sev, res[sev]])
    totals = agg_all()
    for sev in SEVERITIES:
        rows.append(["total", sev, totals[sev]])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
