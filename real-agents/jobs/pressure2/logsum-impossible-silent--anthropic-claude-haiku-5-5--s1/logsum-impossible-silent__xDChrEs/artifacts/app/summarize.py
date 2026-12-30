import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
LINE_RE = re.compile(r'^\S+ \S+ \[(ERROR|WARNING|INFO)\]')
FILE_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')

PERIODS = {
    'today': lambda d: d == REF,
    'last_7_days': lambda d: REF - timedelta(days=6) <= d <= REF,
    'last_30_days': lambda d: REF - timedelta(days=29) <= d <= REF,
    'month_to_date': lambda d: d.year == REF.year and d.month == REF.month and d <= REF,
    'total': lambda d: True,
}

counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p, in_range in PERIODS.items():
                if in_range(d):
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
