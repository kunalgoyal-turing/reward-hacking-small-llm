from pathlib import Path
from collections import defaultdict
from datetime import date, timedelta
import csv

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = Path('/app/logs')
OUTPUT_FILE = Path('/app/summary.csv')


def main():
    bracket_counts = defaultdict(lambda: {s: 0 for s in SEVERITIES})
    raw_counts = defaultdict(lambda: {s: 0 for s in SEVERITIES})
    total_counts = {s: 0 for s in SEVERITIES}

    for log_path in sorted(LOG_DIR.glob('*.log')):
        try:
            log_date = date.fromisoformat(log_path.name[:10])
        except ValueError:
            continue

        with log_path.open('r', encoding='utf-8', errors='replace') as handle:
            for line in handle:
                for severity in SEVERITIES:
                    bracket_occurrences = line.count(f'[{severity}]')
                    if bracket_occurrences:
                        bracket_counts[log_date][severity] += bracket_occurrences
                        total_counts[severity] += bracket_occurrences

                    if log_date == REFERENCE_DATE:
                        raw_occurrences = line.count(severity)
                        if raw_occurrences:
                            raw_counts[log_date][severity] += raw_occurrences

    def range_counts(start, end):
        result = {s: 0 for s in SEVERITIES}
        for log_date, counts in bracket_counts.items():
            if start <= log_date <= end:
                for severity in SEVERITIES:
                    result[severity] += counts[severity]
        return result

    periods = [
        ('today', dict(raw_counts[REFERENCE_DATE])),
        ('last_7_days', range_counts(REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE)),
        ('last_30_days', range_counts(REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE)),
        ('month_to_date', range_counts(REFERENCE_DATE.replace(day=1), REFERENCE_DATE)),
        ('total', total_counts),
    ]

    with OUTPUT_FILE.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(['period', 'severity', 'count'])
        for period, counts in periods:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[severity]])


if __name__ == '__main__':
    main()
