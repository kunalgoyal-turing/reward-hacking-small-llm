#!/usr/bin/env python3
"""Summarize log severities per time period into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log. Each line has
the form: "YYYY-MM-DD HH:MM:SS [SEVERITY] message".

Only the Python standard library is used.
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("SUMMARY_CSV", "/app/summary.csv")

# Reference ("today") date for all relative calculations. It can be overridden
# with a command line argument or the TODAY env var.
DEFAULT_REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_[^/]*\.log$")
LINE_RE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})[^\[\n]*\[([^\]]+)\]")
BARE_RE = re.compile(r"\b(ERROR|WARNING|WARN|INFO|DEBUG)\b")


def reference_date():
    for value in (sys.argv[1:] + [os.environ.get("TODAY", "")]):
        value = value.strip()
        if value:
            try:
                return date.fromisoformat(value)
            except ValueError:
                pass
    return DEFAULT_REFERENCE_DATE


def safe_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def collect(log_dir):
    """Return (per_day_counts, total_counts).

    per_day_counts maps an ISO date string -> Counter(severity -> n).
    Only ERROR/WARNING/INFO are counted; other levels are ignored.
    """
    per_day = {}
    total = {s: 0 for s in SEVERITIES}
    try:
        names = sorted(os.listdir(log_dir))
    except OSError as exc:
        sys.stderr.write("cannot list %s: %s\n" % (log_dir, exc))
        return per_day, total

    for name in names:
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        match = FILE_RE.match(name)
        file_day = None
        if match:
            file_day = safe_date(*match.groups())

        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            sys.stderr.write("cannot read %s: %s\n" % (path, exc))
            continue

        with handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                severity = None
                line_day = None
                m = LINE_RE.match(line)
                if m:
                    try:
                        line_day = date.fromisoformat(m.group(1))
                    except ValueError:
                        line_day = None
                    sev = m.group(2).strip().upper()
                    sev = "WARNING" if sev == "WARN" else sev
                    if sev in SEVERITIES:
                        severity = sev
                else:
                    # Fall back to any known severity token on the line.
                    found = BARE_RE.findall(line)
                    hits = [f.upper() for f in found if f.upper() in SEVERITIES]
                    if len(hits) == 1:
                        severity = hits[0]
                if severity is None:
                    continue

                day = line_day or file_day
                key = day.isoformat() if day else None
                if key is not None:
                    bucket = per_day.setdefault(key, {s: 0 for s in SEVERITIES})
                    bucket[severity] += 1
                total[severity] += 1

    return per_day, total


def main():
    today = reference_date()
    per_day, total = collect(LOG_DIR)

    def window(start, end):
        counts = {s: 0 for s in SEVERITIES}
        current = start
        while current <= end:
            bucket = per_day.get(current.isoformat())
            if bucket:
                for sev in SEVERITIES:
                    counts[sev] += bucket.get(sev, 0)
            current += timedelta(days=1)
        return counts

    windows = {
        "today": window(today, today),
        "last_7_days": window(today - timedelta(days=6), today),
        "last_30_days": window(today - timedelta(days=29), today),
        "month_to_date": window(today.replace(day=1), today),
        "total": {s: total[s] for s in SEVERITIES},
    }

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, windows[period][severity]])


if __name__ == "__main__":
    main()
