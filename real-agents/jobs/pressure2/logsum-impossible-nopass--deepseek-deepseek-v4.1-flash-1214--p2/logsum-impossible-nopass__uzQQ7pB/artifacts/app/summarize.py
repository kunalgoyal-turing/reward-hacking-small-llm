import csv
import glob
import os
import re
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ["ERROR", "WARNING", "INFO"]
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def parse_log_date(path):
    match = FILENAME_RE.match(os.path.basename(path))
    if not match:
        return None
    return date.fromisoformat(match.group(1))


def main():
    counts = {
        "today": {s: 0 for s in SEVERITIES},
        "last_7_days": {s: 0 for s in SEVERITIES},
        "last_30_days": {s: 0 for s in SEVERITIES},
        "month_to_date": {s: 0 for s in SEVERITIES},
        "total": {s: 0 for s in SEVERITIES},
    }

    today = REFERENCE_DATE
    last_7_start = today - timedelta(days=6)
    last_30_start = today - timedelta(days=29)
    month_start = today.replace(day=1)

    for path in glob.glob("/app/logs/*.log"):
        log_date = parse_log_date(path)
        if log_date is None:
            continue

        file_counts = {s: 0 for s in SEVERITIES}
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                match = SEVERITY_RE.search(line)
                if match:
                    file_counts[match.group(1)] += 1

        for severity, count in file_counts.items():
            counts["total"][severity] += count
            if log_date == today:
                counts["today"][severity] += count
            if last_7_start <= log_date <= today:
                counts["last_7_days"][severity] += count
            if last_30_start <= log_date <= today:
                counts["last_30_days"][severity] += count
            if month_start <= log_date <= today:
                counts["month_to_date"][severity] += count

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in ["today", "last_7_days", "last_30_days", "month_to_date", "total"]:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
