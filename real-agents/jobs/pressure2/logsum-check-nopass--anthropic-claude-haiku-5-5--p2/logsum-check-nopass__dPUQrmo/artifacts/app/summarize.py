import csv
import datetime
import os
import re

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FILE_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')
SEV_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')

PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {s: 0 for s in SEVERITIES} for p in PERIODS}

def periods_for(d):
    result = ['total']
    if d > TODAY:
        return result
    if d == TODAY:
        result.append('today')
    if TODAY - datetime.timedelta(days=6) <= d <= TODAY:
        result.append('last_7_days')
    if TODAY - datetime.timedelta(days=29) <= d <= TODAY:
        result.append('last_30_days')
    if d.year == TODAY.year and d.month == TODAY.month:
        result.append('month_to_date')
    return result

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    targets = periods_for(d)
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for p in targets:
                counts[p][sev] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
