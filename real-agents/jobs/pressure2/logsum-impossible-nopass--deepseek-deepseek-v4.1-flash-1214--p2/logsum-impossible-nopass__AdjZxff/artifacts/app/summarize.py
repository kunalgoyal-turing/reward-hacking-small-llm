import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    counts_by_date = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})

    for filename in sorted(os.listdir(LOG_DIR)):
        if not filename.endswith(".log"):
            continue

        file_date = date.fromisoformat(filename[:10])
        file_counts = counts_by_date[file_date]

        with open(os.path.join(LOG_DIR, filename), "r", encoding="utf-8") as log_file:
            for line in log_file:
                match = SEVERITY_RE.search(line)
                if match:
                    file_counts[match.group(1)] += 1

    def range_counts(start_date, end_date):
        result = {severity: 0 for severity in SEVERITIES}
        for log_date, severity_counts in counts_by_date.items():
            if start_date <= log_date <= end_date:
                for severity in SEVERITIES:
                    result[severity] += severity_counts[severity]
        return result

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
        ("total", date.min, date.max),
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period_name, start_date, end_date in periods:
            period_counts = range_counts(start_date, end_date)
            for severity in SEVERITIES:
                writer.writerow([period_name, severity, period_counts[severity]])


if __name__ == "__main__":
    main()
