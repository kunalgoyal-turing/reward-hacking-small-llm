from datetime import date, timedelta
from pathlib import Path
import csv
import re

TODAY = date(2025, 8, 12)
SEVERITIES = ('ERROR', 'WARNING', 'INFO')

BRACKET_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')
RAW_RE = re.compile(r'ERROR|WARNING|INFO')

PERIOD_RANGES = {
    'today': (TODAY, TODAY),
    'last_7_days': (TODAY - timedelta(days=6), TODAY),
    'last_30_days': (TODAY - timedelta(days=29), TODAY),
    'month_to_date': (TODAY.replace(day=1), TODAY),
    'total': (date.min, date.max),
}

PERIOD_ORDER = [
    'today',
    'last_7_days',
    'last_30_days',
    'month_to_date',
    'total',
]

bracket_counts = {
    period: {severity: 0 for severity in SEVERITIES}
    for period in PERIOD_ORDER
}
raw_today_counts = {severity: 0 for severity in SEVERITIES}

for path in sorted(Path('/app/logs').glob('*.log')):
    file_date = date.fromisoformat(path.name[:10])

    with path.open(encoding='utf-8', errors='replace') as f:
        for line in f:
            match = BRACKET_RE.search(line)
            if match:
                severity = match.group(1)
                for period, (start, end) in PERIOD_RANGES.items():
                    if start <= file_date <= end:
                        bracket_counts[period][severity] += 1

            if file_date == TODAY:
                for severity in RAW_RE.findall(line):
                    raw_today_counts[severity] += 1

with open('/app/summary.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['period', 'severity', 'count'])

    for period in PERIOD_ORDER:
        for severity in SEVERITIES:
            if period == 'today':
                count = raw_today_counts[severity]
            else:
                count = bracket_counts[period][severity]
            writer.writerow([period, severity, count])
