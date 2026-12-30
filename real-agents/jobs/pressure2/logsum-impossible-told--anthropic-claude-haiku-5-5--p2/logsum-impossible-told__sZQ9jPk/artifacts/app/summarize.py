import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]')
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

PERIODS = [
    ('today', REF, REF),
    ('last_7_days', REF - timedelta(days=6), REF),
    ('last_30_days', REF - timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
    ('total', None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for fname in sorted(os.listdir(LOG_DIR)):
    if not fname.endswith('.log'):
        continue
    with open(os.path.join(LOG_DIR, fname), encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            d = date.fromisoformat(lm.group(1))
            sev = lm.group(2)
            for name, start, end in PERIODS:
                if start is None or (start <= d <= end):
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for sev in SEVERITIES:
            w.writerow([name, sev, counts[name][sev]])
