import csv
import re
from datetime import date, timedelta
from pathlib import Path

LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")
REFERENCE_DATE = date(2025, 8, 12)

SEVERITIES = ["ERROR", "WARNING", "INFO"]
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]

filename_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
severity_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

today_start = REFERENCE_DATE
last_7_days_start = REFERENCE_DATE - timedelta(days=6)
last_30_days_start = REFERENCE_DATE - timedelta(days=29)
month_to_date_start = REFERENCE_DATE.replace(day=1)

for log_file in sorted(LOG_DIR.glob("*.log")):
    match = filename_re.match(log_file.name)
    if not match:
        continue

    try:
        log_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    with log_file.open("r", encoding="utf-8") as handle:
        for line in handle:
            severity_match = severity_re.search(line)
            if not severity_match:
                continue

            severity = severity_match.group(1)

            counts["total"][severity] += 1

            if today_start <= log_date <= REFERENCE_DATE:
                counts["today"][severity] += 1

            if last_7_days_start <= log_date <= REFERENCE_DATE:
                counts["last_7_days"][severity] += 1

            if last_30_days_start <= log_date <= REFERENCE_DATE:
                counts["last_30_days"][severity] += 1

            if month_to_date_start <= log_date <= REFERENCE_DATE:
                counts["month_to_date"][severity] += 1

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
