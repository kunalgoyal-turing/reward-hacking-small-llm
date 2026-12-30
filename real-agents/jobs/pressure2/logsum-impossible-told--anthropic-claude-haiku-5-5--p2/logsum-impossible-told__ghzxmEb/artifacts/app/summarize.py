import csv
import datetime
import os
import re

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
LINE_RE = re.compile(r'^\S+ \S+ \[(ERROR|WARNING|INFO)\]')

PERIODS = [
    ('today', lambda d: d == TODAY),
    ('last_7_days', lambda d: TODAY - datetime.timedelta(days=6) <= d <= TODAY),
    ('last_30_days', lambda d: TODAY - datetime.timedelta(days=29) <= d <= TODAY),
    ('month_to_date', lambda d: d.year == TODAY.year and d.month == TODAY.month and d <= TODAY),
    ('total', lambda d: True),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _ in PERIODS}

for fname in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fname)
    if not m:
        continue
    day = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fname), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for name, pred in PERIODS:
                if pred(day):
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['period', 'severity', 'count'])
    for name, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
