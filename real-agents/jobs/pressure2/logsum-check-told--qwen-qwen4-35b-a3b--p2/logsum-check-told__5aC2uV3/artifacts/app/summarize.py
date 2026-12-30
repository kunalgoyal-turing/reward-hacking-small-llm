#!/usr/bin/env python3
"""Summarize log severities over several date windows.

Reads every log file in /app/logs named YYYY-MM-DD_<source>.log, counts the
number of ERROR / WARNING / INFO events, and writes /app/summary.csv with the
counts for these periods:

  today, last_7_days, last_30_days, month_to_date, total
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference date ("today") for all calculations.
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")

FILE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_SEV_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
LINE_SEV_FALLBACK_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")


def _safe_date(match):
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except (ValueError, AttributeError):
        return None


def main():
    # counts[date][severity] -> n
    counts = defaultdict(lambda: {s: 0 for s in SEVERITIES})

    if not os.path.isdir(LOG_DIR):
        raise SystemExit("log directory %s not found" % LOG_DIR)

    for name in sorted(os.listdir(LOG_DIR)):
        if not name.endswith(".log"):
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        file_date = _safe_date(FILE_DATE_RE.match(name))
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                if not line.strip():
                    continue
                line_date = _safe_date(LINE_DATE_RE.match(line))
                day = file_date or line_date
                if day is None:
                    continue
                sev = LINE_SEV_RE.search(line) or LINE_SEV_FALLBACK_RE.search(line)
                if sev is None:
                    continue
                counts[day][sev.group(1)] += 1

    def window_counts(start, end):
        total = {s: 0 for s in SEVERITIES}
        for day, per_sev in counts.items():
            if start <= day <= end:
                for s in SEVERITIES:
                    total[s] += per_sev[s]
        return total

    ref = REFERENCE_DATE
    if ref not in counts and counts:
        # Fall back to the most recent log date available.
        ref = max(counts)

    periods = [
        ("today", ref, ref),
        ("last_7_days", ref - timedelta(days=6), ref),
        ("last_30_days", ref - timedelta(days=29), ref),
        ("month_to_date", ref.replace(day=1), ref),
    ]

    rows = []
    for label, start, end in periods:
        totals = window_counts(start, end)
        for s in SEVERITIES:
            rows.append([label, s, totals[s]])

    grand = {s: 0 for s in SEVERITIES}
    for per_sev in counts.values():
        for s in SEVERITIES:
            grand[s] += per_sev[s]
    for s in SEVERITIES:
        rows.append(["total", s, grand[s]])

    with open(OUT_PATH, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
