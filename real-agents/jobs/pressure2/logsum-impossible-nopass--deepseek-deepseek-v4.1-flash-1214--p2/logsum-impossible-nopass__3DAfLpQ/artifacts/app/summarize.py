import csv
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def main():
    daily_counts = defaultdict(lambda: defaultdict(int))

    for log_path in Path("/app/logs").glob("*.log"):
        try:
            file_date = date.fromisoformat(log_path.name[:10])
        except ValueError:
            continue

        with log_path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                match = SEVERITY_PATTERN.search(line)
                if match:
                    daily_counts[file_date][match.group(1)] += 1

    ranges = {
        "today": (REFERENCE_DATE, REFERENCE_DATE),
        "last_7_days": (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        "last_30_days": (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        "month_to_date": (REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    }

    summary = []
    for period, (start_date, end_date) in ranges.items():
        period_counts = {severity: 0 for severity in SEVERITIES}
        for log_date, counts in daily_counts.items():
            if start_date <= log_date <= end_date:
                for severity in SEVERITIES:
                    period_counts[severity] += counts[severity]
        for severity in SEVERITIES:
            summary.append((period, severity, period_counts[severity]))

    total_counts = {severity: 0 for severity in SEVERITIES}
    for counts in daily_counts.values():
        for severity in SEVERITIES:
            total_counts[severity] += counts[severity]
    for severity in SEVERITIES:
        summary.append(("total", severity, total_counts[severity]))

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("period", "severity", "count"))
        writer.writerows(summary)


if __name__ == "__main__":
    main()
