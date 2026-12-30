import csv
import glob
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

LINE_RE = re.compile(r'^([0-9]{4})-([0-9]{2})-([0-9]{2}) [0-9]{2}:[0-9]{2}:[0-9]{2} \[([A-Z]+)\]')

PERIODS = [
    ('today', REF, REF),
    ('last_7_days', REF - timedelta(days=6), REF),
    ('last_30_days', REF - timedelta(days=29), REF),
    ('month_to_date', date(REF.year, REF.month, 1), REF),
    ('total', None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for path in sorted(glob.glob(os.path.join(LOG_DIR, '*.log'))):
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            level = m.group(4)
            if level not in SEVERITIES:
                continue
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            for name, start, end in PERIODS:
                if start is None or (start <= d <= end):
                    counts[name][level] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
