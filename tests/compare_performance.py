import csv
from pathlib import Path


def load_results(mode):
    path = Path(f"docs/lab2-performance-{mode}.csv")

    with path.open() as file:
        return {
            row["operation"]: float(row["average_ms"])
            for row in csv.DictReader(file)
        }


def main():
    enabled = load_results("enabled")
    disabled = load_results("disabled")

    if enabled.keys() != disabled.keys():
        raise ValueError("Benchmark operations do not match")

    output = Path("docs/lab2-performance-comparison.csv")

    with output.open("w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "operation",
            "without_cache_ms",
            "with_cache_ms",
            "improvement_percent"
        ])

        print("=== Performance Comparison ===")

        for operation in disabled:
            without = disabled[operation]
            with_cache = enabled[operation]

            improvement = (
                (without - with_cache) / without * 100
                if without > 0 else 0
            )

            writer.writerow([
                operation,
                without,
                with_cache,
                round(improvement, 2)
            ])

            print(f"{operation}: {improvement:.2f}%")

    print(f"Comparison saved to {output}")


if __name__ == "__main__":
    main()
