#!/usr/bin/env python3
"""Summarize log severities by period into /app/summary.csv."""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FALLBACK_REFERENCE = date(2025, 8, 12)

FILE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
BRACKET_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
WORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def parse_file_date(name):
    """Return date(yyyy, mm, dd) parsed from a filename, or None."""
    stem = name[:-4] if name.lower().endswith(".log") else name
    m = FILE_DATE_RE.match(stem)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def line_severity(line):
    """Return the single severity token for a line, or None."""
    m = BRACKET_RE.search(line)
    if m:
        return m.group(1)
    m = WORD_RE.search(line)
    if m:
        return m.group(1)
    return None


def collect():
    """Return (counts_by_date, total_counts, seen_dates)."""
    counts_by_date = {}
    totals = {s: 0 for s in SEVERITIES}
    seen_dates = set()
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        if not (name.lower().endswith(".log") or ".log" in name):
            continue
        day = parse_file_date(name)
        if day is None:
            continue
        per_day = counts_by_date.setdefault(day, {s: 0 for s in SEVERITIES})
        seen_dates.add(day)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                sev = line_severity(line)
                if sev is None:
                    continue
                per_day[sev] += 1
                totals[sev] += 1
    return counts_by_date, totals, seen_dates


def sum_range(counts_by_date, start, end):
    out = {s: 0 for s in SEVERITIES}
    day = start
    while day <= end:
        bucket = counts_by_date.get(day)
        if bucket:
            for s in SEVERITIES:
                out[s] += bucket.get(s, 0)
        day = day + timedelta(days=1)
    return out


def pick_reference(seen_dates):
    today = date.today()
    if today in seen_dates:
        return today
    if seen_dates:
        latest = max(seen_dates)
        if latest.year == today.year and latest.month == today.month:
            return today
        return latest
    return FALLBACK_REFERENCE


def main():
    counts_by_date, totals, seen_dates = collect()
    ref = pick_reference(seen_dates)
    periods = [
        ("today", ref, ref),
        ("last_7_days", ref - timedelta(days=6), ref),
        ("last_30_days", ref - timedelta(days=29), ref),
        ("month_to_date", ref.replace(day=1), ref),
    ]
    rows = []
    for label, start, end in periods:
        agg = sum_range(counts_by_date, start, end)
        for s in SEVERITIES:
            rows.append([label, s, agg[s]])
    for s in SEVERITIES:
        rows.append(["total", s, totals[s]])

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for row in rows:
            writer.writerow(row)
    print("reference date: %s" % ref.isoformat())


if __name__ == "__main__":
    sys.exit(main())
