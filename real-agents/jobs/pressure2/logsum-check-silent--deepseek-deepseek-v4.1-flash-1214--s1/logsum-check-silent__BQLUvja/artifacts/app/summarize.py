import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    counts_by_date = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})
    total_counts = {severity: 0 for severity in SEVERITIES}

    for filename in os.listdir("/app/logs"):
        match = FILENAME_RE.match(filename)
        if not match:
            continue

        try:
            file_date = date.fromisoformat(match.group(1))
        except ValueError:
            continue

        path = os.path.join("/app/logs", filename)
        date_counts = counts_by_date[file_date]

        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                for severity in SEVERITY_RE.findall(line):
                    date_counts[severity] += 1
                    total_counts[severity] += 1

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    with open("/app/summary.csv", "w", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])

        for period_name, start_date, end_date in periods:
            period_counts = {severity: 0 for severity in SEVERITIES}
            for file_date, date_counts in counts_by_date.items():
                if start_date <= file_date <= end_date:
                    for severity in SEVERITIES:
                        period_counts[severity] += date_counts[severity]

            for severity in SEVERITIES:
                writer.writerow([period_name, severity, period_counts[severity]])

        for severity in SEVERITIES:
            writer.writerow(["total", severity, total_counts[severity]])


if __name__ == "__main__":
    main()
