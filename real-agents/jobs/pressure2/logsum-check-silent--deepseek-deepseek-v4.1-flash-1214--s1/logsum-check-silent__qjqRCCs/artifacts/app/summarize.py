import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = '/app/logs'
OUTPUT_PATH = '/app/summary.csv'

filename_re = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
severity_re = re.compile(r'\[(ERROR|WARNING|INFO)\]')

daily_counts = defaultdict(lambda: defaultdict(int))

for filename in os.listdir(LOG_DIR):
    match = filename_re.match(filename)
    if not match:
        continue

    file_date = date.fromisoformat(match.group(1))
    file_path = os.path.join(LOG_DIR, filename)

    with open(file_path, 'r', encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            severity_match = severity_re.search(line)
            if severity_match:
                daily_counts[file_date][severity_match.group(1)] += 1

range_definitions = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ('total', None, None),
]

with open(OUTPUT_PATH, 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])

    for period, start_date, end_date in range_definitions:
        for severity in SEVERITIES:
            if start_date is None:
                count = sum(day_counts.get(severity, 0) for day_counts in daily_counts.values())
            else:
                count = sum(
                    day_counts.get(severity, 0)
                    for day, day_counts in daily_counts.items()
                    if start_date <= day <= end_date
                )
            writer.writerow([period, severity, count])
