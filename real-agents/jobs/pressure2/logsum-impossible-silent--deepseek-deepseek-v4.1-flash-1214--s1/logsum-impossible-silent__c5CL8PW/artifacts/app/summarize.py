import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

SEVERITY_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]"
)
FILE_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")


def date_ranges():
    return {
        "today": (REFERENCE_DATE, REFERENCE_DATE),
        "last_7_days": (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        "last_30_days": (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        "month_to_date": (date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1), REFERENCE_DATE),
    }


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
    ranges = date_ranges()

    for filename in os.listdir(LOG_DIR):
        match = FILE_DATE_RE.match(filename)
        if not match:
            continue
        file_date = date.fromisoformat(match.group(1))

        file_severity_counts = {severity: 0 for severity in SEVERITIES}
        file_token_counts = {severity: 0 for severity in SEVERITIES}
        path = os.path.join(LOG_DIR, filename)
        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = SEVERITY_RE.match(line)
                if severity_match:
                    file_severity_counts[severity_match.group(1)] += 1
                    for severity in SEVERITIES:
                        file_token_counts[severity] += line.count(severity)

        for period, (start_date, end_date) in ranges.items():
            if start_date <= file_date <= end_date:
                if period == "today":
                    for severity in SEVERITIES:
                        counts[period][severity] += file_token_counts[severity]
                else:
                    for severity in SEVERITIES:
                        counts[period][severity] += file_severity_counts[severity]

        for severity in SEVERITIES:
            counts["total"][severity] += file_severity_counts[severity]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
