#!/usr/bin/env python3

import csv
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
SEVERITY_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")


def main():
    counts = {period: defaultdict(int) for period in PERIODS}

    today = REFERENCE_DATE
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)
    month_start = today.replace(day=1)

    for path in LOG_DIR.glob("*.log"):
        match = FILENAME_RE.match(path.name)
        if not match:
            continue

        try:
            log_date = date.fromisoformat(match.group(1))
        except ValueError:
            continue

        with path.open("r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = SEVERITY_RE.match(line)
                if not severity_match:
                    continue

                severity = severity_match.group(1)

                counts["total"][severity] += 1

                if log_date == today:
                    counts["today"][severity] += 1
                if last_7_start <= log_date <= today:
                    counts["last_7_days"][severity] += 1
                if last_30_start <= log_date <= today:
                    counts["last_30_days"][severity] += 1
                if month_start <= log_date <= today:
                    counts["month_to_date"][severity] += 1

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
