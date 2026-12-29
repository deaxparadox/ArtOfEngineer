<a id="topic-8-13-8"></a>
# 8.13.8 Propagate revocations and deletions through derived data

Acme deletes a note from `visit-17`. Its original row is hidden, but Guide still has a search representation, a summary, and a cached answer based on it. A reviewer who opens the cached answer can see the deleted content unless the other copies know where they came from.

## 8.13.8.1 Separate immediate eligibility from eventual cleanup

A **derived artifact** is content or metadata produced from another record. Retain a dependency on the source and revision when making an embedding, summary, citation excerpt, or answer. Some artifacts depend on more than one source. Before using a protected derivative, evaluate every required dependency against current authority. On an access revocation, the source may still be available to other authorized readers. A deletion removes it for ordinary reads and calls for cleanup of copies under the applicable retention policy.

```text
Source at revision 10
  -> search representation
  -> summary -> cached answer
Source deleted at revision 11
  -> reads reject revision 10
  -> cleanup follows recorded dependencies
```

Use a **transactional outbox**, a durable record of work committed with the source update, to schedule cleanup. This closes the gap where the source disappears but a process crash loses the only trigger to clean its descendants. An asynchronous worker still needs retry-safe jobs and recorded progress. A running answer may already have consumed source text. Define what the revocation promise means at the final release boundary and how in-flight requests are handled.

## 8.13.8.2 Reproduce the gap between denial and removal

The lab flattens each derivative’s dependency to the original source ID and revision. For each copy, the read joins that ID in the correct tenant. It releases the body only if the source is live and its revision matches.

```sql
AND source.live = 1 AND source.revision = copy.source_revision
```

Apply deletion revision 11 and the read withholds all three Acme copies while they still occupy rows. Cleanup deletes eligible previous-revision rows and marks progress in the same local transaction. Another tenant’s note shares the same local ID and survives. The write path also rejects late derivative work for deleted revision 10. A separate fixture failure forces the insertion into the cleanup table to fail after the deletion statement. The source stays readable at 10 because both changes roll back.

Run [propagate_source_deletion.py](code/8.13.8/propagate_source_deletion.py) with Python 3.13 and SQLite. It was tested with SQLite 3.45.1. The body strings represent data classes, and all durable state is modeled in one in-memory database. An external index and cache need their own idempotent cleanup writes and progress tracking. Treat a successful logical delete of a row as evidence of its removal in that store’s serving view. It does not establish backup or media erasure.

