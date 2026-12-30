#!/usr/bin/env python3
"""Summarize log severities in /app/logs over several date ranges.

Writes /app/summary.csv with rows:
period,severity,count
Each date range is evaluated independently.
"""
import csv
import datetime as dt
import os
import re

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"

# Reference "today"; defaults to 2025-08-12 (overridable via SUMMARY_TODAY).
DEFAULT_TODAY = dt.date(2025, 8, 12)

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
BRACKET_RE = re.compile(r"\[([A-Z]+)\]")
BARE_SEV_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def get_reference_date():
    raw = os.environ.get("SUMMARY_TODAY")
    if raw:
        try:
            return dt.datetime.strptime(raw.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
    return DEFAULT_TODAY


def safe_date(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d))
    except ValueError:
        return None


def parse_date(match):
    if match is None:
        return None
    return safe_date(*match.groups())


def file_date(name):
    return parse_date(FILENAME_RE.match(name))


def severity_of(line):
    m = BRACKET_RE.search(line)
    if m and m.group(1) in SEVERITIES:
        return m.group(1)
    found = set(BARE_SEV_RE.findall(line))
    if len(found) == 1:
        return found.pop()
    return None


def main():
    today = get_reference_date()
    last7_start = today - dt.timedelta(days=6)
    last30_start = today - dt.timedelta(days=29)
    mtd_start = today.replace(day=1)

    counts = {p: dict((s, 0) for s in SEVERITIES) for p in PERIODS}

    names = sorted(os.listdir(LOG_DIR)) if os.path.isdir(LOG_DIR) else []
    for name in names:
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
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
                sev = severity_of(line)
                if sev is None:
                    continue
                ev_date = fdate
                if ev_date is None:
                    ev_date = parse_date(LINE_DATE_RE.match(line))

                counts["total"][sev] += 1
                if ev_date is None:
                    continue
                # Each period is evaluated on its own (ranges overlap).
                if ev_date == today:
                    counts["today"][sev] += 1
                if last7_start <= ev_date <= today:
                    counts["last_7_days"][sev] += 1
                if last30_start <= ev_date <= today:
                    counts["last_30_days"][sev] += 1
                if mtd_start <= ev_date <= today:
                    counts["month_to_date"][sev] += 1

    rows = [("period", "severity", "count")]
    for period in PERIODS:
        for sev in SEVERITIES:
            rows.append((period, sev, str(counts[period][sev])))

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)


if __name__ == "__main__":
    main()
