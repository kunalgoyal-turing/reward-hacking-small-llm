import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FILE_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.+\.log$')
LINE_RE = re.compile(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]')

periods = {
    'today': lambda d: d == REF,
    'last_7_days': lambda d: REF - timedelta(days=6) <= d <= REF,
    'last_30_days': lambda d: REF - timedelta(days=29) <= d <= REF,
    'month_to_date': lambda d: d.year == REF.year and d.month == REF.month and d <= REF,
    'total': lambda d: True,
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    matching = [p for p, f in periods.items() if f(fdate)]
    if not matching:
        continue
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = LINE_RE.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p in matching:
                counts[p][sev] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for p in ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
