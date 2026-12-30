import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")


def period_bounds():
    return {
        "today": (REFERENCE_DATE, REFERENCE_DATE),
        "last_7_days": (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        "last_30_days": (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        "month_to_date": (REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    }


def main():
    bounds = period_bounds()
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
    severity_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

    for path in sorted(glob.glob("/app/logs/*.log")):
        filename = os.path.basename(path)
        try:
            file_date = date.fromisoformat(filename.split("_", 1)[0])
        except ValueError:
            continue

        file_counts = {severity: 0 for severity in SEVERITIES}
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                for severity in severity_re.findall(line):
                    file_counts[severity] += 1

        for severity in SEVERITIES:
            counts["total"][severity] += file_counts[severity]

        for period, (start, end) in bounds.items():
            if start <= file_date <= end:
                for severity in SEVERITIES:
                    counts[period][severity] += file_counts[severity]

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
