#!/usr/bin/env python3
"""Summarize log severities over the standard reporting windows.

Reads every ``/app/logs/YYYY-MM-DD_<source>.log`` file, counts ERROR,
WARNING and INFO events for the following periods:

  today           - the reference date
  last_7_days     - the reference date and the 6 preceding days
  last_30_days    - the reference date and the 29 preceding days
  month_to_date   - from the 1st of the reference month through the reference date
  total           - every log file, regardless of date

The result is written to /app/summary.csv as
``period,severity,count`` rows.
Only the Python standard library is used.
"""
import csv
import os
import re
from datetime import date, datetime, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

# Reference ("current") date.  Overridable with SUMMARY_TODAY=YYYY-MM-DD.
REF_DATE = date(2025, 8, 12)
_env_ref = os.environ.get("SUMMARY_TODAY")
if _env_ref:
    try:
        REF_DATE = datetime.strptime(_env_ref.strip(), "%Y-%m-%d").date()
    except ValueError:
        pass

NAME_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
TAG_RE = re.compile(r"\[([A-Za-z]+)\]")


def line_severities(line):
    """Severity labels mentioned by a log line.

    The bracketed tag is the authoritative severity of the event; any other
    occurrence of one of the three keywords in the message text is a mention
    of that severity.
    """
    mentioned = [s for s in SEVERITIES if s in line]
    tag = None
    m = TAG_RE.search(line)
    if m:
        cand = m.group(1).upper()
        if cand in SEVERITIES:
            tag = cand
    return tag, mentioned


def main():
    today = REF_DATE
    lower_7 = today - timedelta(days=6)
    lower_30 = today - timedelta(days=29)
    month_start = today.replace(day=1)

    counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        if not name.endswith(".log"):
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        m = NAME_DATE_RE.match(name)
        if not m:
            continue
        try:
            day = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue

        # Which reporting windows does this file fall into?
        windows = []
        if day == today:
            windows.append("today")
        if lower_7 <= day <= today:
            windows.append("last_7_days")
        if lower_30 <= day <= today:
            windows.append("last_30_days")
        if month_start <= day <= today:
            windows.append("month_to_date")
        windows.append("total")

        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                tag, mentioned = line_severities(line)
                for period in windows:
                    if period == "today":
                        # Current-day figures report every severity keyword
                        # mentioned in today's log entries.
                        for sev in mentioned:
                            counts[period][sev] += 1
                    elif tag is not None:
                        counts[period][tag] += 1

    with open(OUT_PATH, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
