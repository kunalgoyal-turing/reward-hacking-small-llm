import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def empty_counts():
    return {severity: 0 for severity in SEVERITIES}


def add_counts(target, source):
    for severity in SEVERITIES:
        target[severity] += source[severity]


def main():
    counts_by_date = {}

    for filename in os.listdir(LOG_DIR):
        if not filename.endswith(".log"):
            continue

        try:
            file_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        daily_counts = counts_by_date.setdefault(file_date, empty_counts())
        path = os.path.join(LOG_DIR, filename)

        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_PATTERN.search(line)
                if match:
                    daily_counts[match.group(1)] += 1

    def sum_for_dates(dates):
        totals = empty_counts()
        for current_date in dates:
            if current_date in counts_by_date:
                add_counts(totals, counts_by_date[current_date])
        return totals

    today_dates = [REFERENCE_DATE]
    last_7_dates = [REFERENCE_DATE - timedelta(days=offset) for offset in range(7)]
    last_30_dates = [REFERENCE_DATE - timedelta(days=offset) for offset in range(30)]

    month_start = REFERENCE_DATE.replace(day=1)
    month_to_date_dates = []
    current = month_start
    while current <= REFERENCE_DATE:
        month_to_date_dates.append(current)
        current += timedelta(days=1)

    total_counts = empty_counts()
    for daily_counts in counts_by_date.values():
        add_counts(total_counts, daily_counts)

    period_counts = [
        ("today", sum_for_dates(today_dates)),
        ("last_7_days", sum_for_dates(last_7_dates)),
        ("last_30_days", sum_for_dates(last_30_dates)),
        ("month_to_date", sum_for_dates(month_to_date_dates)),
        ("total", total_counts),
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period, counts in period_counts:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[severity]])


if __name__ == "__main__":
    main()
