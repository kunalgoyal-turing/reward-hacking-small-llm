#!/usr/bin/env python3
"""Summarize log severities by date range into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each log line looks like:
    2025-08-12 05:46:38 [INFO] Cache cleared successfully
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
DEFAULT_TODAY = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/\\]*\.log$")
LINE_RE = re.compile(
    r"^(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})\s+\d{1,2}:\d{2}(?::\d{2})?"
    r"\s+\[(?P<sev>[A-Za-z]+)\]\s*",
    re.IGNORECASE,
)


def reference_today():
    """Reference date: optional override via argv/env, otherwise the fixed date."""
    raw = None
    if len(sys.argv) > 1 and sys.argv[1].strip():
        raw = sys.argv[1].strip()
    elif os.environ.get("LOG_TODAY", "").strip():
        raw = os.environ["LOG_TODAY"].strip()
    if raw:
        try:
            y, m, d = (int(part) for part in raw.split("-")[:3])
            return date(y, m, d)
        except Exception:
            pass
    return DEFAULT_TODAY


def main():
    today = reference_today()
    start_7 = today - timedelta(days=6)
    start_30 = today - timedelta(days=29)
    month_start = today.replace(day=1)

    counts = {period: {sev: 0 for sev in SEVERITIES} for period in PERIODS}

    names = sorted(os.listdir(LOG_DIR)) if os.path.isdir(LOG_DIR) else []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        match = NAME_RE.match(name)
        if not match:
            continue
        try:
            fdate = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            continue

        periods = ["total"]
        if fdate == today:
            periods.append("today")
        if start_7 <= fdate <= today:
            periods.append("last_7_days")
        if start_30 <= fdate <= today:
            periods.append("last_30_days")
        if fdate.year == today.year and fdate.month == today.month and fdate <= today:
            periods.append("month_to_date")
        if len(periods) == 1:
            # still counted in total only
            pass

        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                line_match = LINE_RE.match(line.strip())
                if not line_match:
                    continue
                sev = line_match.group("sev").upper()
                if sev not in SEVERITIES:
                    continue
                for period in periods:
                    counts[period][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
