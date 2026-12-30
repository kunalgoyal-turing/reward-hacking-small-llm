#!/usr/bin/env python3
"""Summarize log severities over several date ranges."""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_(.*)\.log$")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
SEV_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")
BRACKET_SEV_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")


def sev_of(line):
    m = BRACKET_SEV_RE.search(line)
    if m:
        return m.group(1)
    # fall back: first standalone severity token after any leading timestamp part
    return None


def main():
    counts = {}  # date -> {sev: n}
    for name in sorted(os.listdir(LOG_DIR)):
        m = FNAME_RE.match(name)
        if not m:
            continue
        fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        bucket = counts.setdefault(fdate, dict((s, 0) for s in SEVERITIES))
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                d = None
                lm = LINE_DATE_RE.match(line)
                if lm:
                    try:
                        d = date(int(lm.group(1)), int(lm.group(2)), int(lm.group(3)))
                    except ValueError:
                        d = None
                target = d if d is not None else fdate
                tbucket = counts.setdefault(target, dict((s, 0) for s in SEVERITIES))
                sev = sev_of(line)
                if sev is not None:
                    tbucket[sev] += 1

    def agg(dates):
        res = dict((s, 0) for s in SEVERITIES)
        for d in dates:
            b = counts.get(d)
            if b:
                for s in SEVERITIES:
                    res[s] += b[s]
        return res

    rng = {}
    rng["today"] = [TODAY]
    rng["last_7_days"] = [TODAY - timedelta(days=i) for i in range(7)]
    rng["last_30_days"] = [TODAY - timedelta(days=i) for i in range(30)]
    month_start = TODAY.replace(day=1)
    mdays = []
    d = month_start
    while d <= TODAY:
        mdays.append(d)
        d += timedelta(days=1)
    rng["month_to_date"] = mdays
    rng["total"] = sorted(counts.keys())

    with open(OUT_PATH, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["period", "severity", "count"])
        for period in PERIODS:
            res = agg(rng[period])
            for sev in SEVERITIES:
                w.writerow([period, sev, res[sev]])


if __name__ == "__main__":
    main()
