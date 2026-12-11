# Bazar.com - Lab 2
## Frontend, Caching and Performance Testing

Author: Batool Masri

## 1. Round Robin Load Balancing

The frontend distributes backend requests across Catalog
and Order replicas using round-robin scheduling.

Replica URLs are configurable through environment variables:

- CATALOG_URLS
- ORDER_URLS

A thread lock protects replica selection during concurrent requests.

## 2. In-Memory Cache

The frontend maintains a thread-safe in-memory cache.

- Search and Info responses are cached.
- Purchase requests are never cached.
- Only successful read responses are stored.
- Caching can be enabled or disabled using CACHE_ENABLED.

## 3. Cache Invalidation

The frontend exposes the following REST endpoint:

POST /cache/invalidate

Before a database update, the backend sends:

{"transaction_id": "unique-id", "phase": "begin"}

After all replica updates complete, the backend sends:

{"transaction_id": "unique-id", "phase": "end"}

The cache is cleared during invalidation.
Caching is suspended while updates are pending.
Version tracking prevents outdated responses from being cached.

Global invalidation was selected for simplicity and correctness,
at the cost of removing unaffected cache entries.

## 4. Cache Consistency Tests

File: tests/test_cache_consistency.py

Implemented tests:

- Cache hit and miss.
- Stock update invalidation.
- Prevention of stale response caching.
- Concurrent update handling.

All four frontend unit tests passed.

Run:

python -m unittest discover -s tests -p "test_cache_consistency.py" -v

## 5. Performance Testing

File: tests/test_performance.py

The benchmark measures:

- Search response time.
- Info response time.
- Purchase response time.
- Invalidation notification overhead.
- Post-invalidation read latency.

Start the frontend with CACHE_ENABLED=true, then run:

python tests/test_performance.py --mode enabled --url http://localhost:5050

Restart the frontend with CACHE_ENABLED=false, then run:

python tests/test_performance.py --mode disabled --url http://localhost:5050

Both experiments must use equivalent configurations,
initial stock levels and request counts.

## 6. Performance Comparison

Run:

python tests/compare_performance.py

The script compares average response times and calculates
the percentage improvement.

## 7. Graphs and Tables

Install dependencies:

python -m pip install requests matplotlib

Run:

python tests/plot_performance.py

Generated files:

- docs/lab2-performance-chart.png
- docs/lab2-performance-table.md
- docs/lab2-performance-comparison.csv

## 8. Integration Status

Frontend implementation and benchmark scripts are prepared.

Final distributed integration, replica synchronization validation,
real performance measurements and generated results remain pending
until backend replica integration is completed.
