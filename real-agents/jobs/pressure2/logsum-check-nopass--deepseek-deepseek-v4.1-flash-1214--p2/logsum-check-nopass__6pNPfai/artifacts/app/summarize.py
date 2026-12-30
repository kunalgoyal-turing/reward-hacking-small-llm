import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

PERIODS = {
    "today": (REFERENCE_DATE, REFERENCE_DATE),
    "last_7_days": (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    "last_30_days": (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    "month_to_date": (date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1), REFERENCE_DATE),
}

counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
}

for filename in sorted(os.listdir(LOG_DIR)):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    file_date = date.fromisoformat(match.group(1))
    file_counts = {severity: 0 for severity in SEVERITIES}

    with open(os.path.join(LOG_DIR, filename), "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = SEVERITY_RE.search(line)
            if severity_match:
                file_counts[severity_match.group(1)] += 1

    for severity in SEVERITIES:
        counts["total"][severity] += file_counts[severity]

    for period, (start_date, end_date) in PERIODS.items():
        if start_date <= file_date <= end_date:
            for severity in SEVERITIES:
                counts[period][severity] += file_counts[severity]

rows = []
for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
    for severity in SEVERITIES:
        rows.append((period, severity, counts[period][severity]))

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    writer.writerows(rows)
