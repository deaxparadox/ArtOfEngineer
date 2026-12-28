<a id="topic-6-3-12"></a>
# 6.3.12 Migration locking a table

A Guide migration adds a metadata column and is expected to finish quickly. Minutes later, reads of the manuals table are stalled, yet the database is barely using CPU. The elapsed time of the schema statement includes time spent waiting for a lock. Find out which part of that time is driving the incident.

## 6.3.12.1 Find who is queued and who has already acquired the lock

Inspect the affected sessions and their blockers, along with transaction ages and the migration's actual statement and lock mode. PostgreSQL's `pg_blocking_pids` identifies sessions blocking a particular process, including relevant wait-queue blockers. In this fixture an older read transaction retains its table lock. The migration's `ALTER TABLE` wants `ACCESS EXCLUSIVE`, PostgreSQL's strongest table lock. It waits behind the read, and newer readers can queue behind that exclusive request. A small catalog change can create broad impact while waiting.

If the migration instead acquired the lock already, ask if it is rewriting the table or if a later step in the same transaction prolonged the hold. Reconstruct the whole transaction, rather than timing only the schema statement.

## 6.3.12.2 Unblock serving and replan the operation

Use the approved database incident procedure to cancel the waiting migration when it is safe, and verify that its transaction ends and its lock request disappears. If the lock is already held, assess partial or committed work and rollback consequences before canceling the session. Confirm the serving queue drains and retry traffic settles. In the revised rollout, set a small migration-session `lock_timeout` for attempts to acquire locks, pair it with an appropriate execution limit, and avoid packing long backfills into the schema transaction. [3.5.2](QA-3.5.2-zero-downtime-and-phased-migrations.md#topic-3-5-2) shows how to phase compatible reads, writes, and backfill.

## 6.3.12.3 Try it with a successful fast migration

The schema change ran in 30 ms, but the migration framework then spent eight minutes backfilling inside the same open transaction. Why did editors wait?

**Worked answer.** In this fixture the schema lock remains held through the transaction. The response needs a shorter transaction boundary and a separate, bounded backfill phase. A shorter lock acquisition timeout cannot limit a lock that was already acquired.

## Sources

- PostgreSQL 18. Lock modes required by specific ALTER TABLE operations. [ALTER TABLE](https://www.postgresql.org/docs/18/sql-altertable.html)
- PostgreSQL 18. Distinction between lock and statement timeouts. [Client Connection Defaults](https://www.postgresql.org/docs/18/runtime-config-client.html)
- PostgreSQL 18. Blocking processes, including wait-queue blockers. [System Information Functions and Operators](https://www.postgresql.org/docs/18/functions-info.html)

Verified on: 2026-12-28
