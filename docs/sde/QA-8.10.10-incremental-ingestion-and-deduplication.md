<a id="topic-8-10-10"></a>
# 8.10.10 Incremental ingestion and deduplication

Guide receives W10 twice from the policy connector. It has already replaced W9 by the time a slow job delivers W9 again. Appending a new index row for every delivery gives repeated W10 chunks several chances to enter the shortlist and may resurrect the old approval rule. Loading the full Site A corpus each time would avoid some duplicate writes and spend work on hundreds of unchanged documents.

## 8.10.10.1 Decide which changes are new

**Incremental ingestion** applies changes since a known source position. The connector needs a reliable cursor or version, durable across retries, and a way to discover updates and deletions. In the lab each document has an immutable revision payload and a monotonically increasing revision number supplied by the authority. For the weekend policy, a retry of revision 10 has the same content as the first event. Revision 9 arriving after 10 is old even if it has a later arrival time.

Compare revisions in the write itself, where the decision can see the stored document state. When the revision advances, record a corresponding **outbox** item, a durable work record committed with the state change. A worker can then update the search index. If Guide commits the document first and crashes before publishing the work, the source and search state can diverge indefinitely. If both writes are in one database transaction, they commit or roll back together. The later delivery from the outbox to the search system can still repeat.

## 8.10.10.2 Let the database arbitrate a replay

The lab stores a head keyed by `(tenant, doc_id)`. This excerpt of its **upsert**, an insert that can update on key conflict, uses `excluded` for the proposed row. Once the stored revision is 10, the proposed 9 fails the `WHERE` condition. SQLite returns no row, so `fetchone()` yields `None` and the code leaves the outbox alone.

```sql
ON CONFLICT (tenant, doc_id) DO UPDATE
SET revision = excluded.revision, body = excluded.body
WHERE excluded.revision > document.revision
RETURNING revision
```

Revision 11 has a null body, representing a **tombstone**, a retained marker that the source was deleted. The head advances to 11. A later replay of revision 10 encounters 11, so the old paragraph stays retired. The complete [apply_policy_events.py](code/8.10.10/apply_policy_events.py) runs on Python 3.13 with SQLite 3.35 or newer for `RETURNING`. It was run with SQLite 3.45.1 and an in-memory database. The connection context commits on normal exit and rolls back on an exception with the selected transaction configuration.

```python file=apply_policy_events.py
from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE document (
    tenant TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    body TEXT,
    PRIMARY KEY (tenant, doc_id)
);
CREATE TABLE outbox (
    tenant TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    body TEXT,
    PRIMARY KEY (tenant, doc_id, revision)
);
"""


def apply_event(db, tenant, doc_id, revision, body):
    with db:
        changed = db.execute(
            """
            INSERT INTO document (tenant, doc_id, revision, body)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (tenant, doc_id) DO UPDATE
            SET revision = excluded.revision, body = excluded.body
            WHERE excluded.revision > document.revision
            RETURNING revision
            """,
            (tenant, doc_id, revision, body),
        ).fetchone()
        if changed is None:
            return False
        db.execute(
            "INSERT INTO outbox VALUES (?, ?, ?, ?)",
            (tenant, doc_id, revision, body),
        )
    return True


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        db.commit()

        event = ("acme", "weekend-entry", 10, "Ask the site access manager.")
        assert apply_event(db, *event)
        assert not apply_event(db, *event)
        assert not apply_event(db, "acme", "weekend-entry", 9, "Ask the shift supervisor.")
        assert apply_event(db, "acme", "weekend-entry", 11, None)
        assert not apply_event(db, *event)

        # Make the outbox fail after the document update has run.
        db.execute("""
            CREATE TRIGGER fail_revision_12 BEFORE INSERT ON outbox
            WHEN NEW.revision = 12
            BEGIN
                SELECT RAISE(ABORT, 'simulated outbox failure');
            END
        """)
        db.commit()
        try:
            apply_event(db, "acme", "weekend-entry", 12, "Restored policy.")
        except sqlite3.IntegrityError as error:
            assert "simulated outbox failure" in str(error)
        else:
            raise AssertionError("outbox write should have failed")

        head = db.execute("SELECT revision, body FROM document").fetchone()
        events = db.execute("SELECT revision FROM outbox ORDER BY revision").fetchall()
        assert head == (11, None)
        assert events == [(10,), (11,)]
        print("head:", head, "outbox revisions:", [rev for (rev,) in events])


if __name__ == "__main__":
    main()
```

The run kept head `(11, None)` and exactly two outbox revisions, 10 and 11. The test also forced the outbox write for revision 12 to fail after the head update statement. The head remained at 11. The outbox stores sample payloads so the worker’s input is clear. Real retention rules also apply to those copies.

## 8.10.10.3 Reuse computation and preserve source boundaries

A worker can compare old and new chunk manifests to find added, changed, and retired chunks. With chunk IDs tied to revision, unchanged text may still require new citation metadata. The vector computation can sometimes be reused under a cache key built from the full embedding input and representation version. The emitted rows still need their own source and ACL, the access control list that defines who may use them. Same-text pages from two tenants never acquire each other’s permissions through deduplication.

A receiver should also refuse to let an older revision overwrite a newer projection. After a worker writes an index row and crashes before marking the outbox item processed, the retry should write the same identity idempotently, meaning it leaves the same state. One design stages all chunks for a revision, publishes its manifest once complete, and makes reads confirm the active revision. This lets a partially built revision finish on retry while Guide retains a known coverage state. Maintain an ordered checkpoint for the source stream and reconcile periodically with the source catalog. A missed deletion is a reason to reconcile even when document counts look plausible.

## 8.10.10.4 Try the delayed worker

A worker leases revision 10 and freezes. Another worker processes the revision 11 tombstone and resumes serving. The first worker now finishes computing the revision 10 vectors. Where does the old write need to be stopped?

**Worked answer.** Defend the projection with the source revision or a monotonic version check when publishing, and confirm current eligibility on reads. The ingestion transaction already kept revision 11 as the head. A projection worker that does an unconditional late write can still make old candidates visible. This separation is why Guide needs to reason about index freshness and current permission independently.

## Sources

- SQLite documents conflict updates and conditionally making an upsert a no-op. [UPSERT](https://www.sqlite.org/lang_UPSERT.html)
- SQLite documents rows returned by supported writes and the release that added this clause. [RETURNING](https://www.sqlite.org/lang_returning.html)
- Python 3.13 documents the connection context manager and transaction control. [sqlite3](https://docs.python.org/3.13/library/sqlite3.html#transaction-control)
- AWS discusses committing outbox records with application data and handling repeated delivery. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

Verified on: 2026-12-29
