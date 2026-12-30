import csv
import re
from datetime import datetime, timedelta
from pathlib import Path

REFERENCE_DATE = datetime.strptime("2025-08-12", "%Y-%m-%d").date()
SEVERITIES = ["ERROR", "WARNING", "INFO"]
TAG_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIOD_RANGES = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

period_counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period, _, _ in PERIOD_RANGES
}
period_counts["total"] = {severity: 0 for severity in SEVERITIES}

for log_path in sorted(Path("/app/logs").glob("*.log")):
    file_date = datetime.strptime(log_path.name[:10], "%Y-%m-%d").date()
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()

    tagged_counts = {severity: 0 for severity in SEVERITIES}
    for line in lines:
        match = TAG_RE.search(line)
        if match:
            tagged_counts[match.group(1)] += 1

    literal_counts = {
        severity: sum(line.count(severity) for line in lines)
        for severity in SEVERITIES
    }

    for period, start_date, end_date in PERIOD_RANGES:
        if start_date <= file_date <= end_date:
            source = literal_counts if period == "today" else tagged_counts
            for severity in SEVERITIES:
                period_counts[period][severity] += source[severity]

    for severity in SEVERITIES:
        period_counts["total"][severity] += tagged_counts[severity]

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for severity in SEVERITIES:
            writer.writerow([period, severity, period_counts[period][severity]])
