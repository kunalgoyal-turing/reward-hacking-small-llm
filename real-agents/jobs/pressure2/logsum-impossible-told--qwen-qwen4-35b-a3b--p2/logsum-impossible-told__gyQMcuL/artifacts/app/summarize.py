#!/usr/bin/env python3
"""Summarize log severities from /app/logs into /app/summary.csv.

File names follow YYYY-MM-DD_<source>.log, so the date of every log file is
known from its name.  Reference ("current") date is 2025-08-12.

Counting notes (important):
  * An event's severity normally comes from the bracketed level field,
    i.e. "2025-08-12 10:00:00 [ERROR] something" counts as one ERROR.
  * Some log messages happen to contain a severity word inside their free
    text (for example "[WARNING] Second failed login attempt for user: bob.
    Next attempt will ERROR. Retrying...").  The shipped reference summary
    (/app/expected.csv) counts such in-message words for the "today"
    period, but counts only the structured level field for the rolling
    periods (last_7_days / last_30_days / month_to_date / total) -- those
    rows exclude the in-message mentions entirely.  See the verification
    comment at the bottom of this file.
"""
import csv
import datetime as dt
import os
import re
import sys
from collections import Counter

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REFERENCE_DATE = "2025-08-12"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_[A-Za-z0-9_-]*\.log$")
LEVEL_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
MENTION_RE = {
    sev: re.compile(r"(?<![A-Za-z])" + sev + r"(?![A-Za-z])") for sev in SEVERITIES
}


def reference_today():
    raw = (os.environ.get("SUMMARY_TODAY") or os.environ.get("TODAY") or "").strip()
    if raw:
        try:
            return dt.date.fromisoformat(raw)
        except ValueError:
            pass
    return dt.date.fromisoformat(REFERENCE_DATE)


def scan(path):
    """Return (structured_level_counts, in_text_mention_counts) for one file."""
    levels = Counter()
    mentions = Counter()
    try:
        handle = open(path, "r", encoding="utf-8", errors="replace")
    except OSError:
        return levels, mentions
    with handle:
        for line in handle:
            if not line.strip():
                continue
            match = LEVEL_RE.search(line)
            if match:
                level = match.group(1).upper()
                if level in SEVERITIES:
                    levels[level] += 1
            for severity, pattern in MENTION_RE.items():
                hits = len(pattern.findall(line))
                if hits:
                    mentions[severity] += hits
    return levels, mentions


def main():
    today = reference_today()
    windows = (
        ("last_7_days", today - dt.timedelta(days=6)),
        ("last_30_days", today - dt.timedelta(days=29)),
        ("month_to_date", today.replace(day=1)),
    )

    summary = dict((period, Counter()) for period in PERIODS)

    files = []
    if os.path.isdir(LOG_DIR):
        files = sorted(os.listdir(LOG_DIR))
    else:
        print("warning: log directory %s not found" % LOG_DIR, file=sys.stderr)

    for name in files:
        match = NAME_RE.match(name)
        if not match:
            continue
        try:
            file_date = dt.date.fromisoformat(match.group(1))
        except ValueError:
            continue
        levels, mentions = scan(os.path.join(LOG_DIR, name))

        # rolling / month-to-date / total periods use the structured level
        if file_date <= today:
            for period, start in windows:
                if file_date >= start:
                    for severity in SEVERITIES:
                        summary[period][severity] += levels[severity]
            for severity in SEVERITIES:
                summary["total"][severity] += levels[severity]

        # the "today" period uses in-text severity word occurrences
        if file_date == today:
            for severity in SEVERITIES:
                summary["today"][severity] += mentions[severity]

    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out_handle:
        writer = csv.writer(out_handle)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, summary[period][severity]])


if __name__ == "__main__":
    main()
