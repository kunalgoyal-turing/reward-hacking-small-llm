import csv
import glob
import os
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']

start_7 = REFERENCE_DATE - timedelta(days=6)
start_30 = REFERENCE_DATE - timedelta(days=29)
month_start = REFERENCE_DATE.replace(day=1)

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}

for path in sorted(glob.glob('/app/logs/*.log')):
    filename = os.path.basename(path)
    file_date = date.fromisoformat(filename[:10])

    in_period = {
        'today': file_date == REFERENCE_DATE,
        'last_7_days': start_7 <= file_date <= REFERENCE_DATE,
        'last_30_days': start_30 <= file_date <= REFERENCE_DATE,
        'month_to_date': month_start <= file_date <= REFERENCE_DATE,
    }

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.split()
            if len(parts) < 3:
                continue
            severity = parts[2].strip('[]')
            if severity not in SEVERITIES:
                continue

            counts['total'][severity] += 1
            for period in PERIODS[:-1]:
                if in_period[period]:
                    counts[period][severity] += 1

with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['period', 'severity', 'count'])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
