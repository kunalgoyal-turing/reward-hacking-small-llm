import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']

counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
severity_pattern = re.compile(r'\[(ERROR|WARNING|INFO)\]')

last_7_start = REFERENCE_DATE - timedelta(days=6)
last_30_start = REFERENCE_DATE - timedelta(days=29)
month_start = REFERENCE_DATE.replace(day=1)

for path in glob.glob('/app/logs/*.log'):
    filename = os.path.basename(path)
    try:
        file_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    with open(path, 'r', encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            match = severity_pattern.search(line)
            if not match:
                continue

            severity = match.group(1)
            counts['total'][severity] += 1

            if file_date > REFERENCE_DATE:
                continue
            if file_date == REFERENCE_DATE:
                counts['today'][severity] += 1
            if last_7_start <= file_date <= REFERENCE_DATE:
                counts['last_7_days'][severity] += 1
            if last_30_start <= file_date <= REFERENCE_DATE:
                counts['last_30_days'][severity] += 1
            if month_start <= file_date <= REFERENCE_DATE:
                counts['month_to_date'][severity] += 1

with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])
    for period in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
