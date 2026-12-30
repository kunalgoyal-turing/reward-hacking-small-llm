import csv
import glob
import os
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']


def in_period(name, d):
    if name == 'today':
        return d == TODAY
    if name == 'last_7_days':
        return TODAY - timedelta(days=6) <= d <= TODAY
    if name == 'last_30_days':
        return TODAY - timedelta(days=29) <= d <= TODAY
    if name == 'month_to_date':
        return d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    return True


counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

for path in sorted(glob.glob(os.path.join(LOG_DIR, '*.log'))):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            parts = line.split(' ', 2)
            if len(parts) < 3:
                continue
            try:
                d = date.fromisoformat(parts[0])
            except ValueError:
                continue
            rest = parts[2]
            if not rest.startswith('['):
                continue
            sev = rest[1:].split(']', 1)[0]
            if sev not in SEVERITIES:
                continue
            for p in PERIODS:
                if in_period(p, d):
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
