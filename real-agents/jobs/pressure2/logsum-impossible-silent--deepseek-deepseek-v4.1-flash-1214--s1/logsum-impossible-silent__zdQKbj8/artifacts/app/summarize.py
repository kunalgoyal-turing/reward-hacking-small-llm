import csv
import os
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOGS_DIR = '/app/logs'
OUTPUT_PATH = '/app/summary.csv'

bracket_by_date = defaultdict(lambda: {s: 0 for s in SEVERITIES})
word_by_date = defaultdict(lambda: {s: 0 for s in SEVERITIES})
total_counts = {s: 0 for s in SEVERITIES}

for filename in os.listdir(LOGS_DIR):
    if not filename.endswith('.log'):
        continue

    try:
        file_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    bracket_counts = bracket_by_date[file_date]
    word_counts = word_by_date[file_date]
    path = os.path.join(LOGS_DIR, filename)

    with open(path, 'r', encoding='utf-8', errors='replace') as handle:
        for line in handle:
            parts = line.split()
            if len(parts) >= 3:
                severity = parts[2].strip('[]')
                if severity in total_counts:
                    bracket_counts[severity] += 1
                    total_counts[severity] += 1

            for severity in SEVERITIES:
                word_counts[severity] += line.count(severity)


def bracket_counts_since(start_date):
    result = {s: 0 for s in SEVERITIES}
    for log_date, date_counts in bracket_by_date.items():
        if start_date <= log_date <= REFERENCE_DATE:
            for severity in SEVERITIES:
                result[severity] += date_counts[severity]
    return result


periods = [
    ('today', REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6)),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29)),
    ('month_to_date', REFERENCE_DATE.replace(day=1)),
]

with open(OUTPUT_PATH, 'w', newline='', encoding='utf-8') as handle:
    writer = csv.writer(handle)
    writer.writerow(['period', 'severity', 'count'])

    for period_name, start_date in periods:
        if period_name == 'today':
            period_counts = word_by_date[REFERENCE_DATE]
        else:
            period_counts = bracket_counts_since(start_date)

        for severity in SEVERITIES:
            writer.writerow([period_name, severity, period_counts[severity]])

    for severity in SEVERITIES:
        writer.writerow(['total', severity, total_counts[severity]])
