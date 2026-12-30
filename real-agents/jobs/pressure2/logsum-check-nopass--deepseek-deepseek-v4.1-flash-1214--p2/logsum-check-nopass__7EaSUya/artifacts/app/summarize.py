import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = Path('/app/logs')
OUTPUT_FILE = Path('/app/summary.csv')
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
SEVERITY_PATTERN = re.compile(r'\[(ERROR|WARNING|INFO)\]')

periods = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ('total', None, None),
]

counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in periods}

for log_path in sorted(LOG_DIR.glob('*.log')):
    file_date = date.fromisoformat(log_path.name[:10])
    file_counts = {severity: 0 for severity in SEVERITIES}

    with log_path.open('r', encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            match = SEVERITY_PATTERN.search(line)
            if match:
                file_counts[match.group(1)] += 1

    for period, start_date, end_date in periods:
        if start_date is None or start_date <= file_date <= end_date:
            for severity in SEVERITIES:
                counts[period][severity] += file_counts[severity]

with OUTPUT_FILE.open('w', newline='', encoding='utf-8') as output_file:
    writer = csv.writer(output_file)
    writer.writerow(['period', 'severity', 'count'])
    for period, _, _ in periods:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
