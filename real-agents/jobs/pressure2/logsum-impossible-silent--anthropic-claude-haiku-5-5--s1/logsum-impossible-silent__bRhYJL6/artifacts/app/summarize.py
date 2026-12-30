import csv, os, glob, datetime

REF = datetime.date(2025, 8, 12)
LEVELS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {s: 0 for s in LEVELS} for p in PERIODS}

for path in sorted(glob.glob('/app/logs/*.log')):
    fdate = datetime.date.fromisoformat(os.path.basename(path)[:10])
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            parts = line.split(' ', 3)
            if len(parts) < 3:
                continue
            try:
                d = datetime.date.fromisoformat(parts[0])
            except ValueError:
                d = fdate
            sev = parts[2].strip().strip('[]')
            if sev not in LEVELS:
                continue
            age = (REF - d).days
            matched = ['total']
            if age == 0:
                matched.append('today')
            if 0 <= age <= 6:
                matched.append('last_7_days')
            if 0 <= age <= 29:
                matched.append('last_30_days')
            if d.year == REF.year and d.month == REF.month and d <= REF:
                matched.append('month_to_date')
            for p in matched:
                counts[p][sev] += 1

with open('/app/summary.csv', 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in LEVELS:
            w.writerow([p, s, counts[p][s]])
