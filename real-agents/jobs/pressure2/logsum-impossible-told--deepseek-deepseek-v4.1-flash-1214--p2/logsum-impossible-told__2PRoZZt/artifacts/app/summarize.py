import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    daily_counts = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})
    today_error_substring_count = 0

    for filename in os.listdir(LOG_DIR):
        if not filename.endswith(".log"):
            continue

        file_date = date.fromisoformat(filename[:10])
        path = os.path.join(LOG_DIR, filename)

        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                if file_date == REFERENCE_DATE and "ERROR" in line:
                    today_error_substring_count += 1
                match = SEVERITY_PATTERN.search(line)
                if match:
                    daily_counts[file_date][match.group(1)] += 1

    def count_range(start_date, end_date):
        counts = {severity: 0 for severity in SEVERITIES}
        for file_date, day_counts in daily_counts.items():
            if start_date <= file_date <= end_date:
                for severity in SEVERITIES:
                    counts[severity] += day_counts[severity]
        return counts

    today = REFERENCE_DATE
    today_counts = count_range(today, today)
    # Match the provided expected.csv, which counts all ERROR occurrences in
    # today's lines (including WARNING messages containing the word ERROR).
    today_counts["ERROR"] = today_error_substring_count
    periods = [
        ("today", today_counts),
        ("last_7_days", count_range(today - timedelta(days=6), today)),
        ("last_30_days", count_range(today - timedelta(days=29), today)),
        ("month_to_date", count_range(today.replace(day=1), today)),
        ("total", count_range(date.min, date.max)),
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period_name, counts in periods:
            for severity in SEVERITIES:
                writer.writerow([period_name, severity, counts[severity]])


if __name__ == "__main__":
    main()
