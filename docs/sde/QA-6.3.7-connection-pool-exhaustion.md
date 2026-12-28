<a id="topic-6-3-7"></a>
# 6.3.7 Connection pool exhaustion

Guide's API starts returning timeouts while its database reports spare CPU. The failed traces have no SQL execution span. They spent almost all their time trying to borrow a connection from the application's **connection pool**, a bounded set of reusable database sessions.

## 6.3.7.1 Separate a local queue from a database connection limit

Compare wait time to acquire a connection, how long callers hold one, whether new connections can be established, and what the database says those sessions are doing. A full local pool with short statements and long holds suggests that application work extends the checkout. A pool below its configured maximum with repeated connection failures points toward provisioning, authentication, networking, or server limits. If SQL spans themselves became slow, the pool queue can be a downstream symptom of slow queries or lock waits.

Each Guide API instance has ten connections. The incident shows all ten checked out. Several handlers read the authorized source, then keep their connection while awaiting a model call. A database session can have little work to do while Guide still owns it. Check that the long holds align with the model wait and that exceptions return connections.

## 6.3.7.2 Release the resource at the work boundary

Limit concurrent model-bound question work if needed to preserve capacity for shorter requests. Change the handler so a short managed database context reads only the state it needs, then returns the connection before waiting for the model. If later writes depend on state still being current, reacquire a connection and revalidate at the write boundary. Test cancellation and timeout paths as well as normal completion. Verify checkout wait, connection hold duration, SQL time, and terminal responses at comparable traffic.

Account for every process when sizing the pools. Six replicas at 20 connections could request 120 sessions before any workers or operational reserve, so they cannot all be given that capacity by a primary limited to 100. [3.10.5](QA-3.10.5-connection-budgets-across-api-and-worker-replicas.md#topic-3-10-5) develops the full budget.

## 6.3.7.3 Try it with sessions waiting on a lock

The same pool fills, but connections are busy waiting inside the same database update. What changes?

**Worked answer.** Identify the blocking transaction and remove the cause of the lock hold through the approved procedure. Changing checkout scope around the model call would leave these particular connections waiting in the database.

## Sources

- Psycopg pool documentation. Checkout, queueing, managed return, and pool statistics. [Connection pools](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)
- PostgreSQL 18. Server connection limits and reserved connections. [Connections and Authentication](https://www.postgresql.org/docs/18/runtime-config-connection.html)

Verified on: 2026-12-28
