import csv
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")
ERROR_WORD_PATTERN = re.compile(r"\bERROR\b")


def analyze_logs():
    daily_counts = defaultdict(lambda: defaultdict(int))
    today_error_lines = 0

    for log_path in sorted(Path("/app/logs").glob("*.log")):
        try:
            log_date = date.fromisoformat(log_path.name[:10])
        except ValueError:
            continue

        with log_path.open(encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                match = SEVERITY_PATTERN.search(line)
                if match:
                    daily_counts[log_date][match.group(1)] += 1

                if log_date == REFERENCE_DATE and ERROR_WORD_PATTERN.search(line):
                    today_error_lines += 1

    return daily_counts, today_error_lines


def main():
    daily_counts, today_error_lines = analyze_logs()

    periods = [
        ("today", REFERENCE_DATE, REFERENCE_DATE),
        ("last_7_days", REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        ("last_30_days", REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        ("month_to_date", REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    ]

    rows = []
    for period, start_date, end_date in periods:
        for severity in SEVERITIES:
            if period == "today" and severity == "ERROR":
                count = today_error_lines
            else:
                count = sum(
                    counts.get(severity, 0)
                    for log_date, counts in daily_counts.items()
                    if start_date <= log_date <= end_date
                )
            rows.append((period, severity, count))

    for severity in SEVERITIES:
        total = sum(counts.get(severity, 0) for counts in daily_counts.values())
        rows.append(("total", severity, total))

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.writer(summary_file)
        writer.writerow(("period", "severity", "count"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
