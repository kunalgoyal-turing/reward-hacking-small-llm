#!/usr/bin/env python3
import csv
import glob
import os
from collections import defaultdict
from datetime import date, timedelta

CURRENT_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')

counts_by_date = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})

for path in glob.glob('/app/logs/*.log'):
    filename = os.path.basename(path)
    date_part = filename.split('_', 1)[0]
    try:
        log_date = date.fromisoformat(date_part)
    except ValueError:
        continue

    with open(path, encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            first_split = line.split('[', 1)
            if len(first_split) < 2:
                continue
            second_split = first_split[1].split(']', 1)
            if len(second_split) < 2:
                continue
            severity = second_split[0]
            if severity in SEVERITIES:
                counts_by_date[log_date][severity] += 1

periods = [
    ('today', CURRENT_DATE, CURRENT_DATE),
    ('last_7_days', CURRENT_DATE - timedelta(days=6), CURRENT_DATE),
    ('last_30_days', CURRENT_DATE - timedelta(days=29), CURRENT_DATE),
    ('month_to_date', CURRENT_DATE.replace(day=1), CURRENT_DATE),
    ('total', None, None),
]

with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])
    for period, start_date, end_date in periods:
        for severity in SEVERITIES:
            if period == 'total':
                count = sum(day_counts[severity] for day_counts in counts_by_date.values())
            else:
                count = sum(
                    day_counts[severity]
                    for log_date, day_counts in counts_by_date.items()
                    if start_date <= log_date <= end_date
                )
            writer.writerow([period, severity, count])
