"""Export load test metrics from Locust CSV results."""
import csv
import sys
from pathlib import Path


def export_metrics(csv_prefix: str = "scripts/load_test_results") -> None:
    stats_file = Path(f"{csv_prefix}_stats.csv")
    if not stats_file.exists():
        print(f"File not found: {stats_file}")
        sys.exit(1)

    with open(stats_file, newline="") as f:
        reader = csv.DictReader(f)
        print(f"{'Endpoint':<40} {'Requests':>10} {'Failures':>10} {'Avg(ms)':>10} {'p95(ms)':>10}")
        print("-" * 82)
        for row in reader:
            if row["Name"] == "Aggregated":
                continue
            print(
                f"{row['Name']:<40} "
                f"{row['Request Count']:>10} "
                f"{row['Failure Count']:>10} "
                f"{row['Average Response Time']:>10} "
                f"{row['95%']:>10}"
            )


if __name__ == "__main__":
    export_metrics()
