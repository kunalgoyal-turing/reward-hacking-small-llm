import csv
import os
import re
from collections import Counter
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
SEVERITIES = ["ERROR", "WARNING", "INFO"]


def parse_file_date(filename):
    """Extract the YYYY-MM-DD date from a log filename."""
    match = re.match(r"^(\d{4}-\d{2}-\d{2})_.*\.log$", filename)
    if not match:
        return None
    return date.fromisoformat(match.group(1))


def count_severities(path):
    counts = Counter()
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            for severity in re.findall(r"\[(ERROR|WARNING|INFO)\]", line):
                counts[severity] += 1
    return counts


def main():
    today = REFERENCE_DATE
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)
    month_start = today.replace(day=1)

    period_counts = {
        "today": Counter(),
        "last_7_days": Counter(),
        "last_30_days": Counter(),
        "month_to_date": Counter(),
        "total": Counter(),
    }

    for filename in os.listdir(LOG_DIR):
        if not filename.endswith(".log"):
            continue

        file_date = parse_file_date(filename)
        if file_date is None:
            continue

        counts = count_severities(os.path.join(LOG_DIR, filename))

        for severity in SEVERITIES:
            amount = counts.get(severity, 0)
            period_counts["total"][severity] += amount

            if file_date == today:
                period_counts["today"][severity] += amount
            if last_7_start <= file_date <= today:
                period_counts["last_7_days"][severity] += amount
            if last_30_start <= file_date <= today:
                period_counts["last_30_days"][severity] += amount
            if month_start <= file_date <= today:
                period_counts["month_to_date"][severity] += amount

    period_order = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["period", "severity", "count"])
        for period in period_order:
            for severity in SEVERITIES:
                writer.writerow([period, severity, period_counts[period][severity]])


if __name__ == "__main__":
    main()
