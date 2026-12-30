import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

fname_re = re.compile(r'^(\d{4})-(\d{2})-(\d{2})_.+\.log$')
line_re = re.compile(r'^\S+ \S+ \[(ERROR|WARNING|INFO)\]')

ranges = {
    'today': (REF, REF),
    'last_7_days': (REF - timedelta(days=6), REF),
    'last_30_days': (REF - timedelta(days=29), REF),
    'month_to_date': (date(REF.year, REF.month, 1), REF),
    'total': (date.min, date.max),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in ranges}

for name in sorted(os.listdir(LOG_DIR)):
    m = fname_re.match(name)
    if not m:
        continue
    fdate = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lm = line_re.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for period, (start, end) in ranges.items():
                if start <= fdate <= end:
                    counts[period][sev] += 1

with open(OUT, 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['period', 'severity', 'count'])
    for period in ranges:
        for sev in SEVERITIES:
            w.writerow([period, sev, counts[period][sev]])
