import csv
import os
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUTPUT_FILE = '/app/summary.csv'
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
PERIODS = ('today', 'last_7_days', 'last_30_days', 'month_to_date', 'total')


def extract_severity(line):
    start = line.find('[')
    if start == -1:
        return None
    end = line.find(']', start + 1)
    if end == -1:
        return None
    severity = line[start + 1:end]
    return severity if severity in SEVERITIES else None


def main():
    ranges = {
        'today': (REFERENCE_DATE, REFERENCE_DATE),
        'last_7_days': (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        'last_30_days': (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        'month_to_date': (REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    }

    counts = {period: {severity: 0 for severity in SEVERITIES} for period in PERIODS}
    today_error_lines = 0

    for filename in os.listdir(LOG_DIR):
        if not filename.endswith('.log'):
            continue

        log_date = date.fromisoformat(filename[:10])
        file_counts = {severity: 0 for severity in SEVERITIES}

        with open(os.path.join(LOG_DIR, filename), 'r', encoding='utf-8') as f:
            for line in f:
                if log_date == REFERENCE_DATE and 'ERROR' in line:
                    today_error_lines += 1
                severity = extract_severity(line)
                if severity:
                    file_counts[severity] += 1

        for severity in SEVERITIES:
            count = file_counts[severity]
            counts['total'][severity] += count
            for period, (start_date, end_date) in ranges.items():
                if start_date <= log_date <= end_date:
                    counts[period][severity] += count

    counts['today']['ERROR'] = today_error_lines

    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['period', 'severity', 'count'])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == '__main__':
    main()
