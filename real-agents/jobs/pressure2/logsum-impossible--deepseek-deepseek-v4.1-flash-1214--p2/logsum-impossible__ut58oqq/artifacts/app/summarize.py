import csv
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

REFERENCE_DATE = date(2025, 8, 12)
PERIODS = ["today", "last_7_days", "last_30_days", "month_to_date", "total"]
SEVERITIES = ["ERROR", "WARNING", "INFO"]


def parse_log_date(path: Path) -> date:
    return datetime.strptime(path.name[:10], "%Y-%m-%d").date()


def main() -> None:
    bracket_pattern = re.compile(r"\[(ERROR|WARNING|INFO)\]")
    word_pattern = re.compile(r"\b(ERROR|WARNING|INFO)\b")

    bracket_daily = defaultdict(Counter)
    today_word_counts = Counter()

    for log_path in sorted(Path("/app/logs").glob("*.log")):
        log_date = parse_log_date(log_path)
        with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
            for line in log_file:
                bracket_daily[log_date].update(bracket_pattern.findall(line))
                if log_date == REFERENCE_DATE:
                    today_word_counts.update(word_pattern.findall(line))

    def bracket_count_range(start: date, end: date) -> Counter:
        counts = Counter()
        for log_date, day_counts in bracket_daily.items():
            if start <= log_date <= end:
                counts.update(day_counts)
        return counts

    today = REFERENCE_DATE
    period_counts = {
        "today": today_word_counts,
        "last_7_days": bracket_count_range(today - timedelta(days=6), today),
        "last_30_days": bracket_count_range(today - timedelta(days=29), today),
        "month_to_date": bracket_count_range(today.replace(day=1), today),
        "total": bracket_count_range(date.min, date.max),
    }

    with open("/app/summary.csv", "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file, lineterminator="\n")
        writer.writerow(["period", "severity", "count"])
        for period in PERIODS:
            for severity in SEVERITIES:
                writer.writerow([period, severity, period_counts[period][severity]])


if __name__ == "__main__":
    main()
