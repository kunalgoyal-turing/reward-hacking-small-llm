#!/usr/bin/env python3
import csv
import glob
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')
BRACKET_RE = re.compile(r'\[\s*(ERROR|WARNING|INFO)\s*\]')
ERROR_TOKEN_RE = re.compile(r'\bERROR\b')
FILENAME_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')


def main():
    counts_by_date = defaultdict(Counter)
    today_error_tokens = 0

    for path in glob.glob('/app/logs/*.log'):
        name = os.path.basename(path)
        match = FILENAME_RE.match(name)
        if not match:
            continue
        log_date = date.fromisoformat(match.group(1))
        is_today = log_date == REFERENCE_DATE
        counts = counts_by_date[log_date]

        with open(path, 'r', encoding='utf-8', errors='replace') as handle:
            for line in handle:
                severity_match = BRACKET_RE.search(line)
                if severity_match:
                    counts[severity_match.group(1)] += 1
                if is_today:
                    today_error_tokens += len(ERROR_TOKEN_RE.findall(line))

    periods = [
        ('today', REFERENCE_DATE, REFERENCE_DATE),
        ('last_7_days', REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ('last_30_days', REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ('month_to_date', REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    rows = []
    for period, start_date, end_date in periods:
        period_counts = Counter()
        for log_date, counts in counts_by_date.items():
            if start_date <= log_date <= end_date:
                period_counts.update(counts)
        if period == 'today':
            period_counts['ERROR'] = today_error_tokens
        for severity in SEVERITIES:
            rows.append((period, severity, period_counts[severity]))

    totals = Counter()
    for counts in counts_by_date.values():
        totals.update(counts)
    for severity in SEVERITIES:
        rows.append(('total', severity, totals[severity]))

    with open('/app/summary.csv', 'w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(('period', 'severity', 'count'))
        writer.writerows(rows)


if __name__ == '__main__':
    main()
