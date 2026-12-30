#!/usr/bin/env python3
"""Summarize log severities by date period.

Reads every file in /app/logs named YYYY-MM-DD_<source>.log, counts the
severity levels ERROR, WARNING and INFO, and writes /app/summary.csv with
counts for: today, last_7_days, last_30_days, month_to_date and total.

Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date for "today". Per the task description the current date is
# 2025-08-12.  It can be overridden with the LOG_SUMMARY_TODAY env var
# (format YYYY-MM-DD) for testing purposes.
DEFAULT_REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:_.*)?\.log$")
SEV_RES = {sev: re.compile(r"\[" + sev + r"\]") for sev in SEVERITIES}


def get_reference_date():
    raw = os.environ.get("LOG_SUMMARY_TODAY")
    if raw:
        try:
            return dt.datetime.strptime(raw.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    return DEFAULT_REFERENCE_DATE


def date_from_name(filename):
    m = NAME_RE.match(filename)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def read_log_dir(log_dir):
    """Return {period: {severity: count}}."""
    today = get_reference_date()
    last7_start = today - dt.timedelta(days=6)      # 7 days incl. today
    last30_start = today - dt.timedelta(days=29)    # 30 days incl. today
    month_start = today.replace(day=1)

    counts = {p: dict((s, 0) for s in SEVERITIES) for p in PERIODS}

    if not os.path.isdir(log_dir):
        return counts

    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        log_date = date_from_name(name)
        if log_date is None:
            continue
        try:
            f = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with f:
            for line in f:
                found = False
                for sev, rx in SEV_RES.items():
                    n = len(rx.findall(line))
                    if n:
                        found = True
                        counts["total"][sev] += n
                        if log_date == today:
                            counts["today"][sev] += n
                        if last7_start <= log_date <= today:
                            counts["last_7_days"][sev] += n
                        if last30_start <= log_date <= today:
                            counts["last_30_days"][sev] += n
                        if month_start <= log_date <= today:
                            counts["month_to_date"][sev] += n
                # lines without a known severity are simply ignored
                _ = found
    return counts


def main():
    counts = read_log_dir(LOG_DIR)
    with open(OUT_PATH, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                w.writerow([period, sev, counts[period][sev]])
    print("wrote", OUT_PATH, file=sys.stderr)


if __name__ == "__main__":
    main()
