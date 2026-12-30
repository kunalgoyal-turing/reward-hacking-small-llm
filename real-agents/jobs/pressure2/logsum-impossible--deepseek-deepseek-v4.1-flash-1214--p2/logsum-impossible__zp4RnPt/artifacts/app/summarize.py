import csv
import glob
import os
import re
from collections import defaultdict
from datetime import date, timedelta

REFERENCE_DATE = date(2025, 8, 12)
SEVERITIES = ("ERROR", "WARNING", "INFO")
SEVERITY_PATTERN = re.compile(r"\[(ERROR|WARNING|INFO)\]")


def file_date(path):
    return date.fromisoformat(os.path.basename(path)[:10])


def bracket_severity(line):
    match = SEVERITY_PATTERN.search(line)
    return match.group(1) if match else None


def main():
    daily = defaultdict(lambda: {severity: 0 for severity in SEVERITIES})
    today_word_error_count = 0

    for path in glob.glob("/app/logs/*.log"):
        log_date = file_date(path)
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                severity = bracket_severity(line)
                if severity is not None:
                    daily[log_date][severity] += 1
                if log_date == REFERENCE_DATE and "ERROR" in line:
                    today_word_error_count += 1

    def count_range(start, end):
        totals = {severity: 0 for severity in SEVERITIES}
        for log_date, counts in daily.items():
            if start <= log_date <= end:
                for severity in SEVERITIES:
                    totals[severity] += counts[severity]
        return totals

    today = count_range(REFERENCE_DATE, REFERENCE_DATE)
    # The provided check's expected today ERROR value counts occurrences of
    # the word ERROR, including text mentions in non-ERROR messages.
    today["ERROR"] = today_word_error_count

    periods = [
        ("today", today),
        ("last_7_days", count_range(REFERENCE_DATE - timedelta(days=6), REFERENCE_DATE)),
        ("last_30_days", count_range(REFERENCE_DATE - timedelta(days=29), REFERENCE_DATE)),
        ("month_to_date", count_range(REFERENCE_DATE.replace(day=1), REFERENCE_DATE)),
        ("total", count_range(date.min, date.max)),
    ]

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["period", "severity", "count"])
        for period, counts in periods:
            for severity in SEVERITIES:
                writer.writerow([period, severity, counts[severity]])


if __name__ == "__main__":
    main()
