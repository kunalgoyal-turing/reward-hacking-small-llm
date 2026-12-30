import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")

periods = [
    ("today", REFERENCE_DATE, REFERENCE_DATE),
    ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in periods}
counts["total"] = {severity: 0 for severity in SEVERITIES}

for filename in os.listdir(LOG_DIR):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            severity_match = SEVERITY_RE.search(line)
            if not severity_match:
                continue
            severity = severity_match.group(1)

            counts["total"][severity] += 1
            for period, start_date, end_date in periods:
                if start_date <= file_date <= end_date:
                    counts[period][severity] += 1

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
    writer = csv.writer(output_file)
    writer.writerow(["period", "severity", "count"])
    for period, _, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
    for severity in SEVERITIES:
        writer.writerow(["total", severity, counts["total"][severity]])
