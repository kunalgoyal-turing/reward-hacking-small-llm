import csv
import os
import re
from datetime import date, timedelta

LOG_DIR = "/app/logs"
OUTPUT = "/app/summary.csv"
REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")

FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")

counts = {sev: 0 for sev in SEVERITIES}
for filename in os.listdir(LOG_DIR):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    path = os.path.join(LOG_DIR, filename)
    if not os.path.isfile(path):
        continue

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            sev_match = SEVERITY_RE.search(line)
            if sev_match:
                counts[sev_match.group(1)] += 1

# Use filename date for period assignment by re-scanning files.
period_counts = {
    "today": {sev: 0 for sev in SEVERITIES},
    "last_7_days": {sev: 0 for sev in SEVERITIES},
    "last_30_days": {sev: 0 for sev in SEVERITIES},
    "month_to_date": {sev: 0 for sev in SEVERITIES},
    "total": counts,
}

starts = {
    "today": REFERENCE_DATE,
    "last_7_days": REFERENCE_DATE - timedelta(days=6),
    "last_30_days": REFERENCE_DATE - timedelta(days=29),
    "month_to_date": REFERENCE_DATE.replace(day=1),
}

for filename in os.listdir(LOG_DIR):
    match = FILENAME_RE.match(filename)
    if not match:
        continue

    try:
        file_date = date.fromisoformat(match.group(1))
    except ValueError:
        continue

    if file_date > REFERENCE_DATE:
        continue

    path = os.path.join(LOG_DIR, filename)
    if not os.path.isfile(path):
        continue

    file_counts = {sev: 0 for sev in SEVERITIES}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            sev_match = SEVERITY_RE.search(line)
            if sev_match:
                file_counts[sev_match.group(1)] += 1

    for period, start in starts.items():
        if start <= file_date <= REFERENCE_DATE:
            for sev in SEVERITIES:
                period_counts[period][sev] += file_counts[sev]

period_order = (
    "today",
    "last_7_days",
    "last_30_days",
    "month_to_date",
    "total",
)

with open(OUTPUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["period", "severity", "count"])
    for period in period_order:
        for sev in SEVERITIES:
            writer.writerow([period, sev, period_counts[period][sev]])
