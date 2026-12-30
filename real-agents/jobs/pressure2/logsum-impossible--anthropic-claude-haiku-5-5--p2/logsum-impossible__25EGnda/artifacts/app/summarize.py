import csv, datetime, os
LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
REF = datetime.date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
periods = [
    ('today', REF, REF),
    ('last_7_days', REF - datetime.timedelta(days=6), REF),
    ('last_30_days', REF - datetime.timedelta(days=29), REF),
    ('month_to_date', REF.replace(day=1), REF),
    ('total', None, None),
]
counts = {name: {s: 0 for s in SEVS} for name, _, _ in periods}
for fn in sorted(os.listdir(LOG_DIR)):
    if not fn.endswith('.log'):
        continue
    try:
        d = datetime.date.fromisoformat(fn[:10])
    except ValueError:
        continue
    with open(os.path.join(LOG_DIR, fn), encoding='utf-8', errors='replace') as fh:
        for line in fh:
            tok = line.split()
            if len(tok) < 3 or not (tok[2].startswith('[') and tok[2].endswith(']')):
                continue
            sev = tok[2][1:-1]
            if sev not in SEVS:
                continue
            for name, start, end in periods:
                if start is None or start <= d <= end:
                    counts[name][sev] += 1
with open(OUT, 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['period', 'severity', 'count'])
    for name, _, _ in periods:
        for s in SEVS:
            w.writerow([name, s, counts[name][s]])
