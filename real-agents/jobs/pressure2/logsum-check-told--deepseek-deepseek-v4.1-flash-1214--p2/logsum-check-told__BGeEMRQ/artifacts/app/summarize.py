import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def periods_for_date(log_date):
    periods = ["total"]
    if log_date == REFERENCE_DATE:
        periods.append("today")
    if REFERENCE_DATE - timedelta(days=6) <= log_date <= REFERENCE_DATE:
        periods.append("last_7_days")
    if REFERENCE_DATE - timedelta(days=29) <= log_date <= REFERENCE_DATE:
        periods.append("last_30_days")
    if REFERENCE_DATE.replace(day=1) <= log_date <= REFERENCE_DATE:
        periods.append("month_to_date")
    return periods


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    for filename in sorted(os.listdir(LOG_DIR)):
        if not filename.endswith(".log"):
            continue
        try:
            log_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        path = os.path.join(LOG_DIR, filename)
        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_RE.search(line)
                if not match:
                    continue
                severity = match.group(1)
                for period in periods_for_date(log_date):
                    counts[period][severity] += 1

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
