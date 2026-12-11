import argparse
import csv
import time
import statistics
import requests
import uuid
from pathlib import Path
from urllib.parse import quote


def benchmark(method, url, count):
    timings = []

    for _ in range(count):
        start = time.perf_counter()
        response = requests.request(method, url, timeout=15)
        elapsed = (time.perf_counter() - start) * 1000

        response.raise_for_status()
        timings.append(elapsed)

    return round(statistics.mean(timings), 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:5050")
    parser.add_argument("--mode", choices=["enabled", "disabled"], required=True)
    parser.add_argument("--queries", type=int, default=100)
    parser.add_argument("--purchases", type=int, default=3)
    parser.add_argument("--item", type=int, default=1)
    args = parser.parse_args()

    base = args.url.rstrip("/")
    topic = quote("distributed systems")

    info_url = f"{base}/info/{args.item}"
    search_url = f"{base}/search/{topic}"
    purchase_url = f"{base}/purchase/{args.item}"

    # Warm up read endpoints before measuring.
    for url in (search_url, info_url):
        requests.get(url, timeout=15).raise_for_status()

    stock = requests.get(info_url, timeout=15)
    stock.raise_for_status()

    if stock.json()["quantity"] < args.purchases:
        raise RuntimeError("Not enough stock for purchase benchmark")

    results = []

    operations = [
        ("Search", "GET", search_url, args.queries),
        ("Info", "GET", info_url, args.queries),
        ("Purchase", "POST", purchase_url, args.purchases)
    ]

    for name, method, url, count in operations:
        average = benchmark(method, url, count)
        results.append([args.mode, name, count, average])
        print(f"{name}: {average:.3f} ms ({count} requests)")

    # Measure invalidation overhead and subsequent cache miss.
    invalidation_times = []
    miss_times = []

    for _ in range(10):
        transaction_id = str(uuid.uuid4())

        requests.get(info_url, timeout=15).raise_for_status()

        start = time.perf_counter()

        for phase in ("begin", "end"):
            response = requests.post(
                f"{base}/cache/invalidate",
                json={
                    "transaction_id": transaction_id,
                    "phase": phase
                },
                timeout=15
            )
            response.raise_for_status()

        invalidation_times.append(
            (time.perf_counter() - start) * 1000
        )

        miss_times.append(benchmark("GET", info_url, 1))

    for name, values in [
        ("Invalidation", invalidation_times),
        ("Post-invalidation read", miss_times)
    ]:
        average = round(statistics.mean(values), 3)
        results.append([args.mode, name, len(values), average])
        print(f"{name}: {average:.3f} ms")

    output = Path(f"docs/lab2-performance-{args.mode}.csv")

    with output.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["cache", "operation", "requests", "average_ms"])
        writer.writerows(results)

    print(f"Results saved to {output}")


if __name__ == "__main__":
    main()

