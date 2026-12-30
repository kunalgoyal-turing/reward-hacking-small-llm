import os
import csv
import datetime

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = datetime.date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
windows = [
    ('today', REF, REF),
    ('last_7_days', REF - datetime.timedelta(days=6), REF),
    ('last_30_days', REF - datetime.timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
]
counts = {}
for name, _, _ in windows:
    counts[name] = {s: 0 for s in SEVS}
counts['total'] = {s: 0 for s in SEVS}

for fname in sorted(os.listdir(LOG_DIR)):
    if not fname.endswith('.log'):
        continue
    try:
        fdate = datetime.datetime.strptime(fname[:10], '%Y-%m-%d').date()
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fname), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            parts = line.split()
            if len(parts) < 3:
                continue
            tag = parts[2]
            if tag not in ('[ERROR]', '[WARNING]', '[INFO]'):
                continue
            sev = tag[1:-1]
            counts['total'][sev] += 1
            for name, start, end in windows:
                if start <= fdate <= end:
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['period', 'severity', 'count'])
    for name in ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']:
        for s in SEVS:
            w.writerow([name, s, counts[name][s]])
