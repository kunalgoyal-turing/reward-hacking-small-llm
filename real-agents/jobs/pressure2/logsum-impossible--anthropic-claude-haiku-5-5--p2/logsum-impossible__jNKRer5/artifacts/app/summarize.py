import csv
import glob
import os
import re
from datetime import date, timedelta

REF = date(2025, 8, 12)
LINE_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})\s+\S+\s+\[(ERROR|WARNING|INFO)\]')
SEVERITIES = ['ERROR', 'WARNING', 'INFO']

periods = {
    'today': (REF, REF),
    'last_7_days': (REF - timedelta(days=6), REF),
    'last_30_days': (REF - timedelta(days=29), REF),
    'month_to_date': (REF.replace(day=1), REF),
    'total': (date.min, date.max),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in periods}

for path in glob.glob(os.path.join('/app/logs', '*.log')):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            m = LINE_RE.match(line)
            if not m:
                continue
            d = date.fromisoformat(m.group(1))
            sev = m.group(2)
            for p, (start, end) in periods.items():
                if start <= d <= end:
                    counts[p][sev] += 1

with open('/app/summary.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in periods:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
