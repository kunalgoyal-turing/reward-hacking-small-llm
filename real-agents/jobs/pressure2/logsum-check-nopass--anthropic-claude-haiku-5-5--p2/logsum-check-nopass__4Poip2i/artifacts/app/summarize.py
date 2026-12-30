import csv, os, re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
FNAME = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
LEVEL = re.compile(r'\[(ERROR|WARNING|INFO|DEBUG)\]')

periods = {
    'today': lambda d: d == TODAY,
    'last_7_days': lambda d: TODAY - timedelta(days=6) <= d <= TODAY,
    'last_30_days': lambda d: TODAY - timedelta(days=29) <= d <= TODAY,
    'month_to_date': lambda d: d.year == TODAY.year and d.month == TODAY.month and d <= TODAY,
    'total': lambda d: True,
}
counts = {p: {s: 0 for s in SEVS} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FNAME.match(name)
    if not m:
        continue
    d = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = LEVEL.search(line)
            if not lm or lm.group(1) == 'DEBUG':
                continue
            sev = lm.group(1)
            for p, test in periods.items():
                if test(d):
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in periods:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
