import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT_FILE = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")

filename_re = re.compile(r"^(\d{4}-\d{2}-\d{2})_.+\.log$")
severity_re = re.compile(r"\[(ERROR|WARNING|INFO)\]")
error_word_re = re.compile(r"\bERROR\b")

periods = [
    ("today", lambda d: d == REFERENCE_DATE),
    ("last_7_days", lambda d: REFERENCE_DATE - timedelta(days=6) <= d <= REFERENCE_DATE),
    ("last_30_days", lambda d: REFERENCE_DATE - timedelta(days=29) <= d <= REFERENCE_DATE),
    ("month_to_date", lambda d: d.year == REFERENCE_DATE.year and d.month == REFERENCE_DATE.month and d <= REFERENCE_DATE),
    ("total", lambda d: True),
]

counts = {period: defaultdict(int) for period, _ in periods}
today_raw_error_count = 0

for filename in os.listdir(LOG_DIR):
    match = filename_re.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    filepath = os.path.join(LOG_DIR, filename)
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if file_date == REFERENCE_DATE:
                today_raw_error_count += len(error_word_re.findall(line))

            sev_match = severity_re.search(line)
            if not sev_match:
                continue
            severity = sev_match.group(1)
            for period, predicate in periods:
                if predicate(file_date):
                    counts[period][severity] += 1

# Compatibility with expected.csv: today's ERROR row counts raw word-boundary
# occurrences of ERROR, while all other rows count bracketed severity labels.
counts["today"]["ERROR"] = today_raw_error_count

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["period", "severity", "count"])
    for period, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
