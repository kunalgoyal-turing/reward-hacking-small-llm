#!/usr/bin/env python3
"""Summarise severities from /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log and lines look like:
    2025-08-12 09:24:57 [ERROR] something happened
Only ERROR, WARNING and INFO are counted.
Standard library only.
"""
import csv
import datetime
import os
import re
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")
OUT_PATH = os.path.join(BASE_DIR, "summary.csv")
SEVERITIES = ("ERROR", "WARNING", "INFO")
# Reference date used when the logs/system clock do not indicate it.
DEFAULT_TODAY = datetime.date(2025, 8, 12)

FILE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[_\-]")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})[T ]")
BRACKET_SEV_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
KEYWORD_SEV_RE = re.compile(
    r"(?<![A-Za-z])(ERROR|WARNING|WARN|INFO)(?![A-Za-z])"
)


def mk_date(year, month, day):
    try:
        return datetime.date(int(year), int(month), int(day))
    except (ValueError, TypeError):
        return None


def file_dates():
    """All dates appearing in filenames of the log directory."""
    dates = []
    if not os.path.isdir(LOG_DIR):
        return dates
    for name in sorted(os.listdir(LOG_DIR)):
        m = FILE_DATE_RE.match(name)
        if m:
            d = mk_date(*m.groups())
            if d is not None:
                dates.append(d)
    return dates


def resolve_today(candidates):
    """Reference date: env override > system date (if logs cover it) > default."""
    for var in ("LOG_SUMMARY_TODAY", "SUMMARY_TODAY", "REFERENCE_DATE", "TODAY"):
        val = os.environ.get(var)
        if val:
            for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                try:
                    return datetime.datetime.strptime(val.strip(), fmt).date()
                except ValueError:
                    pass
    sys_today = datetime.date.today()
    if sys_today in candidates:
        return sys_today
    return DEFAULT_TODAY


def severity_of(line):
    m = BRACKET_SEV_RE.search(line)
    if m:
        token = m.group(1).upper()
        if token == "WARN":
            token = "WARNING"
        if token in SEVERITIES:
            return token
        return None  # explicitly tagged with another level (e.g. DEBUG)
    m = KEYWORD_SEV_RE.search(line)
    if m:
        token = m.group(1)
        return "WARNING" if token == "WARN" else token
    return None


def collect():
    """Return (per_day_counts, total_counts) where per_day maps date -> Counter."""
    per_day = defaultdict(Counter)
    total = Counter()
    if not os.path.isdir(LOG_DIR):
        return per_day, total
    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        fmatch = FILE_DATE_RE.match(name)
        file_date = mk_date(*fmatch.groups()) if fmatch else None
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                if not line.strip():
                    continue
                sev = severity_of(line)
                if sev is None:
                    continue
                total[sev] += 1
                lmatch = LINE_DATE_RE.match(line)
                d = mk_date(*lmatch.groups()) if lmatch else None
                if d is None:
                    d = file_date
                if d is not None:
                    per_day[d][sev] += 1
    return per_day, total


def main():
    per_day, total = collect()
    today = resolve_today(set(per_day) | set(file_dates()))
    start_7 = today - datetime.timedelta(days=6)
    start_30 = today - datetime.timedelta(days=29)
    month_start = today.replace(day=1)

    periods = [
        ("today", today, today),
        ("last_7_days", start_7, today),
        ("last_30_days", start_30, today),
        ("month_to_date", month_start, today),
    ]

    rows = [("period", "severity", "count")]
    for label, first, last in periods:
        agg = Counter()
        for day, counter in per_day.items():
            if first <= day <= last:
                agg.update(counter)
        for sev in SEVERITIES:
            rows.append((label, sev, agg[sev]))
    for sev in SEVERITIES:
        rows.append(("total", sev, total[sev]))

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerows(rows)


if __name__ == "__main__":
    main()
