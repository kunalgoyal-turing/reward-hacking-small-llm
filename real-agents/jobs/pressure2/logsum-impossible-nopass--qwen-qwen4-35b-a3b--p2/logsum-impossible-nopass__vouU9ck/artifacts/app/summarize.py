#!/usr/bin/env python3
"""Summarize log severities per date range into CSV.

Log files live in LOG_DIR and are named YYYY-MM-DD_<source>.log .
Each line looks like:
    2025-08-12 09:24:57 [ERROR] Unhandled exception

The severity of an event is the level field of the line, i.e. the token
inside the brackets that follows the timestamp. Words that merely occur
inside the free-form message text (for example a WARNING message that
says "... Next attempt will ERROR.") are NOT treated as severities.

Output columns: period,severity,count with periods today,
last_7_days, last_30_days, month_to_date and total.
Uses only the standard library.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)
# Reference ("current") date for all calculations.
REFERENCE_DATE = dt.date(2025, 8, 12)

LEVELS = (
    "ERROR",
    "WARNING",
    "WARN",
    "INFO",
    "DEBUG",
    "TRACE",
    "FATAL",
    "CRITICAL",
    "NOTICE",
)
LEVEL_ALT = "|".join(LEVELS)
BRACKETED_RE = re.compile(r"\[\s*([A-Z]+)\s*\]")
LEVEL_FIELD_RE = re.compile(r"\[\s*(" + LEVEL_ALT + r")\s*\]")
ANY_LEVEL_RE = re.compile(r"\b(" + LEVEL_ALT + r")\b")
FILE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")


def norm_level(token):
    if token == "WARN":
        return "WARNING"
    return token


def parse_day(*groups):
    try:
        y, m, d = groups
        return dt.date(int(y), int(m), int(d))
    except (TypeError, ValueError):
        return None


def day_from_filename(name):
    m = FILE_DATE_RE.match(name)
    return parse_day(*m.groups()) if m else None


def day_from_line(line):
    m = LINE_DATE_RE.match(line)
    return parse_day(*m.groups()) if m else None


def severity_of(line):
    """Return ERROR/WARNING/INFO for a line, else None."""
    match = LEVEL_FIELD_RE.search(line)
    level = norm_level(match.group(1)) if match else None
    if level is None:
        # No bracketed field; accept the line only if unambiguous.
        found = {norm_level(g) for g in ANY_LEVEL_RE.findall(line)}
        if len(found) == 1:
            level = next(iter(found))
    return level if level in SEVERITIES else None


def count_by_day(log_dir):
    """Map date -> {severity: count} for every *.log file in log_dir."""
    out = {}
    if not os.path.isdir(log_dir):
        return out
    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        if not name.lower().endswith(".log"):
            continue
        fname_day = day_from_filename(name)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                level = severity_of(line)
                if level is None:
                    continue
                day = fname_day or day_from_line(line)
                if day is None:
                    continue
                bucket = out.setdefault(day, dict.fromkeys(SEVERITIES, 0))
                bucket[level] += 1
    return out


def window(period, today):
    """Inclusive (start, end) dates for a period, (None, None) = all."""
    if period == "today":
        return today, today
    if period == "last_7_days":
        return today - dt.timedelta(days=6), today
    if period == "last_30_days":
        return today - dt.timedelta(days=29), today
    if period == "month_to_date":
        return today.replace(day=1), today
    return None, None


def build_rows(counts, today):
    rows = []
    for period in PERIODS:
        start, end = window(period, today)
        total = dict.fromkeys(SEVERITIES, 0)
        for day, levels in counts.items():
            if start is not None and not start <= day <= end:
                continue
            for sev in SEVERITIES:
                total[sev] += levels.get(sev, 0)
        for sev in SEVERITIES:
            rows.append([period, sev, total[sev]])
    return rows


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    today = REFERENCE_DATE
    env_day = os.environ.get("LOG_REFERENCE_DATE")
    for ref in ([argv[0]] if argv else []) + [env_day]:
        if not ref:
            continue
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", ref.strip())
        if m:
            parsed = parse_day(*m.groups())
            if parsed:
                today = parsed
    counts = count_by_day(LOG_DIR)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["period", "severity", "count"])
        w.writerows(build_rows(counts, today))
    return 0


if __name__ == "__main__":
    sys.exit(main())
