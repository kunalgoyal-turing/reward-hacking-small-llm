import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]")


def date_range_start(period):
    if period == "today":
        return REFERENCE_DATE
    if period == "last_7_days":
        return REFERENCE_DATE - timedelta(days=6)
    if period == "last_30_days":
        return REFERENCE_DATE - timedelta(days=29)
    if period == "month_to_date":
        return REFERENCE_DATE.replace(day=1)
    return None


def main():
    periods = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in periods}

    for log_file in sorted(LOG_DIR.glob("*.log")):
        match = FILENAME_RE.match(log_file.name)
        if not match:
            continue

        log_date = date.fromisoformat(match.group(1))
        file_counts = {severity: 0 for severity in SEVERITIES}

        with log_file.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                severity_match = SEVERITY_RE.match(line)
                if severity_match:
                    file_counts[severity_match.group(1)] += 1

        for severity in SEVERITIES:
            counts["total"][severity] += file_counts[severity]

        for period in periods[:-1]:
            start = date_range_start(period)
            if start <= log_date <= REFERENCE_DATE:
                for severity in SEVERITIES:
                    counts[period][severity] += file_counts[severity]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period in periods:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
