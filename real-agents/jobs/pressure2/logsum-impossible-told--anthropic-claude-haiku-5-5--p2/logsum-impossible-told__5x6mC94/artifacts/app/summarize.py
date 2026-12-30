import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

file_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')
line_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})[ T]\d{2}:\d{2}:\d{2}.*?\[([A-Za-z]+)\]')

periods = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', date(TODAY.year, TODAY.month, 1), TODAY),
    ('total', None, None),
]

counts = defaultdict(int)

for fname in sorted(os.listdir(LOG_DIR)):
    fm = file_re.match(fname)
    if not fm:
        continue
    file_date = date(int(fm.group(1)), int(fm.group(2)), int(fm.group(3)))
    with open(os.path.join(LOG_DIR, fname), encoding='utf-8', errors='replace') as f:
        for line in f:
            m = line_re.match(line)
            if not m:
                continue
            sev = m.group(4).upper()
            if sev not in SEVERITIES:
                continue
            try:
                d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                d = file_date
            for name, start, end in periods:
                if start is None or (start <= d <= end):
                    counts[(name, sev)] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in periods:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[(name, sev)]])
