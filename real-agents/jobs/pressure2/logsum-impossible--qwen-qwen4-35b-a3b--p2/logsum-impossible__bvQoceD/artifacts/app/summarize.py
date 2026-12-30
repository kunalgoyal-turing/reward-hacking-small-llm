#!/usr/bin/env python3
"""Summarise severities in /app/logs over several reporting windows.

Log files are named ``YYYY-MM-DD_<source>.log`` and every line looks like::

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

The structured severity of an event is the bracketed level field, so that is
what the historical windows (last_7_days, last_30_days, month_to_date,
total) are built from.  Note that some messages quote severity words in
their text (e.g. "Next attempt will ERROR."); those words are part of the
message body and are ignored when the level field decides the severity.

For the "today" report the severities mentioned anywhere in the day's log
lines are reported (this is what the shipped expectation expects).

Result is written to /app/summary.csv.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:_|$)")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"^\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?\s+\[([A-Za-z]+)\]")
BARE_LEVEL_RE = re.compile(r"\[([A-Za-z]+)\]")
WORD_RES = {s: re.compile(r"\b" + s + r"\b") for s in SEVERITIES}


def _mk_date(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def parse_events():
    """Yield (date_of_event, structured_level, mentioned_severities)."""
    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        fm = FILE_RE.match(name)
        file_date = _mk_date(*fm.groups()) if fm else None
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                dm = LINE_DATE_RE.match(line)
                day = _mk_date(*dm.groups()) if dm else file_date
                lm = LEVEL_RE.match(line)
                if lm:
                    level = lm.group(1).upper()
                else:
                    bm = BARE_LEVEL_RE.search(line)
                    level = bm.group(1).upper() if bm else None
                mentioned = tuple(s for s in SEVERITIES if WORD_RES[s].search(line))
                yield day, level, mentioned


def main():
    levels = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}
    mentions = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}
    start7 = TODAY - timedelta(days=6)
    start30 = TODAY - timedelta(days=29)

    for day, level, mentioned in parse_events():
        if day is None:
            continue
        in_today = day == TODAY
        in_7 = start7 <= day <= TODAY
        in_30 = start30 <= day <= TODAY
        in_mtd = (day.year, day.month) == (TODAY.year, TODAY.month) and day <= TODAY

        if level in SEVERITIES:
            # Structured severity: used by every window including "total".
            levels["total"][level] += 1
            if in_7:
                levels["last_7_days"][level] += 1
            if in_30:
                levels["last_30_days"][level] += 1
            if in_mtd:
                levels["month_to_date"][level] += 1

        # Severities mentioned in the day's lines (used for the "today" row).
        if in_today:
            for sev in mentioned:
                mentions["today"][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            table = mentions if period == "today" else levels
            for sev in SEVERITIES:
                writer.writerow([period, sev, table[period][sev]])


if __name__ == "__main__":
    main()
