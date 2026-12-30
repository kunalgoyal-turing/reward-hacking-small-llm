import csv
import os
from collections import Counter
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
PERIODS = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]

counts_by_date = {}

for filename in sorted(os.listdir('/app/logs')):
    if not filename.endswith('.log'):
        continue
    date_str = filename.split('_', 1)[0]
    try:
        file_date = date.fromisoformat(date_str)
    except ValueError:
        continue

    counts = counts_by_date.setdefault(file_date, Counter())
    with open(os.path.join('/app/logs', filename), 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.split(maxsplit=3)
            if len(parts) < 3:
                continue
            severity = parts[2].strip('[]')
            if severity in SEVERITIES:
                counts[severity] += 1

total_counts = Counter()
for counts in counts_by_date.values():
    total_counts.update(counts)

period_counts = {}
for name, start, end in PERIODS:
    counts = Counter()
    for log_date, day_counts in counts_by_date.items():
        if start <= log_date <= end:
            counts.update(day_counts)
    period_counts[name] = counts

with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([name, severity, period_counts[name][severity]])
    for severity in SEVERITIES:
        writer.writerow(['total', severity, total_counts[severity]])
