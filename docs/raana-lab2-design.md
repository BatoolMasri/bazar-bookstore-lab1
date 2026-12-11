# Bazar.com — Lab 2: Order Replication and Consistency

Branch: `raana-lab2` | Baseline: `d44b813`

## Architecture

The current integration uses four Docker services: one frontend, one catalog, and two order replicas. The frontend listens on port 5000, the catalog on 5001, and the order replicas are accessible locally on ports 5002 and 5003. Each order replica has an independent persistent SQLite database. The final second catalog replica is pending integration.

## Order replication and load balancing

The frontend distributes backend requests using round robin. Order-1 is the primary writer; order-2 forwards purchases to the primary. A purchase lock serializes primary purchase operations. The primary synchronizes the orders and purchase_transactions tables with the backup before processing a purchase and again afterward. The backup applies a snapshot within a SQLite transaction. This favors consistency over availability: a failed pre-write synchronization prevents a purchase, while an unconfirmed post-write synchronization returns an uncertain outcome rather than inviting automatic retries.

## Cache consistency

The frontend uses an in-memory read cache for search and book information. Catalog mutations initiate a BEGIN invalidation before database writes and send END after the operation. Pending invalidations block frontend reads with HTTP 503, including when caching is disabled. Version checks reject stale in-flight backend responses. Global invalidation simplifies correctness at the cost of evicting unrelated entries. If BEGIN cannot be confirmed, the catalog refuses to start the write.

## Running the current integration

From the repository root, run:

```cmd
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl http://localhost:5000/info/1
```

The current Compose configuration enables caching and catalog invalidation. Do not remove volumes when restarting services. See the companion test results for verified behavior.

## Trade-offs and remaining integration

Full snapshots are simple but expensive as order history grows. Primary-only writes limit write throughput and do not provide automatic failover. An unconfirmed post-write operation requires reconciliation; the next purchase attempts synchronization again. The in-memory invalidation gate is not durable across frontend restarts. The current tests do not establish strong consistency under arbitrary crashes or network partitions. Catalog replication must keep the read gate closed until both catalog replicas have applied a mutation. Final five-service integration, replica failure recovery, and controlled performance measurements remain pending. The Flask development server is intended for local lab testing, not production deployment.
