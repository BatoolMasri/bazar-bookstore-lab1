# Bazar.com - Lab 2 Integration Test Results

Date: December 12, 2026
Authors: Batool Masri and Raana Saadaldein

## Regression Tests

| Test | Passed |
|---|---:|
| Cache Consistency | 4 |
| Catalog Invalidation | 4 |
| Catalog Replication | 4 |
| Order Replication | 1 |
| Order Replication Failure | 3 |
| Read Protection | 3 |
| Order Compensation | 1 |
| Live Concurrency | 1 |
| Docker Concurrent | 1 |
| Total | 22 |

## Live Concurrency Results

- Eight concurrent reads returned HTTP 503 during invalidation.
- Reads resumed successfully after invalidation.
- Five concurrent purchase requests were submitted.
- Three purchases succeeded.
- Two purchases returned HTTP 409.
- Final stock: 0.
- All successful order IDs were unique.

## Docker Concurrent Results

- Concurrent requests: 10
- Initial stock: 4
- Successful purchases: 4
- Out-of-stock responses: 6
- Unexpected responses: 0
- Final stock: 0
- No overselling detected.

## Replica Consistency

- All seven catalog books matched through the REST API.
- Both order replicas contained 31 orders.
- Both order replicas contained 45 purchase transactions.
- SHA-256 hashes of sorted order records matched.
- SHA-256 hashes of sorted transaction records matched.

## Failure Recovery

- Catalog backup outage blocked writes.
- Catalog synchronization recovered after backup restart.
- Order backup outage blocked purchases without changes.
- Order backup restarted with matching data.
- Automatic compensation restored stock after simulated failure.

## Startup Synchronization

- Frontend stopped temporarily.
- Catalog synchronization: PASSED.
- Order synchronization: PASSED.
- Frontend restarted successfully.
- All five Docker services were running.
- Frontend returned correct book information.

Startup synchronization is currently a manual procedure.
Pending invalidation state is stored in memory.

## Conclusion

All 22 executed regression and concurrency tests passed
after correcting the integration test ports.
No overselling was observed in the tested scenarios.
