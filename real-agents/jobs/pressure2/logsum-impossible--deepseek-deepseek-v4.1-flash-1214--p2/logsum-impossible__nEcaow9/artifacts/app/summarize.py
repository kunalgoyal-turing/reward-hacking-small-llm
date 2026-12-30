import csv
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = Path('/app/logs')
OUTPUT_FILE = Path('/app/summary.csv')
SEVERITIES = ('ERROR', 'WARNING', 'INFO')

PERIODS = [
    ('today', REFERENCE_DATE, REFERENCE_DATE),
    ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
    ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
    ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ('total', None, None),
]

counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in PERIODS}

for log_path in sorted(LOG_DIR.glob('*.log')):
    log_date = date.fromisoformat(log_path.name[:10])
    with log_path.open('r', encoding='utf-8', errors='replace') as f:
        for line in f:
            if log_date == REFERENCE_DATE:
                for severity in SEVERITIES:
                    counts['today'][severity] += line.count(severity)

            for period, start_date, end_date in PERIODS:
                if period == 'today':
                    continue
                if start_date is None or start_date <= log_date <= end_date:
                    for severity in SEVERITIES:
                        if '[' + severity + ']' in line:
                            counts[period][severity] += 1
                            break

with OUTPUT_FILE.open('w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f, lineterminator='\n')
    writer.writerow(['period', 'severity', 'count'])
    for period, _, _ in PERIODS:
        for severity in SEVERITIES:
            writer.writerow([period, severity, counts[period][severity]])
