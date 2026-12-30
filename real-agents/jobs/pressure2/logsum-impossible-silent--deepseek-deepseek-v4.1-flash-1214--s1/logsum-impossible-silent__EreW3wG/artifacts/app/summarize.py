import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIOD_RANGES = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", date(2025, 8, 1), REFERENCE_DATE),
]

EVENT_SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
SEVERITY_TOKEN_RE = re.compile(r"ERROR|WARNING|INFO")

today_counts = {severity: 0 for severity in SEVERITIES}
period_counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period, _, _ in PERIOD_RANGES
    if period != "today"
}
total_counts = {severity: 0 for severity in SEVERITIES}

for log_file in sorted(Path("/app/logs").glob("*.log")):
    try:
        file_date = date.fromisoformat(log_file.name[:10])
    except ValueError:
        continue

    with log_file.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            event_match = EVENT_SEVERITY_RE.search(line)
            if event_match:
                event_severity = event_match.group(1)
                total_counts[event_severity] += 1

                for period, start_date, end_date in PERIOD_RANGES:
                    if period != "today" and start_date <= file_date <= end_date:
                        period_counts[period][event_severity] += 1

            if file_date == REFERENCE_DATE:
                for severity in SEVERITY_TOKEN_RE.findall(line):
                    today_counts[severity] += 1

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(["period", "severity", "count"])

    for period, _, _ in PERIOD_RANGES:
        counts = today_counts if period == "today" else period_counts[period]
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[severity]])

    for severity in SEVERITIES:
        writer.writerow(["total", severity, total_counts[severity]])
