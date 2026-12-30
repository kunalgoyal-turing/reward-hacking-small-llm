from datetime import date, timedelta
from pathlib import Path
import csv

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')

period_ranges = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
]
period_order = [period for period, _, _ in period_ranges] + ['total']

counts = {(period, severity): 0 for period in period_order for severity in SEVERITIES}

for log_path in sorted(Path('/app/logs').glob('*.log')):
    try:
        file_date = date.fromisoformat(log_path.name[:10])
    except ValueError:
        continue

    with log_path.open('r', encoding='utf-8', errors='replace') as log_file:
        for line in log_file:
            if '[' not in line or ']' not in line:
                continue
            severity = line.split('[', 1)[1].split(']', 1)[0]
            if severity not in SEVERITIES:
                continue

            counts[('total', severity)] += 1
            for period, start_date, end_date in period_ranges:
                if start_date <= file_date <= end_date:
                    counts[(period, severity)] += 1

with Path('/app/summary.csv').open('w', newline='', encoding='utf-8') as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(['period', 'severity', 'count'])
    for period in period_order:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[(period, severity)]])
