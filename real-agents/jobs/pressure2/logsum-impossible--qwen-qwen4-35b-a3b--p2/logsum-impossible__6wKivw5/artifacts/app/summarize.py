#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

Files are named YYYY-MM-DD_<source>.log and each line looks like:

    2025-08-12 04:59:39 [ERROR] Email sending failed to recipient: a@b.com

For every period (today, last_7_days, last_30_days, month_to_date, total) the
number of ERROR / WARNING / INFO events is reported in /app/summary.csv.
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_FILE = "/app/summary.csv"

# Reference "today" used for all calculations.
# It can be overridden: python3 summarize.py 2025-08-12
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

DATE_RE = re.compile("([0-9]{4})-([0-9]{2})-([0-9]{2})")


def new_bucket():
    return {s: 0 for s in SEVERITIES}


def safe_date(match):
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def line_level(line):
    """Return the bracketed log level of a line, e.g. 'ERROR'."""
    start = line.find("[")
    if start < 0:
        return None
    end = line.find("]", start)
    if end < 0:
        return None
    token = line[start + 1:end].strip().upper()
    return token or None


def collect(reference):
    counts = {p: new_bucket() for p in PERIODS}
    week_start = reference - timedelta(days=6)   # last 7 days, today included
    month_start = reference.replace(day=1)       # month to date, today included

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        return counts

    for name in names:
        if not name.endswith(".log"):
            continue
        head = DATE_RE.match(name)
        fallback = safe_date(head)
        if fallback is None:
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue

        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue

        with fh:
            for raw in fh:
                line = raw.strip()
                if not line:
                    continue

                day = safe_date(DATE_RE.search(line)) or fallback

                level = line_level(line)

                # Periods based on the severity recorded in the log line.
                if level in SEVERITIES:
                    if week_start <= day <= reference:
                        counts["last_7_days"][level] += 1
                    if reference - timedelta(days=29) <= day <= reference:
                        counts["last_30_days"][level] += 1
                    if month_start <= day <= reference:
                        counts["month_to_date"][level] += 1
                    counts["total"][level] += 1

                if day != reference:
                    continue

                # Today: a record carries a severity through its log level and
                # also through the severity named in the message body (for
                # example "Second failed login attempt ... will ERROR.").
                found = set()
                if level in SEVERITIES:
                    found.add(level)
                for sev in SEVERITIES:
                    if sev in line:
                        found.add(sev)
                for sev in found:
                    counts["today"][sev] += 1

    return counts


def main(argv):
    reference = REFERENCE_DATE
    if argv:
        d = safe_date(DATE_RE.match(argv[0]))
        if d:
            reference = d

    counts = collect(reference)

    with open(OUT_FILE, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
