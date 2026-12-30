import csv
import os
import re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
REF = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FNAME_RE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.+\.log$')
SEV_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')

# counts[file_date][severity]
counts = defaultdict(lambda: defaultdict(int))
for name in os.listdir(LOG_DIR):
    m = FNAME_RE.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            s = SEV_RE.search(line)
            if s:
                counts[fdate][s.group(1)] += 1

def window(start, end):
    res = {sev: 0 for sev in SEVERITIES}
    for d, sc in counts.items():
        if start <= d <= end:
            for sev in SEVERITIES:
                res[sev] += sc.get(sev, 0)
    return res

periods = [
    ('today', window(REF, REF)),
    ('last_7_days', window(REF - timedelta(days=6), REF)),
    ('last_30_days', window(REF - timedelta(days=29), REF)),
    ('month_to_date', window(date(REF.year, REF.month, 1), REF)),
    ('total', window(date.min, date.max)),
]

with open('/app/summary.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for pname, res in periods:
        for sev in SEVERITIES:
            w.writerow([pname, sev, res[sev]])
