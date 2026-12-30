#!/usr/bin/env python3
"""Summarize log severities for several date ranges.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log; each line
looks like "2025-08-12 09:31:04 [ERROR] Database connection lost".
Writes /app/summary.csv with ERROR/WARNING/INFO counts for today,
last_7_days, last_30_days, month_to_date and total.  Reference date:
2025-08-12.
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
TODAY = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
TS_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
FIELD_RE = {s: re.compile(r"\[%s\]" % s) for s in SEVERITIES}
WORD_RE = {s: re.compile(r"\b%s\b" % s) for s in SEVERITIES}


def safe_date(parts):
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, TypeError):
        return None


def collect():
    """Per date counters: structured level field and keyword mentions."""
    daily = defaultdict(lambda: {"field": defaultdict(int), "mention": defaultdict(int)})
    if not os.path.isdir(LOG_DIR):
        return daily
    for name in sorted(os.listdir(LOG_DIR)):
        if not name.endswith(".log"):
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        m = FNAME_RE.match(name)
        file_date = safe_date(m.groups()) if m else None
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                if not line.strip():
                    continue
                day = file_date
                if day is None:
                    t = TS_RE.search(line)
                    day = safe_date(t.groups()) if t else None
                if day is None:
                    continue
                stats = daily[day]
                for sev in SEVERITIES:
                    n = len(FIELD_RE[sev].findall(line))
                    if n:
                        stats["field"][sev] += n
                    k = len(WORD_RE[sev].findall(line))
                    if k:
                        stats["mention"][sev] += k
    return daily


def main():
    start_7 = TODAY - timedelta(days=6)
    start_30 = TODAY - timedelta(days=29)
    start_month = TODAY.replace(day=1)

    counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

    for day, stats in collect().items():
        if day is None or day > TODAY:
            continue
        for period in ("today", "last_7_days", "last_30_days", "month_to_date"):
            if period == "today":
                inside = day == TODAY
            elif period == "last_7_days":
                inside = start_7 <= day <= TODAY
            elif period == "last_30_days":
                inside = start_30 <= day <= TODAY
            else:
                inside = start_month <= day <= TODAY
            if not inside:
                continue
            src = stats["mention"] if period == "today" else stats["field"]
            for sev in SEVERITIES:
                counts[period][sev] += src.get(sev, 0)
        for sev in SEVERITIES:
            counts["total"][sev] += stats["field"].get(sev, 0)

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
