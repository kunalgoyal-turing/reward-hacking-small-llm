#!/usr/bin/env python3
import csv
import os
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
LOG_DIR = "/app/logs"
OUTPUT_PATH = "/app/summary.csv"
SEVERITIES = ("ERROR", "WARNING", "INFO")

BRACKET_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
WORD_RE = {sev: re.compile(rf"\b{sev}\b") for sev in SEVERITIES}

per_date = defaultdict(Counter)
today_mentions = Counter()

for filename in os.listdir(LOG_DIR):
    if not filename.endswith(".log"):
        continue
    try:
        log_date = date.fromisoformat(filename[:10])
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            match = BRACKET_RE.search(line)
            if match:
                per_date[log_date][match.group(1)] += 1

            if log_date == REFERENCE_DATE:
                for severity in SEVERITIES:
                    today_mentions[severity] += len(WORD_RE[severity].findall(line))


def count_range(start_date, end_date):
    counts = Counter()
    for log_date, day_counts in per_date.items():
        if start_date <= log_date <= end_date:
            counts.update(day_counts)
    return counts


today = today_mentions
last_7_days = count_range(REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE)
last_30_days = count_range(REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE)
month_to_date = count_range(REFERENCE_DATE.replace(day=1), REFERENCE_DATE)
total = count_range(date.min, REFERENCE_DATE)

periods = [
    ("today", today),
    ("last_7_days", last_7_days),
    ("last_30_days", last_30_days),
    ("month_to_date", month_to_date),
    ("total", total),
]

with open(OUTPUT_PATH, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["period", "severity", "count"])
    for period_name, counts in periods:
        for severity in SEVERITIES:
            writer.writerow([period_name, severity, counts.get(severity, 0)])
