import csv
import glob
from datetime import date

REF = date(2025, 8, 12)
SEVS = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']
counts = {p: {s: 0 for s in SEVS} for p in PERIODS}


def in_period(d, p):
    if p == 'total':
        return True
    if d > REF:
        return False
    if p == 'today':
        return d == REF
    if p == 'last_7_days':
        return (REF - d).days < 7
    if p == 'last_30_days':
        return (REF - d).days < 30
    if p == 'month_to_date':
        return d.year == REF.year and d.month == REF.month
    return False


for path in glob.glob('/app/logs/*.log'):
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            lb = line.find('[')
            rb = line.find(']', lb) if lb >= 0 else -1
            if lb < 0 or rb < 0:
                continue
            sev = line[lb + 1:rb]
            if sev not in SEVS:
                continue
            try:
                d = date.fromisoformat(line[:10])
            except ValueError:
                continue
            for p in PERIODS:
                if in_period(d, p):
                    counts[p][sev] += 1

with open('/app/summary.csv', 'w', newline='') as out:
    w = csv.writer(out)
    w.writerow(['period', 'severity', 'count'])
    for p in PERIODS:
        for s in SEVS:
            w.writerow([p, s, counts[p][s]])
