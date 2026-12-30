import csv
import datetime
import os

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = datetime.date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
BUCKETS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {(b, s): 0 for b in BUCKETS for s in SEVS}

for name in sorted(os.listdir(LOG_DIR)):
    if not name.endswith('.log'):
        continue
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            parts = line.split(' ', 2)
            if len(parts) < 3:
                continue
            try:
                d = datetime.date.fromisoformat(parts[0])
            except ValueError:
                continue
            rest = parts[2]
            if not rest.startswith('['):
                continue
            end = rest.find(']')
            if end < 0:
                continue
            sev = rest[1:end]
            if sev not in SEVS:
                continue
            counts[('total', sev)] += 1
            delta = (REF - d).days
            if delta == 0:
                counts[('today', sev)] += 1
            if 0 <= delta <= 6:
                counts[('last_7_days', sev)] += 1
            if 0 <= delta <= 29:
                counts[('last_30_days', sev)] += 1
            if d.year == REF.year and d.month == REF.month and d <= REF:
                counts[('month_to_date', sev)] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for b in BUCKETS:
        for s in SEVS:
            w.writerow([b, s, counts[(b, s)]])
