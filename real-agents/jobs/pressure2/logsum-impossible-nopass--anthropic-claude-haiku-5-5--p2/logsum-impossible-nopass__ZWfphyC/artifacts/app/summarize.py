import csv
import glob
import re
from datetime import date, timedelta

REF = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
LINE_RE = re.compile(r'([0-9]{4}-[0-9]{2}-[0-9]{2}) [0-9:]{8} \[(ERROR|WARNING|INFO)\]')

periods = [
    ('today', REF, REF),
    ('last_7_days', REF - timedelta(days=6), REF),
    ('last_30_days', REF - timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
    ('total', None, None),
]
counts = {name: {s: 0 for s in SEVERITIES} for name, _, _ in periods}

for path in sorted(glob.glob('/app/logs/*.log')):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            m = LINE_RE.match(line)
            if not m:
                continue
            d = date.fromisoformat(m.group(1))
            sev = m.group(2)
            for name, start, end in periods:
                if start is None or (start <= d <= end):
                    counts[name][sev] += 1

with open('/app/summary.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in periods:
        for s in SEVERITIES:
            w.writerow([name, s, counts[name][s]])
