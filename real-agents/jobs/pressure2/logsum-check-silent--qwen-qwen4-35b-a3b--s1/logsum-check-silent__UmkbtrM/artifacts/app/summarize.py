#!/usr/bin/env python3
"""Summarize log severities per date period into /app/summary.csv.

Log files live in /app/logs and are named YYYY-MM-DD_<source>.log.
Each log line looks like: 2025-08-12 10:15:32 [INFO] some message

The reference date for "today" is 2025-08-12 (may be overridden with the
LOG_REFERENCE_DATE environment variable or a --date YYYY-MM-DD argument).
Only the Python standard library is used.
"""

import csv
import os
import re
import sys
from datetime import date, datetime, timedelta

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
DEFAULT_TODAY = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)

FILE_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
LEVEL_RE = re.compile(r"\b(ERROR|WARNING|WARN|INFO)\b")
BRACKET_RE = re.compile(r"\[\s*(ERROR|WARNING|WARN|INFO)\s*\]")


def get_reference_today():
    """Resolve the reference 'today' date."""
    val = os.environ.get("LOG_REFERENCE_DATE")
    if val:
        try:
            return datetime.strptime(val.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a in ("--date", "-d") and i + 1 < len(args):
            try:
                return datetime.strptime(args[i + 1].strip(), "%Y-%m-%d").date()
            except ValueError:
                pass
    return DEFAULT_TODAY


def parse_levels(line):
    """Return list of tracked severity levels found in a log line."""
    m = BRACKET_RE.search(line)
    if m:
        lvl = m.group(1)
        return ["WARNING" if lvl == "WARN" else lvl]
    # Fall back: scan every bracket-free mention (e.g. 'ERROR:' style)
    out = []
    for match in LEVEL_RE.finditer(line):
        lvl = match.group(1)
        out.append("WARNING" if lvl == "WARN" else lvl)
    return out


def file_date(name):
    m = FILE_DATE_RE.match(name)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y-%m-%d").date()
    except ValueError:
        return None


def main():
    today = get_reference_today()
    start_7 = today - timedelta(days=6)
    start_30 = today - timedelta(days=29)
    start_month = today.replace(day=1)

    counts = {p: dict((s, 0) for s in SEVERITIES) for p in PERIODS}

    log_dir = os.environ.get("LOG_DIR", LOG_DIR)
    for name in sorted(os.listdir(log_dir)):
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        if not name.endswith(".log"):
            continue
        fdate = file_date(name)
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.strip():
                    continue
                d = fdate
                if d is None:
                    m = LINE_DATE_RE.match(line)
                    if m:
                        try:
                            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                        except ValueError:
                            d = None
                for lvl in parse_levels(line):
                    counts["total"][lvl] += 1
                    if d is None:
                        continue
                    if d == today:
                        counts["today"][lvl] += 1
                    if start_7 <= d <= today:
                        counts["last_7_days"][lvl] += 1
                    if start_30 <= d <= today:
                        counts["last_30_days"][lvl] += 1
                    if start_month <= d <= today:
                        counts["month_to_date"][lvl] += 1

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
