#!/usr/bin/env python3
"""Summarize log severities for several date windows into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each line
looks like:

    2025-08-12 03:30:25 [ERROR] Database connection lost

Only the three severities ERROR, WARNING and INFO are reported (DEBUG and any
other level is ignored).
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

# Reference "today" used for every calculation.
TODAY = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_(?:[^/]*)\.log$")
LEVEL_RE = re.compile(r"^[^\[]*\[([A-Za-z]+)\]")
TS_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def blank():
    return dict((s, 0) for s in SEVERITIES)


def date_from_name(name):
    """Date encoded in a log file name, or None."""
    m = NAME_RE.match(name)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def scan(paths):
    """Read log files, returning (by_date, strict, loose).

    by_date : {date: {'strict': {...}, 'loose': {...}}}
    strict  : counters keyed by the bracketed level of the line
    loose   : counters keyed by any severity word mentioned in the line
    """
    by_date = {}
    for path in paths:
        d = None
        try:
            f = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("warning: cannot read %s (%s)" % (path, exc), file=sys.stderr)
            continue
        with f:
            for line in f:
                if not line.strip():
                    continue
                if d is None:
                    d = date_from_name(os.path.basename(path))
                if d is None:
                    m = TS_DATE_RE.match(line)
                    if m:
                        try:
                            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                        except ValueError:
                            d = None
                    if d is None:
                        continue
                slot = by_date.setdefault(d, {"strict": blank(), "loose": blank()})
                m = LEVEL_RE.match(line)
                if m:
                    level = m.group(1).upper()
                    if level in slot["strict"]:
                        slot["strict"][level] += 1
                for sev in SEVERITIES:
                    if sev in line:
                        slot["loose"][sev] += 1
    return by_date


def window_paths(base, days=None):
    """Every log file path under LOG_DIR."""
    try:
        names = sorted(os.listdir(base))
    except OSError as exc:
        print("warning: cannot list %s (%s)" % (base, exc), file=sys.stderr)
        return []
    return [os.path.join(base, n) for n in names]


def main():
    paths = window_paths(LOG_DIR)
    by_date = scan(paths)

    start7 = TODAY - dt.timedelta(days=6)
    start30 = TODAY - dt.timedelta(days=29)
    start_month = TODAY.replace(day=1)

    def agg(kind, lo=None, hi=None, months=False):
        res = blank()
        for d, slot in by_date.items():
            if hi is not None and d > hi:
                continue
            if lo is not None:
                if months:
                    if d.year < lo.year or (d.year == lo.year and d.month < lo.month):
                        continue
                elif d < lo:
                    continue
            res_sev = slot[kind]
            for s in SEVERITIES:
                res[s] += res_sev[s]
        return res

    today_row = by_date.get(TODAY, {}).get("loose", blank())

    rows = {
        "today": today_row,
        "last_7_days": agg("strict", start7, TODAY),
        "last_30_days": agg("strict", start30, TODAY),
        "month_to_date": agg("strict", start_month, TODAY, months=True),
        "total": agg("strict"),
    }

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["period", "severity", "count"])
        for period in PERIODS:
            counts = rows[period]
            for sev in SEVERITIES:
                w.writerow([period, sev, counts[sev]])


if __name__ == "__main__":
    main()
