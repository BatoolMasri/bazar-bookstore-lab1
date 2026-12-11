# Bazar.com — Lab 2: Verified Test Results

Date: 11 December 2026 | Branch: `raana-lab2` | Commit: `d44b813`

## Live Docker tests

| Test | Observed result | Status |
|---|---|---|
| Price update | $40 to $45; BEGIN/END acknowledged; MISS then HIT | PASS |
| Purchase invalidation | Order 13; stock 4 to 3; price restored to $40 | PASS |
| Concurrent read gate | Eight HTTP 503 responses during a synthetic invalidation; reads recovered | PASS |
| Concurrent purchases | Five requests: three HTTP 200, two HTTP 409 | PASS |
| Overselling prevention | Stock 3 to 0; unique order IDs 14, 15, 16 | PASS |
| Order replica equality | Both replicas contained 16 orders; combined table hashes matched | PASS |
| Frontend outage | Catalog update to $55 rejected with HTTP 503; price remained $40 and stock 0 | PASS |
| Frontend restart | Reads returned price $40 and stock 0; all four services running | PASS |

Replica equality was checked over sorted rows from `orders` and `purchase_transactions`, not raw database files. Both replicas returned:

```text
Orders: 16
81a0267bc6b23a22496a31363dfb37ec9773da54c9132264b3602a7e04092ec4
```

## Regression results

| Suite | Passed |
|---|---:|
| test_cache_consistency.py | 4/4 |
| test_read_protection.py | 3/3 |
| test_catalog_invalidation.py | 4/4 |
| test_order_replication_failure.py | 3/3 |
| test_order_compensation.py | 1/1 |
| Total | 15/15 |

Python compilation and `docker compose config --quiet` completed without errors. The compensation test deliberately produced HTTP 500, restored stock from 5 to 5, recorded a compensated transaction and saved zero orders.

## Reproduction

```cmd
python -m py_compile frontend\app.py frontend\cache.py catalog\app.py order\app.py
python -m unittest discover -s tests -p "test_cache_consistency.py" -v
python tests\test_read_protection.py
python tests\test_catalog_invalidation.py
python tests\test_order_replication_failure.py
python tests\test_order_compensation.py
docker compose config --quiet
```

The live concurrency test (`python tests\test_live_concurrency.py`) requires three available copies of book 1 and consumes them through real purchases. Use a controlled test database or deliberately prepare stock before repeating. Do not retry uncertain purchase outcomes automatically.

## Scope

These results qualify the tested four-service configuration. The post-write failure tests use simulated failures; they do not prove recovery from all live network failures. Final catalog replica synchronization and cache performance comparisons are pending. No performance numbers are claimed here.
