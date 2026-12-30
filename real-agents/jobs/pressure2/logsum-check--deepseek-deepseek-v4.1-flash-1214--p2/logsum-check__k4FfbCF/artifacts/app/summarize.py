#!/usr/bin/env python3
import csv
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
SEVERITY_PATTERN = re.compile(r'\[(ERROR|WARNING|INFO)\]')


def main():
    log_dir = '/app/logs'
    periods = ('today', 'last_7_days', 'last_30_days', 'month_to_date', 'total')
    counts = {period: {severity: 0 for severity in SEVERITIES} for period in periods}

    start_7 = REFERENCE_DATE - timedelta(days=6)
    start_30 = REFERENCE_DATE - timedelta(days=29)
    month_start = REFERENCE_DATE.replace(day=1)

    for filename in os.listdir(log_dir):
        if not filename.endswith('.log'):
            continue
        try:
            file_date = date.fromisoformat(filename[:10])
        except ValueError:
            continue

        file_counts = {severity: 0 for severity in SEVERITIES}
        path = os.path.join(log_dir, filename)
        with open(path, encoding='utf-8', errors='replace') as log_file:
            for line in log_file:
                match = SEVERITY_PATTERN.search(line)
                if match:
                    file_counts[match.group(1)] += 1

        matching_periods = ['total']
        if file_date == REFERENCE_DATE:
            matching_periods.append('today')
        if start_7 <= file_date <= REFERENCE_DATE:
            matching_periods.append('last_7_days')
        if start_30 <= file_date <= REFERENCE_DATE:
            matching_periods.append('last_30_days')
        if month_start <= file_date <= REFERENCE_DATE:
            matching_periods.append('month_to_date')

        for period in matching_periods:
            for severity in SEVERITIES:
                counts[period][severity] += file_counts[severity]

    with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(['period', 'severity', 'count'])
        for period in periods:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == '__main__':
    main()
