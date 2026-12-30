import os
import re
import csv
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
LEVELS = ['ERROR', 'WARNING', 'INFO']

name_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')
level_re = re.compile(r'\[(ERROR|WARNING|INFO)\]')

periods = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {l: 0 for l in LEVELS} for p in periods}

for fn in sorted(os.listdir(LOG_DIR)):
    m = name_re.match(fn)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    in_today = d == TODAY
    in_7 = TODAY - timedelta(days=6) <= d <= TODAY
    in_30 = TODAY - timedelta(days=29) <= d <= TODAY
    in_mtd = d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    with open(os.path.join(LOG_DIR, fn), encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = level_re.search(line)
            if not lm:
                continue
            lvl = lm.group(1)
            counts['total'][lvl] += 1
            if in_today:
                counts['today'][lvl] += 1
            if in_7:
                counts['last_7_days'][lvl] += 1
            if in_30:
                counts['last_30_days'][lvl] += 1
            if in_mtd:
                counts['month_to_date'][lvl] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in periods:
        for l in LEVELS:
            w.writerow([p, l, counts[p][l]])
