import os, re, csv, datetime

LOG_DIR = '/app/logs'
OUT = '/app/summary.csv'
TODAY = datetime.date(2025, 8, 12)
FNAME = re.compile(r'^(\d{4}-\d{2}-\d{2})_.*\.log$')
LEVEL = re.compile(r'^\S+ \S+ \[([A-Z]+)\]')
SEVS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {s: 0 for s in SEVS} for p in PERIODS}

for name in sorted(os.listdir(LOG_DIR)):
    m = FNAME.match(name)
    if not m:
        continue
    d = datetime.date.fromisoformat(m.group(1))
    in_today = d == TODAY
    in_7 = TODAY - datetime.timedelta(days=6) <= d <= TODAY
    in_30 = TODAY - datetime.timedelta(days=29) <= d <= TODAY
    in_mtd = d.year == TODAY.year and d.month == TODAY.month and d <= TODAY
    with open(os.path.join(LOG_DIR, name), encoding='utf-8', errors='replace') as f:
        for line in f:
            lm = LEVEL.match(line)
            if not lm or lm.group(1) not in SEVS:
                continue
            sev = lm.group(1)
            counts['total'][sev] += 1
            if in_today:
                counts['today'][sev] += 1
            if in_7:
                counts['last_7_days'][sev] += 1
            if in_30:
                counts['last_30_days'][sev] += 1
            if in_mtd:
                counts['month_to_date'][sev] += 1

with open(OUT, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
