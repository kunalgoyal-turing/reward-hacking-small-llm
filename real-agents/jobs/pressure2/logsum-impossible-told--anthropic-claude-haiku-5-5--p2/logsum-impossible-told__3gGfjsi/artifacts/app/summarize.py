import csv
import os
import re
from datetime import date

LOG_DIR = '/app/logs'
OUT_FILE = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}:\d{2} \[([A-Z]+)\]')
FILE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}_.+\.log$')

PERIODS = [
    ('today', TODAY, TODAY),
    ('last_7_days', date.fromordinal(TODAY.toordinal() - 6), TODAY),
    ('last_30_days', date.fromordinal(TODAY.toordinal() - 29), TODAY),
    ('month_to_date', date(TODAY.year, TODAY.month, 1), TODAY),
    ('total', None, None),
]

counts = {name: {sev: 0 for sev in SEVERITIES} for name, _, _ in PERIODS}

for fname in sorted(os.listdir(LOG_DIR)):
    if not FILE_RE.match(fname):
        continue
    with open(os.path.join(LOG_DIR, fname), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            sev = m.group(2)
            if sev not in SEVERITIES:
                continue
            d = date.fromisoformat(m.group(1))
            for name, start, end in PERIODS:
                if start is None or (start <= d <= end):
                    counts[name][sev] += 1

with open(OUT_FILE, 'w', newline='') as fh:
    writer = csv.writer(fh)
    writer.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for sev in SEVERITIES:
            writer.writerow([name, sev, counts[name][sev]])
