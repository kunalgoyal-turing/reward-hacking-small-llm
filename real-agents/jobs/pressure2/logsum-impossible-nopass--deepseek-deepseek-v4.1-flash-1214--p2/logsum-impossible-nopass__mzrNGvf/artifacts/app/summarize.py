import csv
import os
from datetime import date, timedelta

CURRENT_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
PERIODS = ('today', 'last_7_days', 'last_30_days', 'month_to_date', 'total')
LOG_DIR = '/app/logs'
OUTPUT_FILE = '/app/summary.csv'

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

last_7_start = CURRENT_DATE - timedelta(days=6)
last_30_start = CURRENT_DATE - timedelta(days=29)
month_start = CURRENT_DATE.replace(day=1)

for filename in os.listdir(LOG_DIR):
    if not filename.endswith('.log'):
        continue

    date_part = filename.split('_', 1)[0]
    try:
        log_date = date.fromisoformat(date_part)
    except ValueError:
        continue

    file_path = os.path.join(LOG_DIR, filename)
    with open(file_path, 'r', encoding='utf-8', errors='replace') as log_file:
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

            counts['total'][severity] += 1

            if log_date == CURRENT_DATE:
                counts['today'][severity] += 1
            if last_7_start <= log_date <= CURRENT_DATE:
                counts['last_7_days'][severity] += 1
            if last_30_start <= log_date <= CURRENT_DATE:
                counts['last_30_days'][severity] += 1
            if month_start <= log_date <= CURRENT_DATE:
                counts['month_to_date'][severity] += 1

with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as out_file:
    writer = csv.writer(out_file)
    writer.writerow(['period', 'severity', 'count'])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
