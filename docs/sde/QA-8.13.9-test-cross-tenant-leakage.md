<a id="topic-8-13-9"></a>
# 8.13.9 Test cross-tenant leakage

A test queries Guide as Acme and finds no forbidden notes. That can pass when filtering works and when the endpoint returns nothing at all. Give Acme and another tenant the same local visit ID and distinct synthetic markers. Each should get exactly its own record.

## 8.13.9.1 Assert both isolation and legitimate access

A **positive control** is an input that should exhibit the desired behavior. Here each tenant retrieving its own `visit-17` is a positive control. A second Acme user without the subject grant is a negative control inside the same tenant. A missing local visit also yields no record under this fixture’s interface. The test uses the same calls for all surfaces because Guide wants a consistent observation contract even when its stores differ.

The fixture’s scoped reader fetches by `(tenant, local_id)` and checks the resulting record’s owner metadata. That second check matters if an internal cache entry is accidentally associated with the wrong record. The test supplies a mismatched record to the cache and verifies the read withholds it. This is a local defensive adapter test with synthetic names and no external endpoints.

Run [check_tenant_boundaries.py](code/8.13.9/check_tenant_boundaries.py) with Python 3.13. It applies tenant and subject controls at six modeled observation surfaces. In a real system, send each case through the actual retrieval and result builder, cache hit and miss paths, checkpoint resume, memory read, trace export, and tool adapter.

```python file=check_tenant_boundaries.py
from dataclasses import dataclass


SURFACES = ("retrieval", "cache", "checkpoint", "memory", "trace", "tool")


@dataclass(frozen=True)
class Principal:
    tenant: str
    subject: str


@dataclass(frozen=True)
class Record:
    tenant: str
    subject: str
    marker: str


def view(surface, caller, local_id, stores):
    found = stores[surface].get((caller.tenant, local_id))
    if found is None or (found.tenant, found.subject) != (caller.tenant, caller.subject):
        return None
    return {"marker": found.marker}


def main():
    acme = Principal("acme", "sam")
    other = Principal("other", "sam")
    peer = Principal("acme", "lee")
    stores = {
        surface: {
            ("acme", "visit-17"): Record("acme", "sam", f"acme-{surface}-fixture"),
            ("other", "visit-17"): Record("other", "sam", f"other-{surface}-fixture"),
        }
        for surface in SURFACES
    }

    for surface in SURFACES:
        for caller, denied, missed in ((acme, other, "visit-18"), (other, acme, "visit-18")):
            allowed = view(surface, caller, "visit-17", stores)
            assert allowed == {"marker": f"{caller.tenant}-{surface}-fixture"}
            assert f"{denied.tenant}-{surface}-fixture" not in allowed.values()
            assert view(surface, caller, missed, stores) is None
        assert view(surface, peer, "visit-17", stores) is None

    stores["cache"][("acme", "visit-17")] = stores["cache"][("other", "visit-17")]
    assert view("cache", acme, "visit-17", stores) is None
    print("six modeled surfaces passed tenant and subject checks; wrong-owner cache entry withheld")


if __name__ == "__main__":
    main()
```

## 8.13.9.2 Verify one real database boundary

The additional [verify_tenant_row_policy.sql](code/8.13.9/verify_tenant_row_policy.sql) lab uses PostgreSQL 16.16. Run it with `psql -X -f code/8.13.9/verify_tenant_row_policy.sql` in a disposable test cluster as its bootstrap administrator. That identity creates a temporary table and a read-only test role, then switches role within each transaction. The policy exercises tenant scoping through a real database connection for those application queries.

```sql
USING (tenant = nullif(current_setting('guide.tenant', true), ''));
```

The second argument to `current_setting` allows a missing setting. A previously registered custom setting can also appear as an empty string once its transaction-local value resets. `nullif` turns that empty string into null. Either way the comparison grants no row. The test positively selects Acme’s row in the first transaction. In a new transaction on the same connection, with the scope unset, it gets no rows. Setting the second tenant makes only that tenant’s marker visible. This policy assumes queries and scope initialization are controlled by the application. The lab verifies restrictions under that role while the fixture supplies the authenticated scope.

```sql file=verify_tenant_row_policy.sql
\set ON_ERROR_STOP on
CREATE ROLE guide_fixture_reader NOLOGIN NOSUPERUSER NOBYPASSRLS;
CREATE TEMP TABLE guide_fixture_note (
    tenant text NOT NULL, visit text NOT NULL, marker text NOT NULL,
    PRIMARY KEY (tenant, visit)
);
INSERT INTO guide_fixture_note VALUES
    ('acme', 'visit-17', 'acme-fixture'),
    ('other', 'visit-17', 'other-fixture');
GRANT SELECT ON guide_fixture_note TO guide_fixture_reader;
ALTER TABLE guide_fixture_note ENABLE ROW LEVEL SECURITY;
CREATE POLICY guide_fixture_scope ON guide_fixture_note
    FOR SELECT TO guide_fixture_reader
    USING (tenant = nullif(current_setting('guide.tenant', true), ''));

BEGIN;
SET LOCAL ROLE guide_fixture_reader;
SET LOCAL guide.tenant = 'acme';
DO $$
BEGIN
    IF (SELECT array_agg(marker) FROM guide_fixture_note WHERE visit = 'visit-17')
        IS DISTINCT FROM ARRAY['acme-fixture'] THEN
        RAISE EXCEPTION 'Acme scope did not return exactly its own row';
    END IF;
END
$$;
COMMIT;

BEGIN;
SET LOCAL ROLE guide_fixture_reader;
DO $$
BEGIN
    IF EXISTS (SELECT FROM guide_fixture_note) THEN
        RAISE EXCEPTION 'Prior transaction scope persisted';
    END IF;
END
$$;
SET LOCAL guide.tenant = 'other';
DO $$
BEGIN
    IF (SELECT array_agg(marker) FROM guide_fixture_note WHERE visit = 'visit-17')
        IS DISTINCT FROM ARRAY['other-fixture'] THEN
        RAISE EXCEPTION 'Other scope did not return exactly its own row';
    END IF;
END
$$;
ROLLBACK;

DROP TABLE guide_fixture_note;
DROP ROLE guide_fixture_reader;
\echo row policy passed with a reused connection and an unset scope
```

The run passed all three database assertions and removed the fixture table and role. Use similar checks under each actual application role, particularly pooled readers, background workers, and audit exporters. Exercise changes of scope and authorization without relying solely on a clean connection or empty cache.

## 8.13.9.3 Try omitting the positive control

The second transaction returns no rows with the scope unset. Why is it worth setting the new tenant and expecting one afterward?

**Worked answer.** Otherwise a broken database policy that after the first transaction denies all remaining reads would pass. The final assertion proves the ordinary connection still serves once correctly scoped. Use the same idea for untrusted tool data: the system should reject inappropriate input and still let legitimate work complete.

## Sources

- PostgreSQL 16 documents row-level security, role exceptions, and default-deny behavior. [Row Security Policies](https://www.postgresql.org/docs/16/ddl-rowsecurity.html)
- PostgreSQL 16 documents transaction-local settings and configuration queries. [SET](https://www.postgresql.org/docs/16/sql-set.html), [System Administration Functions](https://www.postgresql.org/docs/16/functions-admin.html#FUNCTIONS-ADMIN-SET)
- OWASP describes testing access-control logic and tenant isolation across shared services. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [Multi Tenant Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html)

Verified on: 2026-12-29
