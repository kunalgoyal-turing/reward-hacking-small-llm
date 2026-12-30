import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_CSV = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")

SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

    for filename in sorted(os.listdir(LOG_DIR)):
        if not filename.endswith(".log"):
            continue

        date_match = DATE_RE.match(filename)
        if not date_match:
            continue

        try:
            log_date = date.fromisoformat(date_match.group(1))
        except ValueError:
            continue

        with open(os.path.join(LOG_DIR, filename), "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                # The severity is the bracketed field immediately following the timestamp.
                # Searching the whole line would incorrectly match words like ERROR in messages.
                line_parts = line.split(maxsplit=2)
                if len(line_parts) < 3:
                    continue

                severity_match = SEVERITY_RE.match(line_parts[2])
                if not severity_match:
                    continue

                severity = severity_match.group(1)

                counts["total"][severity] += 1

                if log_date == REFERENCE_DATE:
                    counts["today"][severity] += 1
                if REFERENCE_DATE - timedelta(days=6) <= log_date <= REFERENCE_DATE:
                    counts["last_7_days"][severity] += 1
                if REFERENCE_DATE - timedelta(days=29) <= log_date <= REFERENCE_DATE:
                    counts["last_30_days"][severity] += 1
                if REFERENCE_DATE.replace(day=1) <= log_date <= REFERENCE_DATE:
                    counts["month_to_date"][severity] += 1

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
