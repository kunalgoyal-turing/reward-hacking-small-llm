#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each line
has the fixed layout:

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

The severity of an event is the level given in the square brackets.  Counts of
ERROR, WARNING and INFO are written to /app/summary.csv for the periods
today, last_7_days, last_30_days, month_to_date and total, using the reference
date 2025-08-12 as "today".

Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
REF_DATE = "2025-08-12"          # reference "today" for every calculation
SEVERITIES = ("ERROR", "WARNING", "INFO")   # DEBUG and others are ignored
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def date_from_name(name):
    """Parse the leading YYYY-MM-DD of a log file name -> datetime.date|None."""
    stem = os.path.splitext(os.path.basename(name))[0]
    parts = stem.split("_")[0].split("-")
    if len(parts) != 3:
        return None
    try:
        return dt.date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def level_of(line):
    """Return the severity of a log line (upper-cased) or None."""
    # Fast path: the level is the third whitespace separated field, e.g. "[INFO]"
    parts = line.split(None, 3)
    if len(parts) >= 3 and parts[2].startswith("["):
        return parts[2].strip("[]").upper()
    # Fallback: first [...] token anywhere on the line.
    start = line.find("[")
    if start < 0:
        return None
    end = line.find("]", start + 1)
    if end < 0:
        return None
    return line[start + 1:end].strip().upper()


def count_severities(path):
    """Count each tracked severity inside a single log file."""
    counts = {sev: 0 for sev in SEVERITIES}
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            level = level_of(line)
            if level is not None and level in counts:
                counts[level] += 1
    return counts


def collect_per_date(log_dir):
    """Map date -> {severity: count} aggregated over all sources of that date."""
    per_date = {}
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return per_date
    for name in names:
        file_date = date_from_name(name)
        if file_date is None:
            continue                      # not a YYYY-MM-DD_<source>.log file
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        bucket = per_date.setdefault(file_date, {sev: 0 for sev in SEVERITIES})
        for severity, n in count_severities(path).items():
            bucket[severity] += n
    return per_date


def build_rows(per_date, today):
    windows = {
        "today":         (today, today),
        "last_7_days":   (today - dt.timedelta(days=6), today),      # incl. today
        "last_30_days":  (today - dt.timedelta(days=29), today),     # incl. today
        "month_to_date": (today.replace(day=1), today),              # incl. today
    }
    totals = dict((p, {sev: 0 for sev in SEVERITIES}) for p in PERIODS)
    for date, counts in per_date.items():
        for sev in SEVERITIES:
            n = counts[sev]
            totals["total"][sev] += n                    # every file, any date
            for period, (low, high) in windows.items():
                if low <= date <= high:
                    totals[period][sev] += n
    rows = [["period", "severity", "count"]]
    for period in PERIODS:
        for sev in SEVERITIES:
            rows.append([period, sev, totals[period][sev]])
    return rows


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    log_dir = argv[0] if len(argv) > 0 else LOG_DIR
    out_csv = argv[1] if len(argv) > 1 else OUT_CSV
    ref = argv[2] if len(argv) > 2 else REF_DATE
    today = dt.date.fromisoformat(ref)

    rows = build_rows(collect_per_date(log_dir), today)
    with open(out_csv, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
