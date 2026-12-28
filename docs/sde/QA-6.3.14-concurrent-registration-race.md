<a id="topic-6-3-14"></a>
# 6.3.14 Concurrent registration race

An Acme administrator invites a colleague while the colleague simultaneously joins through an approved company link. Guide ends up with two memberships for the same tenant and verified identity. Both request handlers show a successful “no existing membership” check.

## 6.3.14.1 Trace the absence checks before the writes

Define the identity that should be unique, then correlate both requests with the committed rows. In this fixture the business rule is one membership for `(tenant_id, verified_user_id)`. Requests A and B both look up the pair and find zero rows. Then A inserts and B inserts. A precheck can help the user see an existing membership, but it cannot reserve a row that does not yet exist. If the rows actually belong to two different verified identities or tenants, investigate identity linking and your intended invariant before merging anything.

## 6.3.14.2 Give the database a condition it can enforce

Contain further writes in the affected path as needed. Reconcile existing duplicates with the correct roles and dependent records before adding a unique constraint on the non-null pair. Then try the insert and handle the named conflict under the product's contract. A retry of the same request can return the existing membership if it has the same semantics and authorization. A conflicting requested role should follow the role-change policy, rather than overwriting the existing role. Keep any one-time welcome intent coupled to creation of the winning membership.

Use the concurrent registration lab in [5.4.9](QA-5.4.9-unique-constraints-row-locks-and-optimistic-locking-for-concurrent-registrations.md#topic-5-4-9). Drive both entry points together and check the stored membership count, final role, and notification obligation. One winner and one well-understood conflict outcome is stronger evidence than two apparently successful HTTP responses.

## 6.3.14.3 Try the same user across tenants

A second request legitimately joins the same verified user to Beta. What would a unique constraint on `verified_user_id` alone do?

**Worked answer.** It would reject the legitimate second membership. The invariant scopes uniqueness to a tenant-and-user pair, so the database key must carry that scope.

## Sources

- PostgreSQL 18. Composite uniqueness and how nulls affect conflict detection. [Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html)
- PostgreSQL 18. Conflict targets and outcomes for concurrent inserts. [INSERT](https://www.postgresql.org/docs/18/sql-insert.html)

Verified on: 2026-12-28
