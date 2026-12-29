<a id="topic-8-13-3"></a>
# 8.13.3 Tenant isolation across retrieval, caches, checkpoints, memory, traces, and tools

Acme and another organization both use `visit-17`. Their coordinators are both named Sam. Guide uses the authenticated tenant to choose its retrieval corpus. Later a queue worker resumes by thread ID only, while support opens a trace by run ID. Each handoff gives the application another chance to lose the tenant boundary.

## 8.13.3.1 Carry scope across the request’s lifetime

A **tenant** is an organization with a distinct data and permission boundary. A **principal** is the authenticated user or service acting in that scope. Construct the request’s scope from trusted identity records and current grants. An identifier supplied by a client can designate an object within that scope. It does not determine the scope itself.

A **namespace** is a partition in the set of names. Using `(tenant, visit)` distinguishes Acme’s visit from another organization’s. Some data also belongs to a principal, particular site, or approved group within the tenant. Account for those dimensions wherever an object is selected by a handle, reopened, previewed, or exported.

| Surface | What the scoped path checks | Guide example |
| --- | --- | --- |
| Retrieval | Tenant and current resource grants before evidence release | W10 citation resolves to Acme’s authorized revision. |
| Cache | Owner scope, authorization freshness, and answer dependencies | The same question maps to separate protected entries. |
| Checkpoint | Run ownership and current right to resume | Another coordinator cannot open Sam’s pending approval by its local ID. |
| Memory | Tenant, subject, allowed keys, and current record state | Acme Sam’s brief style stays with Acme Sam. |
| Trace | Access to the tenant’s metadata and any approved detail store | Support sees only the tenant’s authorized runs. |
| Tool | Tenant and resource under the receiving service’s authority | Draft creation looks up Acme’s copy of `visit-17`. |

A queue message can carry a run reference and an expected tenant for routing. The worker loads the run and rechecks the authority appropriate to the operation. Browser disconnects, restarts, and a changed reviewer do not confer fresh permissions. Similarly, data exported to provider calls or telemetry needs an explicit tenant-aware path at the point where it leaves Guide.

## 8.13.3.2 Decide which layer enforces each restriction

A shared relational database can use composite keys and **row-level security**, a database rule that limits rows visible or writable by a role. PostgreSQL row security can make queries miss rows outside the current scope. Ensure the ordinary application role is subject to the policy. Superusers, roles with `BYPASSRLS`, and ordinarily the table owner have different behavior. A connection pool also needs scoped initialization and cleanup because the next request may use the same connection. A transaction-local setting is one implementation pattern when the trusted application sets scope before querying. It relies on controlling which principals can issue SQL and set that scope.

Where a store offers no equivalent policy, create scoped readers with tenant-specific indexes, partitions, or access points, and enforce current eligibility before release. A globally unique generated ID can reduce accidental collision and still needs a grant check. If a surface genuinely exposes only public data, make that sharing an explicit data classification and name it in the key space.

## 8.13.3.3 Try a resumed job without a tenant context

The worker receives `visit-17` and no scope in a retry message. Which data should it open?

**Worked answer.** It cannot resolve this local ID safely. Use a trusted durable run reference that can recover the owning tenant and principal, then check whether the requested operation is allowed now. If Guide cannot resolve that scope, hold the job. Cached values need the same care, including permission and version changes within one tenant.

## Sources

- OWASP describes identity-derived scope, tenant-aware data access, caches, and isolation controls. [Multi Tenant Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html)
- PostgreSQL 16 documents row security and role exceptions. [Row Security Policies](https://www.postgresql.org/docs/16/ddl-rowsecurity.html)
- PostgreSQL 16 documents transaction-local settings and reset behavior. [SET](https://www.postgresql.org/docs/16/sql-set.html)

Verified on: 2026-12-29
