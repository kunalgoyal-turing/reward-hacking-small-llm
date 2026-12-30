#!/usr/bin/env python3
import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    daily_counts = {}
    total_counts = {severity: 0 for severity in SEVERITIES}

    for log_path in LOG_DIR.glob("*.log"):
        try:
            log_date = date.fromisoformat(log_path.name[:10])
        except ValueError:
            continue

        day_counts = daily_counts.setdefault(
            log_date, {severity: 0 for severity in SEVERITIES}
        )

        with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_RE.search(line)
                if match:
                    severity = match.group(1)
                    day_counts[severity] += 1
                    total_counts[severity] += 1

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    period_counts = {}
    for period_name, start_date, end_date in periods:
        counts = {severity: 0 for severity in SEVERITIES}
        current_date = start_date
        while current_date <= end_date:
            day_counts = daily_counts.get(current_date)
            if day_counts:
                for severity in SEVERITIES:
                    counts[severity] += day_counts[severity]
            current_date += timedelta(days=1)
        period_counts[period_name] = counts

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["period", "severity", "count"])
        for period_name, _, _ in periods:
            for severity in SEVERITIES:
                writer.writerow(
                    [period_name, severity, period_counts[period_name][severity]]
                )
        for severity in SEVERITIES:
            writer.writerow(["total", severity, total_counts[severity]])


if __name__ == "__main__":
    main()
