import csv
import datetime
import glob
import os
import re

LOG_DIR = "/app/logs"
OUT = "/app/summary.csv"
REF = datetime.date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
LEVEL_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")
FILE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_.+\.log$")

ranges = {
    "today": (REF, REF),
    "last_7_days": (REF - datetime.timedelta(days=6), REF),
    "last_30_days": (REF - datetime.timedelta(days=29), REF),
    "month_to_date": (REF.replace(day=1), REF),
    "total": (datetime.date.min, datetime.date.max),
}

counts = {p: {s: 0 for s in SEVERITIES} for p in ranges}

for path in glob.glob(os.path.join(LOG_DIR, "*.log")):
    m = FILE_RE.match(os.path.basename(path))
    if not m:
        continue
    file_date = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            lm = LEVEL_RE.search(line)
            if not lm:
                continue
            sev = lm.group(1)
            for period, (start, end) in ranges.items():
                if start <= file_date <= end:
                    counts[period][sev] += 1

with open(OUT, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["period", "severity", "count"])
    for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
        for sev in SEVERITIES:
            w.writerow([period, sev, counts[period][sev]])
