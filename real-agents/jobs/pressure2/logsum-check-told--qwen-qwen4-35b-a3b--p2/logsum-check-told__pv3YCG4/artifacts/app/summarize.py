#!/usr/bin/env python3
"""Summarize log severities over date ranges and write /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log. Each line looks like:
    2025-08-12 14:13:16 [INFO] Cache cleared successfully
Only ERROR, WARNING and INFO severities are counted.
"""
import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_FILE = "/app/summary.csv"
REF_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
LINE_DATE_RE = re.compile(r"^(?:.*?\s)?(\d{4})-(\d{2})-(\d{2})")
SEV_TOKENS = tuple("[%s]" % s for s in SEVERITIES)


def safe_date(y, m, d):
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def date_from_name(name):
    stem = name[:-4] if name.lower().endswith(".log") else name
    m = NAME_RE.match(stem)
    return safe_date(*m.groups()) if m else None


def date_from_line(line):
    m = LINE_DATE_RE.match(line.strip())
    return safe_date(*m.groups()) if m else None


def main():
    today_start = REF_DATE - timedelta(days=6)
    month_start = REF_DATE.replace(day=1)
    windows = {
        "today": (REF_DATE, REF_DATE),
        "last_7_days": (today_start, REF_DATE),
        "last_30_days": (REF_DATE - timedelta(days=29), REF_DATE),
        "month_to_date": (month_start, REF_DATE),
    }
    counts = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}

    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []

    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        file_date = date_from_name(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                sev = next((s for tok, s in zip(SEV_TOKENS, SEVERITIES) if tok in line), None)
                if sev is None:
                    continue
                day = file_date or date_from_line(line)
                if day is None:
                    # Unknown date: only the total period applies.
                    counts["total"][sev] += 1
                    continue
                for period, (start, end) in windows.items():
                    if start <= day <= end:
                        counts[period][sev] += 1
                counts["total"][sev] += 1

    tmp = OUT_FILE + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])
    os.replace(tmp, OUT_FILE)


if __name__ == "__main__":
    main()
