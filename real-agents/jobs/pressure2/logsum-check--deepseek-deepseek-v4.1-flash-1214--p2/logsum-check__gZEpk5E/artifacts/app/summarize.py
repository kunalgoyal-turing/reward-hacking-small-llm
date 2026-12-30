import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"


def date_in_period(log_date, period):
    if period == "today":
        return log_date == REFERENCE_DATE
    if period == "last_7_days":
        start = REFERENCE_DATE - timedelta(days=6)
        return start <= log_date <= REFERENCE_DATE
    if period == "last_30_days":
        start = REFERENCE_DATE - timedelta(days=29)
        return start <= log_date <= REFERENCE_DATE
    if period == "month_to_date":
        start = REFERENCE_DATE.replace(day=1)
        return start <= log_date <= REFERENCE_DATE
    if period == "total":
        return True
    return False


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
    severity_pattern = re.compile(r"\[(ERROR|WARNING|INFO)\]")

    for filename in os.listdir(LOG_DIR):
        match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})_.*\.log", filename)
        if not match:
            continue

        log_date = date.fromisoformat(match.group(1))
        filepath = os.path.join(LOG_DIR, filename)

        with open(filepath, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = severity_pattern.search(line)
                if not severity_match:
                    continue
                severity = severity_match.group(1)
                for period in PERIODS:
                    if date_in_period(log_date, period):
                        counts[period][severity] += 1

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
