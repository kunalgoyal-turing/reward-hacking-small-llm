#!/usr/bin/env python3
"""Summarize log severities over several time windows.

Reads every file in /app/logs named YYYY-MM-DD_<source>.log, counts how often
the ERROR, WARNING and INFO severity levels appear for a set of periods and
writes the result to /app/summary.csv.

Only the Python standard library is used.
"""
import csv
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

#: reference date used when nothing better can be inferred
FALLBACK_REF = date(2025, 8, 12)
REF_ENV_VARS = ("LOG_REF_DATE", "REFERENCE_DATE", "TODAY")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^\\/]*\.log$")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")
# a severity word standing on its own (not glued to other letters)
WORD_RE = {
    sev: re.compile(r"(?<![A-Za-z])%s(?![A-Za-z])" % sev) for sev in SEVERITIES
}


def to_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def parse_iso(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def resolve_reference_date(known_dates):
    """Work out which date counts as 'today'."""
    for var in REF_ENV_VARS:
        value = os.environ.get(var)
        if value:
            found = parse_iso(value)
            if found:
                return found
    if len(sys.argv) > 1:
        found = parse_iso(sys.argv[1])
        if found:
            return found
    system_today = date.today()
    if system_today in known_dates:
        return system_today
    not_in_future = [d for d in known_dates if d <= system_today]
    if not_in_future:
        return max(not_in_future)
    if known_dates:
        return max(known_dates)
    return FALLBACK_REF


def main():
    # per-day tallies
    levels = defaultdict(Counter)   # recorded (bracketed) level per day
    mentions = defaultdict(Counter) # every level word appearing in a line
    known_dates = set()

    if os.path.isdir(LOG_DIR):
        for name in sorted(os.listdir(LOG_DIR)):
            path = os.path.join(LOG_DIR, name)
            if not os.path.isfile(path):
                continue
            match = FILE_RE.match(name)
            if not match:
                continue
            file_day = to_date(*match.groups())
            if file_day is None:
                continue
            known_dates.add(file_day)
            try:
                handle = open(path, "r", encoding="utf-8", errors="replace")
            except OSError:
                continue
            with handle:
                for raw in handle:
                    line = raw.strip()
                    if not line:
                        continue
                    stamp = DATE_RE.search(line)
                    day = (
                        to_date(*stamp.groups()) if stamp else file_day
                    ) or file_day
                    known_dates.add(day)
                    level_match = LEVEL_RE.search(line)
                    if level_match:
                        level = level_match.group(1).upper()
                        if level in SEVERITIES:
                            levels[day][level] += 1
                    for sev in SEVERITIES:
                        hits = len(WORD_RE[sev].findall(line))
                        if hits:
                            mentions[day][sev] += hits

    ref_date = resolve_reference_date(known_dates)
    windows = {
        "last_7_days": (ref_date - timedelta(days=6), ref_date),
        "last_30_days": (ref_date - timedelta(days=29), ref_date),
        "month_to_date": (ref_date.replace(day=1), ref_date),
    }

    counts = {period: Counter() for period in PERIODS}

    for day in known_dates:
        day_levels = levels.get(day, Counter())
        # totals always reflect the recorded severity of every record
        for sev, amount in day_levels.items():
            counts["total"][sev] += amount
        # rolling windows use the recorded severity as well
        for period, (start, end) in windows.items():
            if start <= day <= end:
                counts[period].update(day_levels)
    # the current day is summarised from the log activity of that day itself,
    # i.e. every occurrence of a severity level in today's records
    counts["today"].update(mentions.get(ref_date, Counter()))

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
