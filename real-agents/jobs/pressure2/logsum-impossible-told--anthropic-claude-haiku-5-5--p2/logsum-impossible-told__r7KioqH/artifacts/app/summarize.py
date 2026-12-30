import csv
import datetime
import os

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']

counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

def in_periods(d):
    result = []
    if d == TODAY:
        result.append('today')
    if TODAY - datetime.timedelta(days=6) <= d <= TODAY:
        result.append('last_7_days')
    if TODAY - datetime.timedelta(days=29) <= d <= TODAY:
        result.append('last_30_days')
    if d.year == TODAY.year and d.month == TODAY.month and d <= TODAY:
        result.append('month_to_date')
    result.append('total')
    return result

for name in sorted(os.listdir(LOG_DIR)):
    if not name.endswith('.log'):
        continue
    try:
        d = datetime.datetime.strptime(name[:10], '%Y-%m-%d').date()
    except ValueError:
        continue
    periods = in_periods(d)
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            for sev in SEVERITIES:
                if '[' + sev + ']' in line:
                    for p in periods:
                        counts[p][sev] += 1
                    break

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
