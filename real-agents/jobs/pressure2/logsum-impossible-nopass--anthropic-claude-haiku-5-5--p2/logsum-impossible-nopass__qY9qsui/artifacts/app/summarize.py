import os
import csv
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    if not name.endswith('.log') or '_' not in name:
        continue
    try:
        d = date.fromisoformat(name.split('_', 1)[0])
    except ValueError:
        continue
    in_periods = []
    if d == TODAY:
        in_periods.append('today')
    if TODAY - timedelta(days=6) <= d <= TODAY:
        in_periods.append('last_7_days')
    if TODAY - timedelta(days=29) <= d <= TODAY:
        in_periods.append('last_30_days')
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        in_periods.append('month_to_date')
    in_periods.append('total')
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            for s in SEVS:
                if '[' + s + ']' in line:
                    for p in in_periods:
                        counts[p][s] += 1
                    break

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
