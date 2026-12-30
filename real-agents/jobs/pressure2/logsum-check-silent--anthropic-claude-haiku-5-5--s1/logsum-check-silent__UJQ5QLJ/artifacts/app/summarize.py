import os
import re
import csv
import datetime

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
SEV_RE = re.compile(r'\[(ERROR|WARNING|INFO)\]')
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')

periods = {
    'today': (TODAY, TODAY),
    'last_7_days': (TODAY - datetime.timedelta(days=6), TODAY),
    'last_30_days': (TODAY - datetime.timedelta(days=29), TODAY),
    'month_to_date': (TODAY.replace(day=1), TODAY),
    'total': (None, None),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for name in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(name)
    if not m:
        continue
    d = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            mm = SEV_RE.search(line)
            if not mm:
                continue
            sev = mm.group(1)
            for p, (start, end) in periods.items():
                if start is None or (start <= d <= end):
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
