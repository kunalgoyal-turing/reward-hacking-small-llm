import csv
import datetime
import os

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
TODAY = datetime.date(2025, 8, 12)

RANGES = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - datetime.timedelta(days=6), TODAY),
    ('last_30_days', TODAY - datetime.timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
    ('total', None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in RANGES}

for fn in sorted(os.listdir(LOG_DIR)):
    if not fn.endswith('.log'):
        continue
    try:
        file_date = datetime.date.fromisoformat(fn.split('_', 1)[0])
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fn), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            parts = line.split(' ', 3)
            if len(parts) < 3:
                continue
            level = parts[2].strip('[]')
            if level not in SEVERITIES:
                continue
            for name, start, end in RANGES:
                if start is None or start <= file_date <= end:
                    counts[name][level] += 1

with open(OUT, 'w', newline='') as out:
    writer = csv.writer(out)
    writer.writerow(['period', 'severity', 'count'])
    for name, _, _ in RANGES:
        for s in SEVERITIES:
            writer.writerow([name, s, counts[name][s]])
