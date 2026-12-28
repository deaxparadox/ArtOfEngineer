<a id="topic-6-3-11"></a>
# 6.3.11 Deadlocks

Two Guide editors move reviews between the same queues at once. One request succeeds and the other returns an intermittent database failure. PostgreSQL reports `40P01`, the condition for a detected deadlock. A **deadlock** is a cycle in which each transaction needs a lock another transaction in the cycle already holds.

## 6.3.11.1 Reconstruct the wait cycle

Use the server's deadlock detail to identify both transactions, their statements, and the application operations that issued them. A lock says who may use a resource in a conflicting way at a given instant. A long wait without a cycle is contention, so distinguish the server's actual error and the graph of waits before diagnosing. In this fixture, moving a review from Acme queue 8 to queue 11 locks 8 and then needs 11. The opposite move locks 11 and then needs 8. Every lock request in that cycle is waiting on the other transaction. PostgreSQL resolves a detected deadlock by aborting one transaction. That transaction must be rolled back before reusing its work context.

## 6.3.11.2 Remove the opposite acquisition order

Slow or pause the bulk movement path if it is producing many failures. On the fix, both directions lock the touched queues in the same stable ID order inside the transaction, then perform the move. Check all writers that can combine those locks, including repair scripts. Keep the transaction short, and place external notifications behind durable publication intent so transaction retries do not repeat a side effect.

Add a bounded retry around the whole eligible transaction if the operation is safe to rerun with fresh reads. Retrying only the failed statement would preserve assumptions from an aborted transaction. Use the concurrency setup from [3.4.4](QA-3.4.4-deadlocks.md#topic-3-4-4) to test opposing moves and verify the final counts and single review ownership, as well as the rate of `40P01`.

## 6.3.11.3 Try it with one long holder

A migration holds a conflicting lock and twenty editor updates wait behind it. There is no transaction waiting on the editors. What changes?

**Worked answer.** This graph has no cycle. Investigate and shorten or cancel the blocking migration under the team's procedure. A deadlock retry policy would leave the migration's lock in place.

## Sources

- PostgreSQL 18. Lock conflicts, deadlock detection, and consistent acquisition order. [Explicit Locking](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-DEADLOCKS)
- PostgreSQL 18. SQLSTATE code 40P01. [PostgreSQL Error Codes](https://www.postgresql.org/docs/18/errcodes-appendix.html)

Verified on: 2026-12-28
