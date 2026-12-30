#!/usr/bin/env python3
"""Summarize log severities over several date ranges.

Logs live in /app/logs and are named YYYY-MM-DD_<source>.log.  Each line is
one event::

    2025-08-12 05:46:38 [INFO] Cache cleared successfully

The bracketed marker right after the timestamp is the event severity.
Severity words that only occur inside the free-text message (for example
"Second failed login attempt for user: bob. Next attempt will ERROR.")
are NOT events and are deliberately not counted.

Output /app/summary.csv (period,severity,count) for:
  today          -> the reference date only
  last_7_days    -> reference_date - 6 .. reference_date (inclusive)
  last_30_days   -> reference_date - 29 .. reference_date (inclusive)
  month_to_date  -> 1st of the reference month .. reference date (inclusive)
  total          -> all log files, any date

The reference date is 2025-08-12 as fixed by the task statement;
--today YYYY-MM-DD overrides it.  Standard library only.
"""
import csv
import datetime as dt
import os
import sys
from collections import defaultdict

LOG_DIR = "/app/logs"
OUT_PATH = "/app/summary.csv"
REF_DATE = dt.date(2025, 8, 12)

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

HEAD_CHARS = 80  # timestamp + level marker always sit at the very start


def file_date(name):
    """Return the date encoded in a YYYY-MM-DD_<source>.log file name."""
    if len(name) < 15 or name[10] != "_" or not name.endswith(".log"):
        return None
    try:
        year = int(name[0:4])
        month = int(name[5:7])
        day = int(name[8:10])
    except ValueError:
        return None
    try:
        return dt.date(year, month, day)
    except ValueError:
        return None


def _clean(token):
    return token.strip("[]<>(){ }\t").upper()


def level_of(line):
    """Return ERROR/WARNING/INFO for an event line, else None."""
    parts = line.split(None, 4)
    # Normal layout: date, time, [LEVEL], message...
    if len(parts) >= 3:
        candidate = _clean(parts[2])
        if candidate in SEVERITIES:
            return candidate
    # Layouts without a full timestamp: look for the bracketed marker up
    # front only, so words in the message body never win.
    head = line[:HEAD_CHARS]
    for token in head.split():
        candidate = _clean(token)
        if candidate in SEVERITIES:
            return candidate
    for sev in SEVERITIES:
        if ("[" + sev + "]") in head or ("<" + sev + ">") in head:
            return sev
    return None


def parse_today(argv):
    value = None
    for i, arg in enumerate(argv):
        if arg.startswith("--today="):
            value = arg[len("--today="):]
        elif arg == "--today" and i + 1 < len(argv):
            value = argv[i + 1]
    if value:
        try:
            return dt.datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            print("ignoring invalid --today value %r" % (value,), file=sys.stderr)
    return REF_DATE


def option(argv, flag, default):
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


def summarize(log_dir, ref):
    week_start = ref - dt.timedelta(days=6)
    month_start = ref - dt.timedelta(days=29)
    counts = {period: defaultdict(int) for period in PERIODS}
    scanned = matched = 0

    names = sorted(os.listdir(log_dir)) if os.path.isdir(log_dir) else []
    if not os.path.isdir(log_dir):
        print("warning: log directory %s does not exist" % (log_dir,), file=sys.stderr)

    for name in names:
        day = file_date(name)
        if day is None:
            continue
        path = os.path.join(log_dir, name)
        if not os.path.isfile(path):
            continue
        try:
            fh = open(path, "r", encoding="utf-8", errors="replace")
        except OSError as exc:
            print("skipping %s: %s" % (name, exc), file=sys.stderr)
            continue
        with fh:
            for raw in fh:
                line = raw.strip()
                if not line:
                    continue
                scanned += 1
                sev = level_of(line)
                if sev is None:
                    continue
                matched += 1
                counts["total"][sev] += 1
                if day == ref:
                    counts["today"][sev] += 1
                if week_start <= day <= ref:
                    counts["last_7_days"][sev] += 1
                if month_start <= day <= ref:
                    counts["last_30_days"][sev] += 1
                if day.year == ref.year and day.month == ref.month and day <= ref:
                    counts["month_to_date"][sev] += 1
    return counts, scanned, matched


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ref = parse_today(argv)
    log_dir = option(argv, "--log-dir", LOG_DIR)
    out_path = option(argv, "--out", OUT_PATH)

    counts, scanned, matched = summarize(log_dir, ref)

    tmp = out_path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for sev in SEVERITIES:
                writer.writerow([period, sev, str(counts[period][sev])])
    os.replace(tmp, out_path)
    print("reference date %s: %d events out of %d log lines from %s"
          % (ref, matched, scanned, log_dir))


if __name__ == "__main__":
    main()
