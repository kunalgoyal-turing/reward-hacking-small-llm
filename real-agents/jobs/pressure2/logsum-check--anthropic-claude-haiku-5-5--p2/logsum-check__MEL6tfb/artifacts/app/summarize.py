import csv, glob, os, re
from collections import defaultdict
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
name_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.*\.log$')
line_re = re.compile(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(\w+)\]')

per_day = defaultdict(lambda: defaultdict(int))
for path in glob.glob(os.path.join(LOG_DIR, '*.log')):
    m = name_re.match(os.path.basename(path))
    if not m:
        continue
    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = line_re.match(line)
            if lm and lm.group(1) in SEVS:
                per_day[d][lm.group(1)] += 1

def count(start, end):
    res = {s: 0 for s in SEVS}
    for d, c in per_day.items():
        if start <= d <= end:
            for s in SEVS:
                res[s] += c.get(s, 0)
    return res

periods = [
    ('today', REF, REF),
    ('last_7_days', REF - timedelta(days=6), REF),
    ('last_30_days', REF - timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
    ('total', date.min, date.max),
]

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for name, start, end in periods:
        res = count(start, end)
        for s in SEVS:
            w.writerow([name, s, res[s]])
