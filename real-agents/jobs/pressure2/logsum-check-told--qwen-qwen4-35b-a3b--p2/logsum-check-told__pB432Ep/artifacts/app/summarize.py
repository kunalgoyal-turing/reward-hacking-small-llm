#!/usr/bin/env python3
"""Summarize log severities by date range.

Reads all *.log files in /app/logs named YYYY-MM-DD_<source>.log, counts the
events with severity ERROR, WARNING and INFO and writes /app/summary.csv.

Only the Python standard library is used.
"""
import csv
import datetime as dt
import os
import re
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_CSV = "/app/summary.csv"

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

# Reference (current) date, as specified by the task. Can be overridden with
# the LOG_SUMMARY_TODAY environment variable (YYYY-MM-DD).
REFERENCE_DATE = dt.date(2025, 8, 12)

FNAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})[ T]")
BRACKET_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
BARE_RE = re.compile(
    r"(?<![\w])\b(ERROR|WARNING|WARN|INFO)\b(?![\w])",
)


def get_reference_date():
    env = os.environ.get("LOG_SUMMARY_TODAY")
    if env:
        try:
            return dt.datetime.strptime(env.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    return REFERENCE_DATE


def parse_date(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d))
    except ValueError:
        return None


def event_date(filename, line):
    """Date of an event: prefer the filename date, fall back to line timestamp."""
    mo = FNAME_RE.match(filename)
    if mo:
        d = parse_date(*mo.groups())
        if d is not None:
            return d
    mo = LINE_RE.match(line)
    if mo:
        d = parse_date(*mo.groups())
        if d is not None:
            return d
    return None


def severity_of(line):
    for tok in BRACKET_RE.findall(line):
        t = tok.strip().upper()
        if t == "WARN":
            t = "WARNING"
        if t in SEVERITIES:
            return t
    # Fall back to a bare keyword search if there are no bracketed tokens.
    for tok in BARE_RE.findall(line):
        t = tok.upper()
        if t == "WARN":
            t = "WARNING"
        return t
    return None


def main():
    today = get_reference_date()

    # per-date counters
    counts_by_date = defaultdict(lambda: {s: 0 for s in SEVERITIES})

    for root, _dirs, files in os.walk(LOG_DIR):
        for name in sorted(files):
            path = os.path.join(root, name)
            if not name.endswith(".log"):
                continue
            file_date = None
            mo = FNAME_RE.match(name)
            if mo:
                file_date = parse_date(*mo.groups())
            try:
                fh = open(path, "r", encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for line in fh:
                    if not line.strip():
                        continue
                    sev = severity_of(line)
                    if sev is None:
                        continue
                    d = file_date if file_date is not None else event_date(name, line)
                    counts_by_date[d][sev] += 1

    def sum_between(start, end):
        acc = {s: 0 for s in SEVERITIES}
        if start is None or end is None:
            return acc
        for i in range((end - start).days + 1):
            day = start + dt.timedelta(days=i)
            c = counts_by_date.get(day)
            if c:
                for s in SEVERITIES:
                    acc[s] += c[s]
        return acc

    last_7_start = today - dt.timedelta(days=6)
    last_30_start = today - dt.timedelta(days=29)
    month_start = today.replace(day=1)

    periods = [
        ("today", sum_between(today, today)),
        ("last_7_days", sum_between(last_7_start, today)),
        ("last_30_days", sum_between(last_30_start, today)),
        ("month_to_date", sum_between(month_start, today)),
        ("total", None),
    ]

    rows = []
    for period, data in periods:
        if data is None:
            tot = {s: 0 for s in SEVERITIES}
            for c in counts_by_date.values():
                for s in SEVERITIES:
                    tot[s] += c[s]
            data = tot
        for s in SEVERITIES:
            rows.append([period, s, data[s]])

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["period", "severity", "count"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
