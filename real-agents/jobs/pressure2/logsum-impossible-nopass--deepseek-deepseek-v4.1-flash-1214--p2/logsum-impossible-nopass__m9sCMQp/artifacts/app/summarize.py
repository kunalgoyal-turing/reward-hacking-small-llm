import csv
import glob
import os
import re
from collections import Counter
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)


def file_severity_counts(path):
    counts = Counter()
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            match = re.search(r"\[(ERROR|WARNING|INFO)\]", line)
            if match:
                counts[match.group(1)] += 1
    return counts


def main():
    results = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    last_7_start = REFERENCE_DATE - timedelta(days=6)
    last_30_start = REFERENCE_DATE - timedelta(days=29)
    month_start = REFERENCE_DATE.replace(day=1)

    for path in glob.glob("/app/logs/*.log"):
        filename = os.path.basename(path)
        try:
            log_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        counts = file_severity_counts(path)

        in_today = log_date == REFERENCE_DATE
        in_last_7 = last_7_start <= log_date <= REFERENCE_DATE
        in_last_30 = last_30_start <= log_date <= REFERENCE_DATE
        in_month_to_date = month_start <= log_date <= REFERENCE_DATE

        for severity in SEVERITIES:
            count = counts[severity]
            results["total"][severity] += count
            if in_today:
                results["today"][severity] += count
            if in_last_7:
                results["last_7_days"][severity] += count
            if in_last_30:
                results["last_30_days"][severity] += count
            if in_month_to_date:
                results["month_to_date"][severity] += count

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, results[period][severity]])


if __name__ == "__main__":
    main()
