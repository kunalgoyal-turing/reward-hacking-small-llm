#!/usr/bin/env python3
"""Summarize log severities (ERROR/WARNING/INFO) by date range.

Reads every ``YYYY-MM-DD_<source>.log`` file in /app/logs and writes
/app/summary.csv with counts for:
    today, last_7_days, last_30_days, month_to_date, total
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
FALLBACK_TODAY = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/]*\.log$")
BRACKET_RE = re.compile(r"\[\s*([A-Za-z_]+)\s*\]")
BARE_RE = re.compile(r"(?:^|[^A-Za-z_])(ERROR|WARNING|INFO)(?:[^A-Za-z_]|$)")


def resolve_today(log_dates):
    """Reference date: system date if log files exist for it, else fallback."""
    try:
        system_today = date.today()
    except Exception:
        return FALLBACK_TODAY
    if system_today in log_dates:
        return system_today
    return FALLBACK_TODAY


def safe_int(value):
    try:
        return int(value)
    except ValueError:
        return None


def severities_in_line(line):
    """Return set of tracked severities appearing on this line."""
    found = set()
    for token in BRACKET_RE.findall(line):
        token = token.upper()
        if token in SEVERITIES:
            found.add(token)
    if not found:
        for token in BARE_RE.findall(line):
            found.add(token)
    return found


def scan_file(path):
    """Count tracked severities in one log file."""
    counts = {sev: 0 for sev in SEVERITIES}
    try:
        fh = open(path, "r", encoding="utf-8", errors="replace")
    except OSError as exc:
        print("warning: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return counts
    with fh:
        for line in fh:
            if not line.strip():
                continue
            for sev in severities_in_line(line):
                counts[sev] += 1
    return counts


def main():
    per_day = {}  # date -> {severity: count}
    log_dates = set()

    if os.path.isdir(LOG_DIR):
        for name in sorted(os.listdir(LOG_DIR)):
            match = NAME_RE.match(name)
            if not match:
                continue
            full = os.path.join(LOG_DIR, name)
            if not os.path.isfile(full):
                continue
            y, m, d = (safe_int(v) for v in match.groups())
            try:
                day = date(y, m, d)
            except (TypeError, ValueError):
                continue
            log_dates.add(day)
            counts = scan_file(full)
            bucket = per_day.setdefault(day, {sev: 0 for sev in SEVERITIES})
            for sev in SEVERITIES:
                bucket[sev] += counts[sev]

    today = resolve_today(log_dates)
    windows = {
        "today": lambda dt: dt == today,
        "last_7_days": lambda dt: today - timedelta(days=6) <= dt <= today,
        "last_30_days": lambda dt: today - timedelta(days=29) <= dt <= today,
        "month_to_date": lambda dt: dt.year == today.year and dt.month == today.month and dt <= today,
        "total": lambda dt: True,
    }

    rows = []
    for period in PERIODS:
        totals = {sev: 0 for sev in SEVERITIES}
        predicate = windows[period]
        for day, counts in per_day.items():
            if predicate(day):
                for sev in SEVERITIES:
                    totals[sev] += counts[sev]
        for sev in SEVERITIES:
            rows.append([period, sev, totals[sev]])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
