import csv
import glob
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')
LINE_RE = re.compile(r'^\S+ \S+ \[(ERROR|WARNING|INFO)\]')

PERIODS = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
    ('total', None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for path in sorted(glob.glob(os.path.join(LOG_DIR, '*'))):
    m = FILE_RE.match(os.path.basename(path))
    if not m:
        continue
    file_date = date.fromisoformat(m.group(1))
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for name, start, end in PERIODS:
                if start is None or start <= file_date <= end:
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