```python file=propagate_source_deletion.py
from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE source (
    tenant TEXT, id TEXT, revision INTEGER, live INTEGER,
    PRIMARY KEY (tenant, id)
);
CREATE TABLE copy (
    tenant TEXT, source_id TEXT, source_revision INTEGER, kind TEXT, body TEXT,
    PRIMARY KEY (tenant, source_id, kind)
);
CREATE TABLE cleanup (
    tenant TEXT, source_id TEXT, revision INTEGER, done INTEGER DEFAULT 0,
    PRIMARY KEY (tenant, source_id, revision)
);
"""


def write_copy(db, tenant, source_id, revision, kind, body):
    with db:
        result = db.execute("""
            INSERT INTO copy
            SELECT tenant, id, revision, ?, ?
            FROM source
            WHERE tenant = ? AND id = ? AND revision = ? AND live = 1
            ON CONFLICT (tenant, source_id, kind) DO UPDATE
            SET source_revision = excluded.source_revision, body = excluded.body
        """, (kind, body, tenant, source_id, revision))
        return result.rowcount == 1


def read_copy(db, tenant, source_id, kind):
    row = db.execute("""
        SELECT copy.body FROM copy
        JOIN source ON source.tenant = copy.tenant AND source.id = copy.source_id
        WHERE copy.tenant = ? AND copy.source_id = ? AND copy.kind = ?
          AND source.live = 1 AND source.revision = copy.source_revision
    """, (tenant, source_id, kind)).fetchone()
    return row[0] if row else None


def delete_source(db, tenant, source_id, revision):
    with db:
        updated = db.execute("""
            UPDATE source SET revision = ?, live = 0
            WHERE tenant = ? AND id = ? AND revision < ?
        """, (revision, tenant, source_id, revision))
        if updated.rowcount:
            db.execute("INSERT INTO cleanup (tenant, source_id, revision) VALUES (?, ?, ?)",
                       (tenant, source_id, revision))
    return updated.rowcount == 1


def clean_next(db, tenant, source_id, revision):
    with db:
        updated = db.execute("""
            UPDATE cleanup SET done = 1
            WHERE tenant = ? AND source_id = ? AND revision = ? AND done = 0
        """, (tenant, source_id, revision))
        if updated.rowcount:
            db.execute("""
                DELETE FROM copy
                WHERE tenant = ? AND source_id = ? AND source_revision < ?
            """, (tenant, source_id, revision))
    return updated.rowcount == 1


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        source = "visit-17-note"
        db.executemany("INSERT INTO source VALUES (?, ?, ?, 1)",
                       [("acme", source, 10), ("other", source, 10)])
        db.commit()
        for kind in ("vector", "summary", "answer"):
            assert write_copy(db, "acme", source, 10, kind, "Site A review note")
        assert write_copy(db, "other", source, 10, "summary", "Other tenant note")

        db.execute("""
            CREATE TRIGGER fail_cleanup BEFORE INSERT ON cleanup
            BEGIN
                SELECT RAISE(ABORT, 'fixture cleanup failure');
            END
        """)
        db.commit()
        try:
            delete_source(db, "acme", source, 11)
        except sqlite3.IntegrityError as error:
            assert "fixture cleanup failure" in str(error)
        else:
            raise AssertionError("cleanup write should have failed")
        assert read_copy(db, "acme", source, "answer") == "Site A review note"
        db.execute("DROP TRIGGER fail_cleanup")
        db.commit()

        assert delete_source(db, "acme", source, 11)
        assert not delete_source(db, "acme", source, 11)
        assert read_copy(db, "acme", source, "answer") is None
        assert db.execute("SELECT COUNT(*) FROM copy WHERE tenant = 'acme'").fetchone() == (3,)
        assert not write_copy(db, "acme", source, 10, "summary", "Site A review note")

        assert clean_next(db, "acme", source, 11)
        assert not clean_next(db, "acme", source, 11)
        assert db.execute("SELECT COUNT(*) FROM copy WHERE tenant = 'acme'").fetchone() == (0,)
        assert read_copy(db, "other", source, "summary") == "Other tenant note"
        print("three Acme copies withheld before cleanup, then removed; other tenant retained")


if __name__ == "__main__":
    main()
```

Across actual stores, measure time to withhold on each path and time to finish cleanup. Retain evidence references, job acknowledgements, and unresolved failures under the smallest useful scope. Check that restoring a backup or switching to an older index generation reapplies current revocations before normal traffic returns. See [8.10.11](QA-8.10.11-deletions-acl-changes-and-index-freshness.md#topic-8-10-11) for the index-specific freshness problem.

## 8.13.8.3 Try a cache built from two documents

The answer cites W10 and a visit note. Only the note becomes ineligible. Can Guide continue to show the cached answer from W10 alone?

**Worked answer.** The answer was derived from both inputs. Withhold it as a unit and recompute from the still-authorized evidence if that is sufficient. Preserve the source dependency of the new answer. To verify that rule, exercise multiple scopes and check what their callers can actually observe.

## Sources

- AWS explains committing deletion or update notification work with the source transaction and making message handling idempotent. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)
- W3C defines derivation relationships that support tracking sources of downstream artifacts. [PROV Data Model](https://www.w3.org/TR/prov-dm/)
- SQLite documents atomic transaction commit and rollback. [Transaction](https://www.sqlite.org/lang_transaction.html)

Verified on: 2026-12-29
