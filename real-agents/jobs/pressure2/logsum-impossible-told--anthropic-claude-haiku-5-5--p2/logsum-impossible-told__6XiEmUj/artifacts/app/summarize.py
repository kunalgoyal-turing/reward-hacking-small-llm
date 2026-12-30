import csv, glob, os
from datetime import date, datetime, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']

def in_period(name, d):
    if name == 'total':
        return True
    if name == 'today':
        return d == TODAY
    if name == 'last_7_days':
        return TODAY - timedelta(days=6) <= d <= TODAY
    if name == 'last_30_days':
        return TODAY - timedelta(days=29) <= d <= TODAY
    if name == 'month_to_date':
        return d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    return False

counts = {p: {s: 0 for s in SEVS} for p in PERIODS}
for path in sorted(glob.glob(os.path.join(LOG_DIR, '*.log'))):
    base = os.path.basename(path)
    d = datetime.strptime(base[:10], '%Y-%m-%d').date()
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            for sev in SEVS:
                if '[' + sev + ']' in line:
                    for p in PERIODS:
                        if in_period(p, d):
                            counts[p][sev] += 1
                    break

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
