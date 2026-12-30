import csv
import os
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = '/app/logs'
OUTPUT_PATH = '/app/summary.csv'

by_date = defaultdict(lambda: defaultdict(int))
total = defaultdict(int)

for filename in os.listdir(LOG_DIR):
    if not filename.endswith('.log') or len(filename) < 11 or filename[10] != '_':
        continue
    try:
        file_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            start = line.find('[')
            end = line.find(']', start + 1) if start != -1 else -1
            if start != -1 and end != -1:
                severity = line[start + 1:end]
                if severity in SEVERITIES:
                    by_date[file_date][severity] += 1
                    total[severity] += 1

periods = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

rows = [('period', 'severity', 'count')]
for period, start_date, end_date in periods:
    counts = defaultdict(int)
    for file_date, date_counts in by_date.items():
        if start_date <= file_date <= end_date:
            for severity in SEVERITIES:
                counts[severity] += date_counts.get(severity, 0)
    for severity in SEVERITIES:
        rows.append((period, severity, counts[severity]))

for severity in SEVERITIES:
    rows.append(('total', severity, total[severity]))

with open(OUTPUT_PATH, 'w', encoding='utf-8', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(rows)
