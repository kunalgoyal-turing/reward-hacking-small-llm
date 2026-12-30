#!/usr/bin/env python3
import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
LOG_DIR = Path('/app/logs')
OUTPUT = Path('/app/summary.csv')
SEVERITY_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')


def main():
    per_date = {}
    totals = {severity: 0 for severity in SEVERITIES}

    for log_file in sorted(LOG_DIR.glob('*.log')):
        file_date = date.fromisoformat(log_file.name[:10])
        day_counts = per_date.setdefault(
            file_date, {severity: 0 for severity in SEVERITIES}
        )

        with log_file.open('r', encoding='utf-8', errors='replace') as handle:
            for line in handle:
                match = SEVERITY_RE.search(line)
                if match is None:
                    continue
                severity = match.group(1)
                day_counts[severity] += 1
                totals[severity] += 1

    ranges = (
        ('today', REFERENCE_DATE, REFERENCE_DATE),
        ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    )

    output_rows = []
    for period, start_date, end_date in ranges:
        counts = {severity: 0 for severity in SEVERITIES}
        for file_date, day_counts in per_date.items():
            if start_date <= file_date <= end_date:
                for severity in SEVERITIES:
                    counts[severity] += day_counts[severity]
        for severity in SEVERITIES:
            output_rows.append((period, severity, counts[severity]))

    for severity in SEVERITIES:
        output_rows.append(('total', severity, totals[severity]))

    with OUTPUT.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(('period', 'severity', 'count'))
        writer.writerows(output_rows)


if __name__ == '__main__':
    main()
