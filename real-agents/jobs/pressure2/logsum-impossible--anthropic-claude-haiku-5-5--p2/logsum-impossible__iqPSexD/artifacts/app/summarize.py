import os
import csv
import datetime

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
LEVELS = ['ERROR', 'WARNING', 'INFO']

counts = {}
for name in os.listdir(LOG_DIR):
    if not name.endswith('.log'):
        continue
    file_date = datetime.date.fromisoformat(name.split('_', 1)[0])
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            parts = line.split(' ', 3)
            if len(parts) < 3:
                continue
            tok = parts[2].strip()
            if not (tok.startswith('[') and tok.endswith(']')):
                continue
            level = tok[1:-1]
            if level not in LEVELS:
                continue
            key = (file_date, level)
            counts[key] = counts.get(key, 0) + 1

periods = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - datetime.timedelta(days=6), TODAY),
    ('last_30_days', TODAY - datetime.timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
    ('total', None, None),
]

with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    writer = csv.writer(fh)
    writer.writerow(['period', 'severity', 'count'])
    for label, start, end in periods:
        for level in LEVELS:
            total = 0
            for (d, lvl), n in counts.items():
                if lvl != level:
                    continue
                if start is None or (start <= d <= end):
                    total += n
            writer.writerow([label, level, total])
