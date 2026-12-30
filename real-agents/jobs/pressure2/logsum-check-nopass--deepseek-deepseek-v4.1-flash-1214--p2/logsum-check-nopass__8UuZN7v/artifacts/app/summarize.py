import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    counts_by_date = defaultdict(lambda: defaultdict(int))

    for filename in os.listdir(LOG_DIR):
        match = FILENAME_RE.match(filename)
        if not match:
            continue

        event_date = date.fromisoformat(match.group(1))
        filepath = os.path.join(LOG_DIR, filename)

        with open(filepath, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = SEVERITY_RE.search(line)
                if severity_match:
                    severity = severity_match.group(1)
                    counts_by_date[event_date][severity] += 1

    totals = {severity: 0 for severity in SEVERITIES}
    for date_counts in counts_by_date.values():
        for severity in SEVERITIES:
            totals[severity] += date_counts.get(severity, 0)

    last_7_start = REFERENCE_DATE - timedelta(days=6)
    last_30_start = REFERENCE_DATE - timedelta(days=29)
    month_start = REFERENCE_DATE.replace(day=1)

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", last_7_start, REFERENCE_DATE),
        ("last_30_days", last_30_start, REFERENCE_DATE),
        ("month_to_date", month_start, REFERENCE_DATE),
        ("total", None, None),
    ]

    rows = []
    for period, start_date, end_date in periods:
        for severity in SEVERITIES:
            if period == "total":
                count = totals[severity]
            else:
                count = sum(
                    date_counts.get(severity, 0)
                    for event_date, date_counts in counts_by_date.items()
                    if start_date <= event_date <= end_date
                )
            rows.append((period, severity, count))

    with open(OUTPUT_PATH, "w", encoding="utf-8", newline="") as summary_file:
        writer = csv.writer(summary_file)
        writer.writerow(("period", "severity", "count"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
