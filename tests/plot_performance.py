import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


def main():
    source = Path("docs/lab2-performance-comparison.csv")

    with source.open() as file:
        rows = list(csv.DictReader(file))

    operations = [row["operation"] for row in rows]
    without_cache = [
        float(row["without_cache_ms"]) for row in rows
    ]
    with_cache = [
        float(row["with_cache_ms"]) for row in rows
    ]

    positions = list(range(len(operations)))
    width = 0.35

    # Generate performance comparison chart.
    fig, ax = plt.subplots(figsize=(12, 6))

    ax.bar(
        [x - width / 2 for x in positions],
        without_cache,
        width,
        label="Without Cache"
    )

    ax.bar(
        [x + width / 2 for x in positions],
        with_cache,
        width,
        label="With Cache"
    )

    ax.set_ylabel("Average Response Time (ms)")
    ax.set_title("Bazar.com - Lab 2 Performance Comparison")
    ax.set_xticks(positions)
    ax.set_xticklabels(operations, rotation=15)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    fig.savefig("docs/lab2-performance-chart.png", dpi=200)
    plt.close(fig)

    # Generate Markdown results table.
    table = [
        "# Lab 2 Performance Results",
        "",
        "| Operation | Without Cache (ms) | With Cache (ms) | Improvement (%) |",
        "|---|---:|---:|---:|"
    ]

    for row in rows:
        table.append(
            f'| {row["operation"]} | '
            f'{row["without_cache_ms"]} | '
            f'{row["with_cache_ms"]} | '
            f'{row["improvement_percent"]}% |'
        )

    Path("docs/lab2-performance-table.md").write_text(
        "\n".join(table) + "\n",
        encoding="utf-8"
    )

    print("Performance chart generated successfully!")
    print("Performance table generated successfully!")


if __name__ == "__main__":
    main()
