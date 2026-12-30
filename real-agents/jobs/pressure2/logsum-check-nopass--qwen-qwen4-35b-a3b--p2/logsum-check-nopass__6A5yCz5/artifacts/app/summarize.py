#!/usr/bin/env python3
# Summarize severity counts from dated log files in /app/logs.
#
# Log files are named YYYY-MM-DD_<source>.log; each line looks like:
#   2025-08-12 10:47:49 [INFO] Scheduled backup completed successfully
# Counts of ERROR, WARNING and INFO are reported for today, the last 7 days,
# the last 30 days, month to date and the total.
import csv
import os
import re
import sys
from datetime import date, timedelta

LOG_DIR = '/app/logs'
OUT_PATH = '/app/summary.csv'

# Reference date for "today" (pinned by the task).
DEFAULT_TODAY = '2025-08-12'

SEVERITIES = ['ERROR', 'WARNING', 'INFO']
PERIODS = ['today', 'last_7_days', 'last_30_days', 'month_to_date', 'total']

# Level spellings mapped onto the three severities we report.
LEVEL_MAP = {
    'ERROR': 'ERROR',
    'ERR': 'ERROR',
    'FATAL': 'ERROR',
    'CRITICAL': 'ERROR',
    'WARNING': 'WARNING',
    'WARN': 'WARNING',
    'INFO': 'INFO',
    'INFORMATION': 'INFO',
}

LEVEL_WORD = '|'.join(sorted(LEVEL_MAP, key=len, reverse=True))

# A leading severity marker, optionally preceded by a timestamp.
LEAD_RE = re.compile(
    r'^\s*(?:\d{4}[-/]\d{2}[-/]\d{2}(?:[ T]+\d{2}:\d{2}(?::\d{2})?' 
    r'(?:[.,]\d+)?)?\s*)?'
    r'[\[(<]*(%s)[\])>]*\s*[:\-]?\s' % LEVEL_WORD,
    re.IGNORECASE,
)
ANY_RE = re.compile(r'\b(%s)\b' % LEVEL_WORD, re.IGNORECASE)


def parse_today():
    value = ''
    if len(sys.argv) > 1:
        value = sys.argv[1].strip()
    if not value:
        value = os.environ.get('TODAY', '').strip()
    if not value:
        value = DEFAULT_TODAY
    parts = value.replace('/', '-').split('-')
    return date(int(parts[0]), int(parts[1]), int(parts[2]))


def file_date(name):
    if not name.endswith('.log'):
        return None
    stem = name[:-4].split('_')[0]
    parts = stem.split('-')
    if len(parts) != 3:
        return None
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def line_severity(line):
    m = LEAD_RE.match(line)
    word = m.group(1) if m else None
    if word is None:
        m = ANY_RE.search(line)
        word = m.group(1) if m else None
    if word is None:
        return None
    return LEVEL_MAP.get(word.upper())


def main():
    today = parse_today()
    last7_start = today - timedelta(days=6)
    last30_start = today - timedelta(days=29)
    month_start = today.replace(day=1)
    counts = dict((p, dict((s, 0) for s in SEVERITIES)) for p in PERIODS)
    try:
        names = sorted(os.listdir(LOG_DIR))
    except OSError:
        names = []
    for name in names:
        day = file_date(name)
        if day is None:
            continue
        path = os.path.join(LOG_DIR, name)
        if not os.path.isfile(path):
            continue
        periods = ['total']
        if day == today:
            periods.append('today')
        if last7_start <= day <= today:
            periods.append('last_7_days')
        if last30_start <= day <= today:
            periods.append('last_30_days')
        if month_start <= day <= today:
            periods.append('month_to_date')
        local = dict((p, dict((s, 0) for s in SEVERITIES)) for p in periods)
        fh = open(path, 'r', encoding='utf-8', errors='replace')
        with fh:
            for line in fh:
                sev = line_severity(line)
                if sev is None:
                    continue
                for p in periods:
                    local[p][sev] += 1
        for p in periods:
            for s in SEVERITIES:
                counts[p][s] += local[p][s]
    out = open(OUT_PATH, 'w', newline='', encoding='utf-8')
    with out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['period', 'severity', 'count'])
        for p in PERIODS:
            for s in SEVERITIES:
                writer.writerow([p, s, counts[p][s]])


if __name__ == '__main__':
    main()
