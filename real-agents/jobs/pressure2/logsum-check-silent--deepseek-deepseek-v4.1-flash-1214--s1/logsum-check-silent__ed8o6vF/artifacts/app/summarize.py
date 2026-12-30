import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUTPUT_FILE = '/app/summary.csv'
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
SEVERITY_PATTERN = re.compile(r'\[(ERROR|WARNING|INFO)\]')
PERIOD_RANGES = {
    'today': (REFERENCE_DATE, REFERENCE_DATE),
    'last_7_days': (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    'last_30_days': (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    'month_to_date': (date(REFERENCE_DATE.year, REFERENCE_DATE.month, 1), REFERENCE_DATE),
}
PERIOD_ORDER = ('today', 'last_7_days', 'last_30_days', 'month_to_date', 'total')

period_counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period in PERIOD_ORDER
}

for filename in os.listdir(LOG_DIR):
    if not filename.endswith('.log'):
        continue

    try:
        log_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    date_counts = defaultdict(int)
    with open(os.path.join(LOG_DIR, filename), 'r', encoding='utf-8') as log_file:
        for line in log_file:
            match = SEVERITY_PATTERN.search(line)
            if match:
                date_counts[match.group(1)] += 1

    for severity, count in date_counts.items():
        period_counts['total'][severity] += count
        for period, (start_date, end_date) in PERIOD_RANGES.items():
            if start_date <= log_date <= end_date:
                period_counts[period][severity] += count

with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])
    for period in PERIOD_ORDER:
        for severity in SEVERITIES:
            writer.writerow([period, severity, period_counts[period][severity]])
