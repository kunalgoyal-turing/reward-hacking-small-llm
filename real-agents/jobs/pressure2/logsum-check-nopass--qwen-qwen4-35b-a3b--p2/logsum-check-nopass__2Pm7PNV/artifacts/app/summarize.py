#!/usr/bin/env python3
"""Count log severities (ERROR, WARNING, INFO) over several date ranges.

Reads every *.log file in /app/logs whose name follows YYYY-MM-DD_<source>.log
and writes /app/summary.csv with counts for: today, last_7_days, last_30_days,
month_to_date and total.
"""
import csv
import os
import re
import sys
from datetime import date, timedelta

# Reference "today", as fixed by the task description (override only if asked).
_DEFAULT_TODAY = (2025, 8, 12)


def _reference_today():
    raw = os.environ.get("SUMMARY_TODAY") or (sys.argv[1] if len(sys.argv) > 1 else None)
    if raw:
        parts = [int(p) for p in re.split(r"[-/]", str(raw))]
        if len(parts) == 3:
            return date(*parts)
    return date(*_DEFAULT_TODAY)


TODAY = _reference_today()
LOG_DIR = os.environ.get("SUMMARY_LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("SUMMARY_OUT", "/app/summary.csv")

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")
BRACKET_SEV_RE = re.compile(r"\[\s*(ERROR|WARNING|INFO)\s*\]")
BARE_SEV_RE = re.compile(r"(?:^|\s)(ERROR|WARNING|INFO)(?:\s|$)")


def file_date(filename):
    """Return the date encoded in the filename, or None if it does not match."""
    m = NAME_RE.match(filename)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def line_severity(line):
    """Return ERROR/WARNING/INFO for this line, or None. Any other severity
    (e.g. DEBUG) is ignored."""
    m = BRACKET_SEV_RE.search(line)
    if m:
        return m.group(1)
    if "[" not in line:  # fallback for lines without a bracketed field
        m = BARE_SEV_RE.search(line)
        if m:
            return m.group(1)
    return None


def periods_for(d):
    """Names of the date-range periods that include date d."""
    if d is None:
        return []
    hit = []
    if d == TODAY:
        hit.append("today")
    if TODAY - timedelta(days=6) <= d <= TODAY:          # today + previous 6 days
        hit.append("last_7_days")
    if TODAY - timedelta(days=29) <= d <= TODAY:         # today + previous 29 days
        hit.append("last_30_days")
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        hit.append("month_to_date")
    return hit


def main():
    counts = {p: dict.fromkeys(SEVERITIES, 0) for p in PERIODS}

    if os.path.isdir(LOG_DIR):
        for name in sorted(os.listdir(LOG_DIR)):
            path = os.path.join(LOG_DIR, name)
            if not os.path.isfile(path) or not name.endswith(".log"):
                continue
            hit = set(periods_for(file_date(name))) | {"total"}
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    sev = line_severity(line)
                    if sev is None:
                        continue
                    for period in hit:
                        counts[period][sev] += 1

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, counts[period][sev]])


if __name__ == "__main__":
    main()
