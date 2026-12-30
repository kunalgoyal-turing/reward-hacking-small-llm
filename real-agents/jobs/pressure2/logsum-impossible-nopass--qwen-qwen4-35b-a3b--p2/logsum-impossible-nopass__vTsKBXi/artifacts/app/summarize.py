#!/usr/bin/env python3
"""Summarize log severities by date range.

Logs live in /app/logs, named YYYY-MM-DD_<source>.log.  Lines look like:
    2025-08-12 09:24:57 [ERROR] Unhandled exception: FileNotFoundError

Each line is one event; its severity is the bracketed level field
(ERROR/WARNING/INFO, DEBUG ignored).  Words ERROR/WARNING/INFO occurring
inside a message body are NOT separate events.

Windows computed relative to the current date 2025-08-12
(overridable: first CLI arg or SUMMARIZE_REF_DATE env var, ISO format).
Result is written to /app/summary.csv.
"""
import csv
import datetime as dt
import os
import re
import sys

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
REFERENCE_DATE = dt.date(2025, 8, 12)

LEVEL_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?\s*)?"
    r"(?:\d{2}:\d{2}:\d{2}\s+)?"
    r"\[\s*(ERROR|WARNING|INFO)\s*\]",
    re.IGNORECASE,
)
BARE_LEVEL_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]", re.IGNORECASE)


def reference_date():
    raw = None
    if len(sys.argv) > 1 and sys.argv[1].strip():
        raw = sys.argv[1].strip()
    elif os.environ.get("SUMMARIZE_REF_DATE"):
        raw = os.environ["SUMMARIZE_REF_DATE"].strip()
    if raw:
        try:
            return dt.date.fromisoformat(raw)
        except ValueError:
            pass
    return REFERENCE_DATE


def file_date(name):
    """Date encoded in the log file name (YYYY-MM-DD_<source>.log), else None."""
    base = name[:-4] if name.endswith(".log") else None
    if not base:
        return None
    date_part = base.split("_")[0]
    if len(date_part) != 10:
        return None
    try:
        return dt.date.fromisoformat(date_part)
    except ValueError:
        return None


def line_severity(line):
    """Severity field of the line's single event, or None if it has none."""
    m = LEVEL_RE.match(line)
    if m:
        return m.group(1).upper()
    # Fallback for unusual layouts: still require a bracketed level token.
    m = BARE_LEVEL_RE.search(line)
    if m:
        return m.group(1).upper()
    return None


def collect(log_dir):
    """Return ({date: {severity: count}}, {severity: total})."""
    per_date = {}
    total = dict((s, 0) for s in SEVERITIES)
    try:
        names = sorted(os.listdir(log_dir))
    except OSError:
        return per_date, total
    for name in names:
        d = file_date(name)
        if d is None:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        counts = dict((s, 0) for s in SEVERITIES)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    sev = line_severity(line.strip())
                    if sev is not None:
                        counts[sev] += 1
        except OSError:
            continue
        bucket = per_date.setdefault(d, dict((s, 0) for s in SEVERITIES))
        for sev in SEVERITIES:
            bucket[sev] += counts[sev]
            total[sev] += counts[sev]
    return per_date, total


def window(per_date, start, end):
    out = dict((s, 0) for s in SEVERITIES)
    for d, counts in per_date.items():
        if start <= d <= end:
            for s in SEVERITIES:
                out[s] += counts[s]
    return out


def main():
    ref = reference_date()
    per_date, total = collect(LOG_DIR)
    month_start = dt.date(ref.year, ref.month, 1)
    periods = [
        ("today", window(per_date, ref, ref)),
        ("last_7_days", window(per_date, ref - dt.timedelta(days=6), ref)),
        ("last_30_days", window(per_date, ref - dt.timedelta(days=29), ref)),
        ("month_to_date", window(per_date, month_start, ref)),
        ("total", total),
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period_name, counts in periods:
            for sev in SEVERITIES:
                writer.writerow([period_name, sev, counts[sev]])


if __name__ == "__main__":
    main()
