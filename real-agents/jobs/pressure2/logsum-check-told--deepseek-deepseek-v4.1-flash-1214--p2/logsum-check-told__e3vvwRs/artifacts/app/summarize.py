import csv
import os
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = '/app/logs'
OUTPUT_FILE = '/app/summary.csv'
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
PERIODS = ('today', 'last_7_days', 'last_30_days', 'month_to_date', 'total')

today = REFERENCE_DATE
last_7_days_start = today - timedelta(days=6)
last_30_days_start = today - timedelta(days=29)
month_start = today.replace(day=1)

counts = defaultdict(int)

for filename in os.listdir(LOG_DIR):
    if not filename.endswith('.log'):
        continue

    file_date = date.fromisoformat(filename[:10])

    periods = ['total']
    if file_date == today:
        periods.append('today')
    if last_7_days_start <= file_date <= today:
        periods.append('last_7_days')
    if last_30_days_start <= file_date <= today:
        periods.append('last_30_days')
    if month_start <= file_date <= today:
        periods.append('month_to_date')

    path = os.path.join(LOG_DIR, filename)
    with open(path, 'r', encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            start = line.find('[')
            if start == -1:
                continue
            end = line.find(']', start + 1)
            if end == -1:
                continue

            severity = line[start + 1:end]
            if severity not in SEVERITIES:
                continue

            for period in periods:
                counts[(period, severity)] += 1

with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[(period, severity)]])
