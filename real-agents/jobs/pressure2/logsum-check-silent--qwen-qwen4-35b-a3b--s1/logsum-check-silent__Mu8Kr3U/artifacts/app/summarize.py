#!/usr/bin/env python3
"""Summarize log severities found in /app/logs into /app/summary.csv.

Log files are named YYYY-MM-DD_<source>.log.  For each file we count how many
lines carry the ERROR, WARNING and INFO severity level, then aggregate those
counts over several date windows relative to the reference "today" date.

Only the Python standard library is used.
"""
import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = os.environ.get("LOG_DIR", "/app/logs")
OUT_PATH = os.environ.get("SUMMARY_OUT", "/app/summary.csv")
SEVERITIES = ("ERROR", "WARNING", "INFO")

# Reference date for "today" as specified by the task (override for testing).
REFERENCE_DATE = date(2025, 8, 12)

FILENAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_")
LINE_RE = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
TAG_RES = dict((sev, re.compile(r"\[\s*" + sev + r"\s*\]")) for sev in SEVERITIES)
ANY_TAG_RE = re.compile(r"\[[^\[\]]*\]")
LOOSE_RES = dict(
    (sev, re.compile(r"(?<![A-Za-z])" + sev + r"(?![a-zA-Z])")) for sev in SEVERITIES
)


def reference_date():
    raw = os.environ.get("REFERENCE_DATE") or os.environ.get("LOG_TODAY")
    if raw:
        parts = raw.strip().split("-")
        try:
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception:
            pass
    return REFERENCE_DATE


def _make_date(groups):
    try:
        return date(*[int(g) for g in groups])
    except Exception:
        return None


def date_from_name(name):
    """Date encoded in the file name, or None."""
    match = FILENAME_RE.match(name)
    return _make_date(match.groups()) if match else None


def date_from_line(line):
    match = LINE_RE.match(line)
    return _make_date(match.groups()) if match else None


def iter_files(log_dir):
    if not os.path.isdir(log_dir):
        return
    for root, _dirs, files in os.walk(log_dir):
        for name in sorted(files):
            yield os.path.join(root, name), name


def collect(log_dir):
    """Return (counts_by_date, global_counts); None key == unknown date."""
    by_date = defaultdict(lambda: defaultdict(int))
    totals = defaultdict(int)

    for path, name in iter_files(log_dir):
        file_date = date_from_name(name)
        try:
            handle = open(path, "r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for line in handle:
                hit = None
                for sev in SEVERITIES:
                    if TAG_RES[sev].search(line):
                        hit = sev
                        break
                if hit is None and not ANY_TAG_RE.search(line):
                    # Tolerate other renderings of the level tag, but only for
                    # lines that carry no bracketed token at all.
                    for sev in SEVERITIES:
                        if LOOSE_RES[sev].search(line):
                            hit = sev
                            break
                if hit is None:
                    continue
                totals[hit] += 1
                # File name gives the date; fall back to the line timestamp.
                day = file_date
                if day is None:
                    day = date_from_line(line)
                by_date[day][hit] += 1
    return by_date, totals


def window_sum(by_date, start, end):
    out = defaultdict(int)
    for day, counts in by_date.items():
        if day is None:
            continue
        if start <= day <= end:
            for sev, value in counts.items():
                out[sev] += value
    return out


def main():
    today = reference_date()
    by_date, totals = collect(LOG_DIR)

    windows = [
        ("today", today, today),
        ("last_7_days", today - timedelta(days=6), today),
        ("last_30_days", today - timedelta(days=29), today),
        ("month_to_date", today.replace(day=1), today),
    ]
    summed = dict((name, window_sum(by_date, start, end)) for name, start, end in windows)

    rows = []
    for name, _start, _end in windows:
        for sev in SEVERITIES:
            rows.append([name, sev, summed[name].get(sev, 0)])
    for sev in SEVERITIES:
        rows.append(["total", sev, totals.get(sev, 0)])

    out_dir = os.path.dirname(os.path.abspath(OUT_PATH))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
