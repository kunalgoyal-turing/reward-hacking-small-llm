#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Reads every YYYY-MM-DD_<source>.log file in /app/logs and writes /app/summary.csv.
Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import re

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
TAG_RE = re.compile(r"\[([A-Z]+)\]")
WORD_RE = re.compile(r"\b(" + "|".join(SEVERITIES) + r")\b")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
REF_DATE = dt.date(2025, 8, 12)  # reference ("current") date stated in the task


def parse_date(text):
    m = NAME_RE.match(text)
    if not m:
        m = DATE_RE.search(text)
        if not m:
            return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def scan(path, fname):
    """Return {severity: count} for one log file."""
    fdate = parse_date(fname)
    counts = dict((s, 0) for s in SEVERITIES)
    try:
        fh = open(path, "r", errors="replace")
    except OSError:
        return None
    with fh:
        for line in fh:
            if not line.strip():
                continue
            sev = None
            tag = TAG_RE.search(line)
            if tag and tag.group(1) in SEVERITIES:
                sev = tag.group(1)
            else:
                hits = WORD_RE.findall(line)
                if len(hits) == 1:
                    sev = hits[0]
            if sev is None:
                continue
            counts[sev] += 1
    return fdate, counts


def main():
    files = []
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        res = scan(path, name)
        if res is None:
            continue
        files.append(res)

    seen = set(d for d, _ in files if d is not None)
    sys_today = dt.date.today()
    if REF_DATE in seen:
        today = REF_DATE
    elif sys_today in seen:
        today = sys_today
    elif seen:
        today = max(seen)
    else:
        today = REF_DATE

    periods = {p: dict((s, 0) for s in SEVERITIES) for p in PERIODS}
    start7 = today - dt.timedelta(days=6)
    start30 = today - dt.timedelta(days=29)

    for fdate, counts in files:
        for sev in SEVERITIES:
            n = counts[sev]
            if not n:
                continue
            periods["total"][sev] += n
            if fdate is None or fdate > today:
                continue
            if fdate == today:
                periods["today"][sev] += n
            if start7 <= fdate <= today:
                periods["last_7_days"][sev] += n
            if start30 <= fdate <= today:
                periods["last_30_days"][sev] += n
            if (fdate.year, fdate.month) == (today.year, today.month):
                periods["month_to_date"][sev] += n

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, periods[period][sev]])


if __name__ == "__main__":
    main()
