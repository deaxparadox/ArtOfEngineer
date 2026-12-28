<a id="topic-6-3-6"></a>
# 6.3.6 Database CPU at 96%

Guide's database reports 96% CPU utilization on its primary during an afternoon import. Editors say the review list now takes seconds. The chart shows where pressure is visible. What would tell you whether one expensive query, a flood of ordinary queries, or background work is driving it?

## 6.3.6.1 Compare completed work with active work

Check the affected instance and time window, request rate, connection waits, and active database processes. In PostgreSQL, `pg_stat_activity` gives a snapshot of work and what sessions are waiting for. `pg_stat_statements`, if it is already enabled, aggregates execution statistics for normalized statements, which group queries of the same shape. Compare deltas in call count and execution time across the incident. Cumulative execution time measures elapsed statement execution and can include waiting. Use it to rank work for inspection, then corroborate CPU consumption with database-host measurements. An active session with a reported lock wait is a different lead from a backend process consuming CPU.

In this fixture, the import starts issuing 6,000 review-count queries per minute at roughly 12 ms apiece, up from 300 calls at the same per-call time. Their summed execution time rises from 3.6 to 72 seconds per minute across concurrent calls. A two-second report running once a minute looks worse in a single trace but contributes less elapsed work over the window. The evidence prompts a check of call fan-out before a query-plan rewrite.

## 6.3.6.2 Cut the avoidable work and verify the primary

Throttle the optional import status refresh while keeping committed progress discoverable. Confirm that database CPU, review-list latency, and call volume recover at similar user traffic. Guide finds the count executes once per imported document even though the screen needs one count per import. Aggregate or update that count once per logical change with a defined freshness policy. Rehearse the busy-tenant case and compare both calls per import and elapsed database work, then check background throughput for regression. If call count had held steady while per-call time rose, compare representative plans and rows under the affected parameters. [3.11.3](QA-3.11.3-optimize-a-query-on-realistically-sized-and-skewed-data.md#topic-3-11-3) supplies a query-plan lab.

## 6.3.6.3 Try it with low database process CPU

The primary host is still at 96%, but database workers are mostly waiting and a co-located file-processing service dominates CPU. Where do you act?

**Worked answer.** Relieve contention at the consuming service or isolate it on another resource, then check the database and editor-facing latency. The host-wide metric includes more work than the database queries you originally suspected.

## Sources

- PostgreSQL 18. Active sessions, wait events, and statistics scope. [The Cumulative Statistics System](https://www.postgresql.org/docs/18/monitoring-stats.html)
- PostgreSQL 18. Execution time, call counts, and grouped query statistics. [pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html)

Verified on: 2026-12-28
