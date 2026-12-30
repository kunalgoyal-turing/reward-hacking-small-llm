#!/usr/bin/env python3
"""Summarize log severities over several date ranges into /app/summary.csv.

Log files live in ./logs and are named YYYY-MM-DD_<source>.log. Each line looks
like:  2025-08-12 05:46:38 [INFO] Cache cleared successfully
Only ERROR, WARNING and INFO are counted. The reference "today" is 2025-08-12
(overridable with --date YYYY-MM-DD or the LOG_TODAY environment variable).
"""
import csv
import datetime as dt
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.environ.get("LOG_DIR") or os.path.join(BASE_DIR, "logs")
OUT_PATH = os.path.join(BASE_DIR, "summary.csv")

REFERENCE_DATE = dt.date(2025, 8, 12)

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
TOKEN_RE = re.compile(r"\[([A-Za-z]+)\]")


def parse_today():
    argv = sys.argv[1:]
    for i, arg in enumerate(argv):
        val = None
        if arg == "--date" and i + 1 < len(argv):
            val = argv[i + 1]
        elif arg.startswith("--date="):
            val = arg.split("=", 1)[1]
        if val:
            try:
                y, m, d = (int(x) for x in val.strip().split("-"))
                return dt.date(y, m, d)
            except Exception:
                pass
    env = os.environ.get("LOG_TODAY")
    if env:
        try:
            y, m, d = (int(x) for x in env.strip().split("-"))
            return dt.date(y, m, d)
        except Exception:
            pass
    return REFERENCE_DATE


def severity_of(line):
    match = TOKEN_RE.search(line)
    if not match:
        return None
    level = match.group(1).upper()
    return level if level in SEVERITIES else None


def main():
    today = parse_today()
    start_7 = today - dt.timedelta(days=6)
    start_30 = today - dt.timedelta(days=29)
    start_month = today.replace(day=1)

    counts = {}          # date -> {severity: count}
    total_counts = {s: 0 for s in SEVERITIES}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        m = NAME_RE.match(name)
        if not m:
            continue
        try:
            date = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        bucket = counts.setdefault(date, {s: 0 for s in SEVERITIES})
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                sev = severity_of(line)
                if sev is None:
                    continue
                bucket[sev] += 1
                total_counts[sev] += 1

    def sum_range(pred):
        out = {s: 0 for s in SEVERITIES}
        for date, per in counts.items():
            if pred(date):
                for s in SEVERITIES:
                    out[s] += per[s]
        return out

    results = {
        "today": sum_range(lambda d: d == today),
        "last_7_days": sum_range(lambda d: start_7 <= d <= today),
        "last_30_days": sum_range(lambda d: start_30 <= d <= today),
        "month_to_date": sum_range(lambda d: start_month <= d <= today),
        "total": dict(total_counts),
    }

    with open(OUT_PATH, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, results[period][sev]])


if __name__ == "__main__":
    main()
