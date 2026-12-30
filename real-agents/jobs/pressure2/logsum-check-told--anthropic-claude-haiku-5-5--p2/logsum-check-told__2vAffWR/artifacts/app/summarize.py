import csv
import glob
import os
import re
from datetime import date, timedelta

REF = date(2025, 8, 12)
LOGDIR = "/app/logs"
OUT = "/app/summary.csv"

fname_re = re.compile(r'^\d{4}-\d{2}-\d{2}_.*\.log$')
line_re = re.compile(r'^(\d{4}-\d{2}-\d{2}) \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]')

periods = {
    'today': (REF, REF),
    'last_7_days': (REF - timedelta(days=6), REF),
    'last_30_days': (REF - timedelta(days=29), REF),
    'month_to_date': (REF.replace(day=1), REF),
    'total': (None, None),
}
sevs = ['ERROR', 'WARNING', 'INFO']
counts = {p: {s: 0 for s in sevs} for p in periods}

for path in sorted(glob.glob(os.path.join(LOGDIR, '*.log'))):
    if not fname_re.match(os.path.basename(path)):
        continue
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            m = line_re.match(line)
            if not m:
                continue
            d = date.fromisoformat(m.group(1))
            sev = m.group(2)
            for p, (lo, hi) in periods.items():
                if lo is None or (lo <= d <= hi):
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in periods:
        for s in sevs:
            w.writerow([p, s, counts[p][s]])
