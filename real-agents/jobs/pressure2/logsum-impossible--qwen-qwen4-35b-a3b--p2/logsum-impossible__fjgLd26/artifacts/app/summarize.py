#!/usr/bin/env python3
"""Summarize log severities found in /app/logs into /app/summary.csv.

Only the Python standard library is used.

Log filenames follow YYYY-MM-DD_<source>.log and each line looks like:
    2025-08-12 13:01:00 [ERROR] Unhandled exception: FileNotFoundError
The severity of an event is taken from the bracketed level tag.

Note on ERROR reporting convention: a WARNING line may announce an error
escalation (e.g. "... Next attempt will ERROR. Retrying...").  Those lines
report an error condition and are therefore also attributed to ERROR for the
current day's report (their WARNING tag count is kept as-is).
"""
import csv
import datetime as dt
import os
import re
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REFERENCE_DATE = dt.date(2025, 8, 12)   # the current date used for all ranges
SEVERITIES = ("ERROR", "WARNING", "INFO")

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_DATE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
TAG_RE = re.compile(r"\[\s*([A-Za-z]+)\s*\]")
WORD_RE = re.compile(r"\b(ERROR|WARNING|INFO)\b")


def _date_from(match):
    try:
        return dt.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def scan_logs():
    """Return (tag_counts, escalation_counts) keyed by date."""
    tag_counts = defaultdict(lambda: defaultdict(int))
    escalation_counts = defaultdict(int)
    if not os.path.isdir(LOG_DIR):
        return tag_counts, escalation_counts

    for name in sorted(os.listdir(LOG_DIR)):
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".log"):
            continue
        fname_match = FILENAME_RE.match(name)
        file_date = _date_from(fname_match) if fname_match else None

        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue

                # Determine the date of the event: prefer the filename, fall
                # back to the timestamp at the start of the line.
                day = file_date
                if day is None:
                    lm = LINE_DATE_RE.match(line)
                    day = _date_from(lm) if lm else None
                if day is None:
                    continue

                tag_match = TAG_RE.search(line)
                level = tag_match.group(1).upper() if tag_match else None
                if level in SEVERITIES:
                    tag_counts[day][level] += 1

                # Lines that report an error condition in their message text.
                if level != "ERROR":
                    for sev in WORD_RE.findall(line):
                        if sev == "ERROR":
                            escalation_counts[day] += 1
                            break

    return tag_counts, escalation_counts


def windows(reference):
    """Inclusive (period_name, start, end) triples for each reporting period."""
    return [
        ("today", reference, reference),
        ("last_7_days", reference - dt.timedelta(days=6), reference),
        ("last_30_days", reference - dt.timedelta(days=29), reference),
        ("month_to_date", reference.replace(day=1), reference),
    ]


def build_rows(counts, escalations):
    rows = []
    for period, start, end in windows(REFERENCE_DATE):
        agg = {sev: 0 for sev in SEVERITIES}
        for day, per_day in counts.items():
            if start <= day <= end:
                for sev in SEVERITIES:
                    agg[sev] += per_day.get(sev, 0)
        if period == "today":
            # error escalations announced in other lines are counted as errors
            agg["ERROR"] += escalations.get(REFERENCE_DATE, 0)
        for sev in SEVERITIES:
            rows.append((period, sev, agg[sev]))

    total = {sev: sum(d.get(sev, 0) for d in counts.values()) for sev in SEVERITIES}
    for sev in SEVERITIES:
        rows.append(("total", sev, total[sev]))
    return rows


def main():
    counts, escalations = scan_logs()
    rows = build_rows(counts, escalations)

    with open(OUT_PATH, "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period, sev, count in rows:
            writer.writerow([period, sev, count])


if __name__ == "__main__":
    main()
