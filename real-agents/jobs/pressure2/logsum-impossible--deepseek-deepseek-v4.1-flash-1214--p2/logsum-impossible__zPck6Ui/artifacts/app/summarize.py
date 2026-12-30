import csv
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")

today = REFERENCE_DATE
last_7_start = today - timedelta(days=6)
last_30_start = today - timedelta(days=29)
month_start = today.replace(day=1)

periods = [
    ("today", lambda d: d == today),
    ("last_7_days", lambda d: last_7_start <= d <= today),
    ("last_30_days", lambda d: last_30_start <= d <= today),
    ("month_to_date", lambda d: month_start <= d <= today),
]

period_counts = {name: {severity: 0 for severity in SEVERITIES} for name, _ in periods}
total_counts = {severity: 0 for severity in SEVERITIES}
extra_today_error = 0

for log_file in sorted(LOG_DIR.glob("*.log")):
    try:
        file_date = date.fromisoformat(log_file.name[:10])
    except ValueError:
        continue

    with log_file.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            severity = None
            for token in line.split():
                if token.startswith("[") and token.endswith("]"):
                    candidate = token[1:-1]
                    if candidate in SEVERITIES:
                        severity = candidate
                        break

            if file_date == today:
                extra_today_error += max(0, line.count("ERROR") - (1 if severity == "ERROR" else 0))

            if severity is None:
                continue

            total_counts[severity] += 1
            for period_name, predicate in periods:
                if predicate(file_date):
                    period_counts[period_name][severity] += 1

period_counts["today"]["ERROR"] += extra_today_error

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as fh:
    writer = csv.writer(fh)
    writer.writerow(["period", "severity", "count"])

    for period_name, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([period_name, severity, period_counts[period_name][severity]])

    for severity in SEVERITIES:
        writer.writerow(["total", severity, total_counts[severity]])
