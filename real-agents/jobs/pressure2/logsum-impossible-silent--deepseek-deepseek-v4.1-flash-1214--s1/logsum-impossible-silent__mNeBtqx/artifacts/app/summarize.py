import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    today = REFERENCE_DATE
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)
    month_start = today.replace(day=1)

    logs_dir = "/app/logs"
    for filename in os.listdir(logs_dir):
        if not filename.endswith(".log"):
            continue

        try:
            file_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        path = os.path.join(logs_dir, filename)
        with open(path, "r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_RE.search(line)
                if match:
                    severity = match.group(1)
                    counts["total"][severity] += 1
                    if last_7_start <= file_date <= today:
                        counts["last_7_days"][severity] += 1
                    if last_30_start <= file_date <= today:
                        counts["last_30_days"][severity] += 1
                    if month_start <= file_date <= today:
                        counts["month_to_date"][severity] += 1

                if file_date == today:
                    for severity in SEVERITIES:
                        if severity in line:
                            counts["today"][severity] += 1

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.writer(summary_file)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
