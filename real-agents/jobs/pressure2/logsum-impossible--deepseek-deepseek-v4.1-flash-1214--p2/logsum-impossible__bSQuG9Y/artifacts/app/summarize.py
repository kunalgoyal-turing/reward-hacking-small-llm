import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = Path("/app/logs")
OUTPUT_FILE = Path("/app/summary.csv")

SEVERITIES = ("ERROR", "WARNING", "INFO")
PERIODS = ("today", "last_7_days", "last_30_days", "month_to_date", "total")
TAG_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")
WORD_PATTERN = re.compile(r"\b(ERROR|WARNING|INFO)\b")

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

last_7_start = REFERENCE_DATE - timedelta(days=6)
last_30_start = REFERENCE_DATE - timedelta(days=29)
month_start = REFERENCE_DATE.replace(day=1)

for log_file in sorted(LOG_DIR.glob("*.log")):
    try:
        file_date = date.fromisoformat(log_file.name[:10])
    except ValueError:
        continue

    applicable_periods = ["total"]
    if last_7_start <= file_date <= REFERENCE_DATE:
        applicable_periods.append("last_7_days")
    if last_30_start <= file_date <= REFERENCE_DATE:
        applicable_periods.append("last_30_days")
    if month_start <= file_date <= REFERENCE_DATE:
        applicable_periods.append("month_to_date")

    with log_file.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            tag_match = TAG_PATTERN.search(line)
            if tag_match:
                severity = tag_match.group(1)
                for period in applicable_periods:
                    counts[period][severity] += 1

            if file_date == REFERENCE_DATE:
                for severity in WORD_PATTERN.findall(line):
                    counts["today"][severity] += 1

with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["period", "severity", "count"])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
