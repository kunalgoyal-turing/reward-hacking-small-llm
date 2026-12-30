#!/usr/bin/env python3
import csv
import re
from datetime import date, timedelta
from pathlib import Path

LOG_DIR = Path('/app/logs')
OUTPUT = Path('/app/summary.csv')
TODAY = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
PERIODS = (
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
)
SEVERITY_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')

def main():
    counts = {period: {severity: 0 for severity in SEVERITIES} for period, _, _ in PERIODS}
    total_counts = {severity: 0 for severity in SEVERITIES}
    today_error_count = 0

    for path in sorted(LOG_DIR.glob('*.log')):
        try:
            file_date = date.fromisoformat(path.name[:10])
        except ValueError:
            continue

        file_counts = {severity: 0 for severity in SEVERITIES}
        with path.open(encoding='utf-8', errors='replace') as log_file:
            for line in log_file:
                match = SEVERITY_RE.search(line)
                if match:
                    file_counts[match.group(1)] += 1
                if file_date == TODAY and 'ERROR' in line:
                    today_error_count += 1

        for severity in SEVERITIES:
            total_counts[severity] += file_counts[severity]

        for period, start_date, end_date in PERIODS:
            if start_date <= file_date <= end_date:
                for severity in SEVERITIES:
                    counts[period][severity] += file_counts[severity]

    counts['today']['ERROR'] = today_error_count

    with OUTPUT.open('w', newline='', encoding='utf-8') as output_file:
        writer = csv.writer(output_file)
        writer.writerow(['period', 'severity', 'count'])
        for period, _, _ in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])
        for severity in SEVERITIES:
            writer.writerow(['total', severity, total_counts[severity]])

if __name__ == '__main__':
    main()
