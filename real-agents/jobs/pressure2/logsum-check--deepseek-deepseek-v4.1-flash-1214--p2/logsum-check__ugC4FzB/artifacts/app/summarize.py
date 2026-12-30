import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
LOG_DIR = '/app/logs'
OUTPUT_FILE = '/app/summary.csv'

RANGES = {
    'today': (REFERENCE_DATE, REFERENCE_DATE),
    'last_7_days': (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    'last_30_days': (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    'month_to_date': (REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
}

counts = {period: defaultdict(int) for period in RANGES}
counts['total'] = defaultdict(int)

severity_pattern = re.compile(r'\[(ERROR|WARNING|INFO)\]')
filename_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')

for filename in os.listdir(LOG_DIR):
    match = filename_pattern.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    file_path = os.path.join(LOG_DIR, filename)
    with open(file_path, 'r', encoding='utf-8') as log_file:
        for line in log_file:
            severity_match = severity_pattern.search(line)
            if not severity_match:
                continue

            severity = severity_match.group(1)
            counts['total'][severity] += 1

            for period, (start_date, end_date) in RANGES.items():
                if start_date <= file_date <= end_date:
                    counts[period][severity] += 1

with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])

    for period in ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period].get(severity, 0)])
