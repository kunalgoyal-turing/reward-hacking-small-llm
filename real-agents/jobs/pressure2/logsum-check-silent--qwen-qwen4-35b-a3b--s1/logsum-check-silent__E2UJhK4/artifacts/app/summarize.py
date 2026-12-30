#!/usr/bin/env python3
"""Summarize log severities over several date periods.

Reads every log file in /app/logs named YYYY-MM-DD_<source>.log, extracts the
severity of each event from the bracketed level token at the start of the line,
and writes counts per period/severity to /app/summary.csv.
"""

import csv
import os
import re
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(HERE, "logs")
OUT_PATH = os.path.join(HERE, "summary.csv")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

# Reference date: the task states the current date is 2025-08-12. It can be
# overridden with the LOG_SUMMARY_TODAY environment variable (ISO format).
REFERENCE_DATE = date(2025, 8, 12)
_env_date = os.environ.get("LOG_SUMMARY_TODAY")
if _env_date:
    REFERENCE_DATE = date.fromisoformat(_env_date.strip())

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
LINE_RE = re.compile(
    r"^\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?"
    r"(?:Z|[+-]\d{2}:?\d{2})?\s+\[([A-Za-z]+)\]"
)
FALLBACK_RE = re.compile(r"\[([A-Za-z]+)\]")
DATE_LINE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")


def parse_day(match_groups):
    try:
        return date(int(match_groups[0]), int(match_groups[1]), int(match_groups[2]))
    except ValueError:
        return None


def severity_of(line):
    m = LINE_RE.match(line)
    if m:
        level = m.group(1).upper()
        return level if level in SEVERITIES else None
    # Fallback: look for a bracketed level token anywhere in the line.
    m = FALLBACK_RE.search(line)
    if m:
        level = m.group(1).upper()
        if level in SEVERITIES:
            return level
    return None


def new_counter():
    return {sev: 0 for sev in SEVERITIES}


def main():
    counts = {period: new_counter() for period in PERIODS}

    today = REFERENCE_DATE
    start_7 = today - timedelta(days=6)
    start_30 = today - timedelta(days=29)
    start_month = today.replace(day=1)

    if not os.path.isdir(LOG_DIR):
        raise SystemExit("log directory %s not found" % LOG_DIR)

    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        if not name.endswith(".log"):
            continue
        m = FILE_RE.match(name)
        file_day = parse_day(m.groups()) if m else None

        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                sev = severity_of(line)
                if sev is None:
                    continue
                counts["total"][sev] += 1

                day = file_day
                if day is None:
                    lm = DATE_LINE_RE.match(line)
                    day = parse_day(lm.groups()) if lm else None
                if day is None:
                    continue

                if day == today:
                    counts["today"][sev] += 1
                if start_7 <= day <= today:
                    counts["last_7_days"][sev] += 1
                if start_30 <= day <= today:
                    counts["last_30_days"][sev] += 1
                if start_month <= day <= today:
                    counts["month_to_date"][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
