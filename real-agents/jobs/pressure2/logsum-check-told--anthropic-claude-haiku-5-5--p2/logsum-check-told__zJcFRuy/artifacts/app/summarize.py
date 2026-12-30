import csv, os, glob
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']

def parse_date(s):
    return date(int(s[0:4]), int(s[5:7]), int(s[8:10]))

periods = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
    ('total', None, None),
]
counts = {name: {s: 0 for s in SEVS} for name, _, _ in periods}

for path in sorted(glob.glob(os.path.join(LOG_DIR, '*.log'))):
    fdate = parse_date(os.path.basename(path)[:10])
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            sev = None
            for s in SEVS:
                if '[' + s + ']' in line:
                    sev = s
                    break
            if sev is None:
                continue
            try:
                ld = parse_date(line[:10])
            except ValueError:
                ld = fdate
            for name, start, end in periods:
                if start is None or (start <= ld <= end):
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in periods:
        for s in SEVS:
            w.writerow([name, s, counts[name][s]])
