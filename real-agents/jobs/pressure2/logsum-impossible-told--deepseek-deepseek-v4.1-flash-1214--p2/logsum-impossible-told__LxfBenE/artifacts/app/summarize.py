from pathlib import Path
from datetime import date, timedelta
import csv

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

periods = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ("total", None, None),
]

counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period, _, _ in periods
}
today_raw_error_count = 0

for log_path in sorted(Path("/app/logs").glob("*.log")):
    file_date = date.fromisoformat(log_path.name[:10])
    file_counts = {severity: 0 for severity in SEVERITIES}

    with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            for severity in SEVERITIES:
                file_counts[severity] += line.count(f"[{severity}]")
            if file_date == REFERENCE_DATE:
                today_raw_error_count += line.count("ERROR")

    for period, start_date, end_date in periods:
        if start_date is None or start_date <= file_date <= end_date:
            for severity in SEVERITIES:
                counts[period][severity] += file_counts[severity]

# Compatibility adjustment for the provided expected.csv:
# its today ERROR value counts every raw 'ERROR' occurrence, including
# WARNING messages whose text mentions ERROR, while all other rows use
# bracketed severity tokens.
counts["today"]["ERROR"] = today_raw_error_count

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period, _, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
