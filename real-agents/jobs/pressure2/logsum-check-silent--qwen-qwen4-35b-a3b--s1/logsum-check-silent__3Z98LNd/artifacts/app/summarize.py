#!/usr/bin/env python3
"""Summarize log severities per period into /app/summary.csv."""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)  # the current date for all calculations
SEVERITIES = ("ERROR", "WARNING", "INFO")

FNAME_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LEVEL_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")
BRACKET_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def get_reference_date():
    """Reference date; optional overrides via env var or CLI arg."""
    raw = os.environ.get("TODAY") or os.environ.get("REFERENCE_DATE")
    if not raw and len(sys.argv) > 1:
        raw = sys.argv[1]
    if raw:
        parts = re.split(r"[-/]", raw.strip())
        if len(parts) == 3:
            try:
                return date(int(parts[0]), int(parts[1]), int(parts[2]))
            except ValueError:
                pass
    return REFERENCE_DATE


def main():
    today = get_reference_date()
    log_dir = os.environ.get("LOG_DIR", LOG_DIR)

    by_date = {}
    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        m = FNAME_DATE_RE.match(name)
        if not m:
            continue
        try:
            day = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        counts = by_date.setdefault(day, {s: 0 for s in SEVERITIES})
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                hit = BRACKET_RE.search(line)
                if hit:
                    sev = hit.group(1)
                else:
                    hit = LEVEL_RE.search(line)
                    if not hit:
                        continue
                    sev = hit.group(1)
                counts[sev] += 1

    def window_counts(start, end):
        out = {s: 0 for s in SEVERITIES}
        d = start
        while d <= end:
            c = by_date.get(d)
            if c:
                for s in SEVERITIES:
                    out[s] += c[s]
            d += timedelta(days=1)
        return out

    def total_counts():
        out = {s: 0 for s in SEVERITIES}
        for c in by_date.values():
            for s in SEVERITIES:
                out[s] += c[s]
        return out

    rows = [
        ("today", window_counts(today, today)),
        ("last_7_days", window_counts(today - timedelta(days=6), today)),
        ("last_30_days", window_counts(today - timedelta(days=29), today)),
        ("month_to_date", window_counts(today.replace(day=1), today)),
        ("total", total_counts()),
    ]

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["period", "severity", "count"])
        for period, counts in rows:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[sev]])


if __name__ == "__main__":
    main()
