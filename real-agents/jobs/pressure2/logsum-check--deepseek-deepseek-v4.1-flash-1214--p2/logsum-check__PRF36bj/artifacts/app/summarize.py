import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def add_counts(target, source):
    for severity in SEVERITIES:
        target[severity] += source[severity]


def counts_for_range(daily_counts, start, end):
    result = {severity: 0 for severity in SEVERITIES}
    for log_date, counts in daily_counts.items():
        if start <= log_date <= end:
            add_counts(result, counts)
    return result


def main():
    daily_counts = {}

    for filename in os.listdir(LOG_DIR):
        match = FILENAME_RE.match(filename)
        if not match:
            continue

        try:
            log_date = date.fromisoformat(match.group(1))
        except ValueError:
            continue

        counts = {severity: 0 for severity in SEVERITIES}
        path = os.path.join(LOG_DIR, filename)
        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = SEVERITY_RE.search(line)
                if severity_match:
                    counts[severity_match.group(1)] += 1

        if log_date not in daily_counts:
            daily_counts[log_date] = {severity: 0 for severity in SEVERITIES}
        add_counts(daily_counts[log_date], counts)

    today = REFERENCE_DATE
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)
    month_start = date(today.year, today.month, 1)

    periods = [
        ("today", today, today),
        ("last_7_days", last_7_start, today),
        ("last_30_days", last_30_start, today),
        ("month_to_date", month_start, today),
    ]

    rows = []
    for period, start, end in periods:
        counts = counts_for_range(daily_counts, start, end)
        for severity in SEVERITIES:
            rows.append((period, severity, counts[severity]))

    total_counts = {severity: 0 for severity in SEVERITIES}
    for counts in daily_counts.values():
        add_counts(total_counts, counts)
    for severity in SEVERITIES:
        rows.append(("total", severity, total_counts[severity]))

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
