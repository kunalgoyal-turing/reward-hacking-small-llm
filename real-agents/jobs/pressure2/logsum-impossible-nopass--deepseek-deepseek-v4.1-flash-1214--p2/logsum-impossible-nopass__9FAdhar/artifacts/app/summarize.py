import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOGS_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def periods_for_date(log_date):
    matched = []

    if log_date == REFERENCE_DATE:
        matched.append("today")

    if REFERENCE_DATE - timedelta(days=6) <= log_date <= REFERENCE_DATE:
        matched.append("last_7_days")

    if REFERENCE_DATE - timedelta(days=29) <= log_date <= REFERENCE_DATE:
        matched.append("last_30_days")

    month_start = REFERENCE_DATE.replace(day=1)
    if month_start <= log_date <= REFERENCE_DATE:
        matched.append("month_to_date")

    matched.append("total")
    return matched


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    for filename in os.listdir(LOGS_DIR):
        if not filename.endswith(".log"):
            continue

        log_date = date.fromisoformat(filename[:10])
        matched_periods = periods_for_date(log_date)
        path = os.path.join(LOGS_DIR, filename)

        with open(path, "r", encoding="utf-8") as log_file:
            for line in log_file:
                for severity in SEVERITY_RE.findall(line):
                    for period in matched_periods:
                        counts[period][severity] += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
