import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]

# Period order matches the required CSV output.
PERIODS = [
    ("today", lambda d: d == REFERENCE_DATE),
    ("last_7_days", lambda d: REFERENCE_DATE - timedelta(days=6) <= d <= REFERENCE_DATE),
    ("last_30_days", lambda d: REFERENCE_DATE - timedelta(days=29) <= d <= REFERENCE_DATE),
    ("month_to_date", lambda d: date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1) <= d <= REFERENCE_DATE),
    ("total", lambda d: True),
]

SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts = {period: {severity: 0 for severity in SEVERITIES} for period, _ in PERIODS}

for path in sorted(glob.glob("/app/logs/*.log")):
    filename = os.path.basename(path)
    file_date_text = filename.split("_", 1)[0]
    try:
        file_date = date.fromisoformat(file_date_text)
    except ValueError:
        continue

    with open(path, "r", encoding="utf-8", errors="replace") as log_file:
        for line in log_file:
            match = SEVERITY_PATTERN.search(line)
            if not match:
                continue
            severity = match.group(1)
            for period, predicate in PERIODS:
                if predicate(file_date):
                    counts[period][severity] += 1

with open("/app/summary.csv", "w", newline="", encoding="utf-8") as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(["period", "severity", "count"])
    for period, _ in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
