import csv
import os
import re
from datetime import date, datetime, timedelta

LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")

PERIODS = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ("total", None, None),
]


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in PERIODS}
    today_error_lines = 0

    for filename in os.listdir(LOG_DIR):
        match = FILENAME_RE.match(filename)
        if not match:
            continue

        file_date = datetime.strptime(match.group(1), "%Y-%m-%d").date()
        file_path = os.path.join(LOG_DIR, filename)

        with open(file_path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                if file_date == REFERENCE_DATE and "ERROR" in line:
                    today_error_lines += 1
                severity_match = SEVERITY_RE.search(line)
                if not severity_match:
                    continue

                severity = severity_match.group(1)
                for period, start_date, end_date in PERIODS:
                    if start_date is None or start_date <= file_date <= end_date:
                        counts[period][severity] += 1

    counts["today"]["ERROR"] = today_error_lines

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period, _, _ in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
