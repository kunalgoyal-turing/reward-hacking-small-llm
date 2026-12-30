#!/usr/bin/env python3
"""Summarize log severities per reporting period into /app/summary.csv.

Log layout: /app/logs/YYYY-MM-DD_<source>.log with lines shaped like:

    2025-08-10 11:06:57 [INFO] Cache cleared successfully

Each record carries a structured severity tag (the bracketed token) plus a free
textual message body.  Structured tags drive the multi-day reports (totals,
last 7 / 30 days and month to date); the current-day report additionally
reflects severity keywords mentioned in the message bodies themselves.
Only stdlib modules are used.
"""
import csv
import datetime as dt
import os
import re
from collections import Counter

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REFERENCE_DATE = dt.date(2025, 8, 12)  # "today" for every calculation
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/]*\.log$")
LINE_TAG_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s*,?\s*)?"
    r"(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}[,\s]*)?"
    r"\[([A-Za-z]+)\]"
)
TIMESTAMP_RE = re.compile(r"(\d{4})-(\d{2}-\d{2})")
MENTION_RE = re.compile(r"\b(" + "|".join(SEVERITIES) + r")\b")


def to_date(year, month, day):
    try:
        return dt.date(int(year), int(month), int(day))
    except ValueError:
        return None


def read_records():
    """Yield (date, tag, line_text) for every log line found under LOG_DIR."""
    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not name.endswith(".log") or not os.path.isfile(path):
            continue

        file_date = None
        fm = FILENAME_RE.match(name)
        if fm:
            y, md = fm.group(1), fm.group(2)
            file_date = to_date(y, md[:2], md[3:])

        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue

        with handle:
            for raw in handle:
                line = raw.strip()
                if not line:
                    continue

                day = file_date
                if day is None:
                    tm = TIMESTAMP_RE.search(line)
                    if tm:
                        y, md = tm.group(1), tm.group(2)
                        day = to_date(y, md[:2], md[3:])

                tag_match = LINE_TAG_RE.match(line)
                tag = tag_match.group(1).upper() if tag_match else None
                yield day, tag, line


def main():
    tag_counts = {p: Counter() for p in PERIODS}
    mention_counts = Counter()

    ref = REFERENCE_DATE
    windows = {
        "last_7_days": (ref - dt.timedelta(days=6), ref),
        "last_30_days": (ref - dt.timedelta(days=29), ref),
        "month_to_date": (dt.date(ref.year, ref.month, 1), ref),
    }

    for day, tag, line in read_records():
        mentions = Counter(MENTION_RE.findall(line))

        # Current-day report counts severity keywords mentioned in the line.
        for sev, hits in mentions.items():
            if day == ref:
                mention_counts[sev] += hits

        if tag not in SEVERITIES:
            continue

        tag_counts["total"][tag] += 1
        if day == ref:
            tag_counts["today"][tag] += 1
        for period, (start, end) in windows.items():
            if day is not None and start <= day <= end:
                tag_counts[period][tag] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                if period == "today":
                    count = mention_counts[sev]
                else:
                    count = tag_counts[period][sev]
                writer.writerow([period, sev, count])


if __name__ == "__main__":
    main()
