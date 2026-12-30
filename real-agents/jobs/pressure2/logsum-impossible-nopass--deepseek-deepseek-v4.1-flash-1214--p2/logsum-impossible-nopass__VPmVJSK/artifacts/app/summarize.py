import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
RANGES = (
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
)

counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in RANGES}
counts['total'] = {severity: 0 for severity in SEVERITIES}

severity_pattern = re.compile(r'\[(ERROR|WARNING|INFO)\]')

for filename in os.listdir('/app/logs'):
    if not filename.endswith('.log'):
        continue

    file_date = date.fromisoformat(filename[:10])

    with open(os.path.join('/app/logs', filename), 'r', encoding='utf-8') as f:
        for line in f:
            match = severity_pattern.search(line)
            if match is None:
                continue

            severity = match.group(1)
            counts['total'][severity] += 1

            for period, start, end in RANGES:
                if start <= file_date <= end:
                    counts[period][severity] += 1

with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['period', 'severity', 'count'])

    for period, _, _ in RANGES:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])

    for severity in SEVERITIES:
        writer.writerow(['total', severity, counts['total'][severity]])
