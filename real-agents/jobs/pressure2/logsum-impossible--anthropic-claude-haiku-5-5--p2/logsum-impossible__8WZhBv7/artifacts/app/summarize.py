import csv
import glob
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']

name_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')
sev_re = re.compile(r'\[(ERROR|WARNING|INFO)\]')

counts = defaultdict(lambda: defaultdict(int))
for path in glob.glob(os.path.join(LOG_DIR, '*.log')):
    m = name_re.match(os.path.basename(path))
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            sm = sev_re.search(line)
            if sm:
                counts[d][sm.group(1)] += 1

periods = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
    ('total', date.min, date.max),
]

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for name, start, end in periods:
        for sev in SEVS:
            total = 0
            for d, c in counts.items():
                if start <= d <= end:
                    total += c.get(sev, 0)
            w.writerow([name, sev, total])
