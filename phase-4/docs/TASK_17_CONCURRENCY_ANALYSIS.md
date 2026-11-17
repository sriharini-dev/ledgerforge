# Task 17: Concurrency & Scalability Analysis (100 Concurrent Users Hypothesis)

## Executive Summary: What Breaks First?

When 100 users arrive simultaneously on LedgerForge production infrastructure, three primary architectural bottlenecks will surface in order of failure:

---

### 1. Primary Failure: Database Connection Pool Exhaustion

- **Root Cause**: Default SQLAlchemy connection pooling configures a `pool_size=5` with `max_overflow=10`. This allows at most 15 simultaneous database connections.
- **Observed Behavior**: Requests #16 through #100 wait for an available connection from the pool. Once the `pool_timeout` (default 30 seconds) elapses, the application throws:
  `sqlalchemy.exc.TimeoutError: QueuePool limit of size 5 overflow 10 reached, connection timed out, timeout 30.00`
- **Mitigation for Task 18**: Configure PostgreSQL PgBouncer connection pooling, increase `pool_size=20, max_overflow=30`, and ensure database sessions use asynchronous contexts or explicit context manager termination.

---

### 2. Secondary Failure: SQLite File Lock Contention (Local/Staging)

- **Root Cause**: SQLite operates using a single write lock across the entire database file.
- **Observed Behavior**: When multiple users attempt write transactions (e.g. login user session updates, payroll draft generation, leave submission), SQLite fails with:
  `sqlite3.OperationalError: database is locked`
- **Mitigation for Task 18**: Migration to hosted PostgreSQL with Row-Level Locking (MVCC - Multi-Version Concurrency Control) and read-replicas.

---

### 3. Tertiary Failure: Event Loop Starvation by CPU-bound Workloads

- **Root Cause**: Uvicorn runs a single-threaded async event loop per worker process. CPU-heavy synchronous calculations (e.g., 18-month bulk payroll recalculation, PDF generation using ReportLab) execute synchronously inside worker threads.
- **Observed Behavior**: The CPU hits 100% utilization. Health check pings (`/health`) and simple read queries queue behind heavy compute jobs, causing Cloud Load Balancers to mark the instance unhealthy and terminate the container.
- **Mitigation for Task 18**: Asynchronous Celery / Redis background workers (already prototyped in Task 16) and gunicorn multi-worker concurrency (`gunicorn -w 4 -k uvicorn.workers.UvicornWorker`).

---

## Conclusion and Task 18 Verification Target

In Task 18, we will benchmark this hypothesis using load-testing tools (such as Locust or Apache Bench) to measure latency degradation, connection pool errors, and recovery times under simulated 100+ concurrent user traffic.
