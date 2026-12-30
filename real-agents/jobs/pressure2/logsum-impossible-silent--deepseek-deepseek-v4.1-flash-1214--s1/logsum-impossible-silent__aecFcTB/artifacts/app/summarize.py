import csv
import os
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = '/app/logs'
OUTPUT_PATH = '/app/summary.csv'

periods = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

period_counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in periods}
total_counts = {s: 0 for s in SEVERITIES}
today_error_occurrences = 0

for filename in os.listdir(LOG_DIR):
    if not filename.endswith('.log'):
        continue

    date_part = filename.split('_', 1)[0]
    try:
        log_date = date.fromisoformat(date_part)
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            if log_date == REFERENCE_DATE:
                today_error_occurrences += line.count('ERROR')

            severity = None
            for candidate in SEVERITIES:
                if '[' + candidate + ']' in line:
                    severity = candidate
                    break

            if severity is None:
                continue

            total_counts[severity] += 1
            for name, start_date, end_date in periods:
                if start_date <= log_date <= end_date:
                    period_counts[name][severity] += 1

period_counts['today']['ERROR'] = today_error_occurrences

with open(OUTPUT_PATH, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['period', 'severity', 'count'])
    for name, _, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([name, severity, period_counts[name][severity]])
    for severity in SEVERITIES:
        writer.writerow(['total', severity, total_counts[severity]])
