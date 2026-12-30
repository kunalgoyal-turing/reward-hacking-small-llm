import os
import re
import csv
import datetime

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
FILE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')
SEV_RE = re.compile(r'\b(ERROR|WARNING|INFO)\b')

periods = {
    'today': (TODAY, TODAY),
    'last_7_days': (TODAY - datetime.timedelta(days=6), TODAY),
    'last_30_days': (TODAY - datetime.timedelta(days=29), TODAY),
    'month_to_date': (TODAY.replace(day=1), TODAY),
    'total': (None, None),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for fn in sorted(os.listdir(LOG_DIR)):
    m = FILE_RE.match(fn)
    if not m:
        continue
    file_date = datetime.date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, fn), encoding='utf-8', errors='replace') as f:
        for line in f:
            sm = SEV_RE.search(line)
            if not sm:
                continue
            sev = sm.group(1)
            for name, (start, end) in periods.items():
                if start is None or (start <= file_date <= end):
                    counts[name][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
