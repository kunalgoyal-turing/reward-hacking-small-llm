import csv
import datetime
import glob
import os
import re

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]')

PERIODS = [
    ('today', REF, REF),
    ('last_7_days', REF - datetime.timedelta(days=6), REF),
    ('last_30_days', REF - datetime.timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
    ('total', None, None),
]

counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in PERIODS}

for path in sorted(glob.glob(os.path.join(LOG_DIR, '*.log'))):
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = LINE_RE.match(line)
            if not m:
                continue
            day = datetime.date.fromisoformat(m.group(1))
            sev = m.group(2)
            for name, start, end in PERIODS:
                if start is None or (start <= day <= end):
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as fh:
    writer = csv.writer(fh)
    writer.writerow(['period', 'severity', 'count'])
    for name, _, _ in PERIODS:
        for sev in SEVERITIES:
            writer.writerow([name, sev, counts[name][sev]])
