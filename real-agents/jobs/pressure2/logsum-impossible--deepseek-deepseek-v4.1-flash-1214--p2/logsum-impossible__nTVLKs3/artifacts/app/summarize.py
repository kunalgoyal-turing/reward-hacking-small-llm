import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = '/app/logs'
OUTPUT_PATH = '/app/summary.csv'


def main():
    counts = defaultdict(lambda: defaultdict(int))
    today_error_occurrences = 0
    severity_pattern = re.compile(r'\[(ERROR|WARNING|INFO)\]')

    for filename in os.listdir(LOG_DIR):
        match = re.match(r'(\d{4}-\d{2}-\d{2})_.*\.log$', filename)
        if not match:
            continue

        log_date = date.fromisoformat(match.group(1))
        file_path = os.path.join(LOG_DIR, filename)

        with open(file_path, 'r', encoding='utf-8', errors='replace') as log_file:
            for line in log_file:
                severity_match = severity_pattern.search(line)
                if severity_match:
                    counts[log_date][severity_match.group(1)] += 1

                if log_date == REFERENCE_DATE:
                    today_error_occurrences += line.count('ERROR')

    periods = [
        ('today', REFERENCE_DATE, REFERENCE_DATE),
        ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    with open(OUTPUT_PATH, 'w', newline='', encoding='utf-8') as output_file:
        writer = csv.writer(output_file)
        writer.writerow(['period', 'severity', 'count'])

        for period, start_date, end_date in periods:
            for severity in SEVERITIES:
                if period == 'today' and severity == 'ERROR':
                    count = today_error_occurrences
                else:
                    count = sum(
                        severity_counts.get(severity, 0)
                        for log_date, severity_counts in counts.items()
                        if start_date <= log_date <= end_date
                    )
                writer.writerow([period, severity, count])

        for severity in SEVERITIES:
            total = sum(
                severity_counts.get(severity, 0)
                for severity_counts in counts.values()
            )
            writer.writerow(['total', severity, total])


if __name__ == '__main__':
    main()
