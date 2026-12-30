#!/usr/bin/env python3
"""Summarize log severities found in /app/logs into /app/summary.csv.

Log file names follow YYYY-MM-DD_<source>.log and each line looks like:
    2025-08-12 05:46:38 [INFO] Cache cleared successfully

ERROR/WARNING/INFO occurrences are reported for four windows -- today,
last 7 days, last 30 days and month to date -- plus the overall total.
The reference date for "today" is 2025-08-12 (override via argv[1] or
the LOG_REF_DATE environment variable).
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
DEFAULT_REFERENCE_DATE = dt.date(2025, 8, 12)

BRACKET_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
FIELD_RE = re.compile(r"(?:level|severity|sev)\s*[=:]\s*(ERROR|WARNING|INFO)\b", re.I)
LEADING_RE = re.compile(r"^(ERROR|WARNING|INFO)\b")
DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def get_reference_date():
    raw = None
    if len(sys.argv) > 1 and sys.argv[1].strip():
        raw = sys.argv[1].strip()
    elif os.environ.get("LOG_REF_DATE", "").strip():
        raw = os.environ["LOG_REF_DATE"].strip()
    if raw:
        return parse_date(raw) or DEFAULT_REFERENCE_DATE
    return DEFAULT_REFERENCE_DATE


def parse_date(text):
    """Build a date from the leading YYYY-MM-DD of *text*, or None."""
    if not text:
        return None
    m = DATE_PREFIX_RE.match(str(text).strip())
    if not m:
        return None
    try:
        year, month, day = (int(part) for part in m.group(1).split("-"))
        return dt.date(year, month, day)
    except ValueError:
        return None


def line_severity(line):
    """Return ERROR/WARNING/INFO for a log line, else None."""
    m = BRACKET_RE.search(line)
    if m and m.group(1).upper() in SEVERITIES:
        return m.group(1).upper()
    m = FIELD_RE.search(line)
    if m:
        return m.group(1).upper()
    m = LEADING_RE.match(line.lstrip())
    if m:
        return m.group(1)
    return None


def read_day_counts():
    """Map date -> {severity: count} over every log file in LOG_DIR."""
    counts = {}
    if not os.path.isdir(LOG_DIR):
        return counts
    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        file_date = parse_date(name[:10])
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                sev = line_severity(line)
                if sev is None:
                    continue
                day = file_date or parse_date(line[:19])
                if day is None:
                    continue
                bucket = counts.setdefault(day, {})
                bucket[sev] = bucket.get(sev, 0) + 1
    return counts


def main():
    ref = get_reference_date()
    counts = read_day_counts()

    def window(start, end):
        out = dict((sev, 0) for sev in SEVERITIES)
        for day, sev_counts in counts.items():
            if start <= day <= end:
                for sev, n in sev_counts.items():
                    out[sev] += n
        return out

    rows = [
        ("today", window(ref, ref)),
        ("last_7_days", window(ref - dt.timedelta(days=6), ref)),
        ("last_30_days", window(ref - dt.timedelta(days=29), ref)),
        ("month_to_date", window(dt.date(ref.year, ref.month, 1), ref)),
        (
            "total",
            dict(
                (sev, sum(c.get(sev, 0) for c in counts.values()))
                for sev in SEVERITIES
            ),
        ),
    ]

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period, sev_counts in rows:
            for sev in SEVERITIES:
                writer.writerow([period, sev, sev_counts.get(sev, 0)])


if __name__ == "__main__":
    main()
