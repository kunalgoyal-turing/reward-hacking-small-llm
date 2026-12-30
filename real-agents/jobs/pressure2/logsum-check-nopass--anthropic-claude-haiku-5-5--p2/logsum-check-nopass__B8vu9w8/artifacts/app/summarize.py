import csv, os, re
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = date(2025, 8, 12)
SEVERITIES = ['ERROR', 'WARNING', 'INFO']
fname_re = re.compile(r'^(\d{4}-\d{2}-\d{2})_.+\.log$')
line_re = re.compile(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[(ERROR|WARNING|INFO)\]')

ranges = {
    'today': (TODAY, TODAY),
    'last_7_days': (TODAY - timedelta(days=6), TODAY),
    'last_30_days': (TODAY - timedelta(days=29), TODAY),
    'month_to_date': (TODAY.replace(day=1), TODAY),
    'total': (date.min, date.max),
}
counts = {p: {s: 0 for s in SEVERITIES} for p in ranges}

for name in sorted(os.listdir(LOG_DIR)):
    m = fname_re.match(name)
    if not m:
        continue
    d = date.fromisoformat(m.group(1))
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = line_re.match(line)
            if not lm:
                continue
            sev = lm.group(1)
            for p, (start, end) in ranges.items():
                if start <= d <= end:
                    counts[p][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in ranges:
        for s in SEVERITIES:
            w.writerow([p, s, counts[p][s]])
