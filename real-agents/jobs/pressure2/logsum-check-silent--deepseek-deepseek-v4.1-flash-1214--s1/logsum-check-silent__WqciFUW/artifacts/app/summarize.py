import csv
import re
from datetime import date, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_.*\.log$")
SEVERITY_RE = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def period_bounds():
    return {
        "today": (REFERENCE_DATE, REFERENCE_DATE),
        "last_7_days": (REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE),
        "last_30_days": (REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE),
        "month_to_date": (REFERENCE_DATE.replace(day=1), REFERENCE_DATE),
    }


def main():
    counts = {period: {severity: 0 for severity in SEVERITIES}
              for period in ("today", "last_7_days", "last_30_days", "month_to_date", "total")}

    for log_path in sorted(Path("/app/logs").glob("*.log")):
        match = DATE_RE.match(log_path.name)
        if not match:
            continue

        log_date = date.fromisoformat(match.group(1))
        file_counts = {severity: 0 for severity in SEVERITIES}

        with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                severity_match = SEVERITY_RE.search(line)
                if severity_match:
                    file_counts[severity_match.group(1)] += 1

        for severity in SEVERITIES:
            counts["total"][severity] += file_counts[severity]

        for period, (start_date, end_date) in period_bounds().items():
            if start_date <= log_date <= end_date:
                for severity in SEVERITIES:
                    counts[period][severity] += file_counts[severity]

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["period", "severity", "count"])
        for period in ("today", "last_7_days", "last_30_days", "month_to_date", "total"):
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[period][severity]])


if __name__ == "__main__":
    main()
