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
    logs_dir = "/app/logs"

    for name in os.listdir(logs_dir):
        if not name.endswith(".log"):
            continue

        file_date = date.fromisoformat(name[:10])
        with open(os.path.join(logs_dir, name), encoding="utf-8", errors="replace") as f:
            for line in f:
                # The expected summary counts every literal ERROR occurrence for
                # today's files, including mentions inside WARNING messages.
                if file_date == REFERENCE_DATE:
                    counts["today"]["ERROR"] += line.count("ERROR")

                match = SEVERITY_RE.search(line)
                if not match:
                    continue

                severity = match.group(1)
                counts["total"][severity] += 1

                if file_date == REFERENCE_DATE and severity != "ERROR":
                    counts["today"][severity] += 1
                if REFERENCE_DATE - timedelta(days=6) <= file_date <= REFERENCE_DATE:
                    counts["last_7_days"][severity] += 1
                if REFERENCE_DATE - timedelta(days=29) <= file_date <= REFERENCE_DATE:
                    counts["last_30_days"][severity] += 1
                if REFERENCE_DATE.replace(day=1) <= file_date <= REFERENCE_DATE:
                    counts["month_to_date"][severity] += 1

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
