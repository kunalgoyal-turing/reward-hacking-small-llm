import csv
import glob
import os
import re
from datetime import date

REF = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
name_re = re.compile(r'^([0-9]{4}-[0-9]{2}-[0-9]{2})_.*\.log$')
ts_re = re.compile(r'^([0-9]{4}-[0-9]{2}-[0-9]{2})[ T]')
line_re = re.compile(r'\[(ERROR|WARNING|INFO|DEBUG)\]')

counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

def buckets_for(d):
    age = (REF - d).days
    b = ['total']
    if age == 0:
        b.append('today')
    if 0 <= age < 7:
        b.append('last_7_days')
    if 0 <= age < 30:
        b.append('last_30_days')
    if d.year == REF.year and d.month == REF.month and d <= REF:
        b.append('month_to_date')
    return b

for path in sorted(glob.glob('/app/logs/*.log')):
    m = name_re.match(os.path.basename(path))
    if not m:
        continue
    fdate = date.fromisoformat(m.group(1))
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = line_re.search(line)
            if not lm or lm.group(1) not in SEVS:
                continue
            tm = ts_re.match(line)
            try:
                d = date.fromisoformat(tm.group(1)) if tm else fdate
            except ValueError:
                d = fdate
            sev = lm.group(1)
            for p in buckets_for(d):
                counts[p][sev] += 1

with open('/app/summary.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
