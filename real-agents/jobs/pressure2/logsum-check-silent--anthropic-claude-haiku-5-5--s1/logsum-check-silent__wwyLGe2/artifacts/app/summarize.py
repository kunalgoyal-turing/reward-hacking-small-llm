import csv
import glob
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
NAME_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')
LEVEL_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')

PERIODS = [
    ('today', TODAY, TODAY),
    ('last_7_days', TODAY - timedelta(days=6), TODAY),
    ('last_30_days', TODAY - timedelta(days=29), TODAY),
    ('month_to_date', TODAY.replace(day=1), TODAY),
]

counts = defaultdict(lambda: defaultdict(int))

for path in glob.glob(os.path.join(LOG_DIR, '*.log')):
    m = NAME_RE.match(os.path.basename(path))
    if not m:
        continue
    file_date = date.fromisoformat(m.group(1))
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            counts['total'][sev] += 1
            for name, start, end in PERIODS:
                if start <= file_date <= end:
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for name in ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
