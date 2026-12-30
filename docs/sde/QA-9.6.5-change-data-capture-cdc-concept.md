<a id="topic-9-6-5"></a>
# 9.6.5 Change data capture (CDC concept)

Acme wants a warehouse copy of each parcel's latest status. Its first job queries for rows whose `updated_at` is newer than the last poll. That can pick up a surviving row with a new status. When a parcel row is deleted, there is no row left for the query to return. A parcel can also change twice between polls, and a snapshot of current rows shows only the last status. Acme needs records of the changes themselves.

## 9.6.5.1 Capture changes where the source commits them

**Change data capture (CDC)** records changes to a data source so another system can apply them. The consumer of this example maintains the current parcel state from [9.1.2 OLTP vs OLAP](QA-9.1.2-oltp-vs-olap.md#topic-9-1-2). The dispatch event table answers a different question about what happened. Removing a row from a current-state copy does not itself cancel an earlier dispatch event in a historical report.

One approach is a database **trigger**, a rule that executes when a table is changed. The local example uses SQLite triggers to append parcel changes in the same transaction as the source write. For an update it copies the **after-image**, the values after the change. This fragment shows the update trigger. SQLite calls the row values after the update `NEW`.

```sql
CREATE TRIGGER capture_update AFTER UPDATE OF status ON parcels BEGIN
    INSERT INTO changes(op, parcel, status) VALUES ('upsert', NEW.parcel, NEW.status);
END;
```

The delete trigger uses `OLD.parcel` to identify the row the consumer should remove. If a source transaction rolls back, its change entries roll back as well. In the lab, a change to P19's state to `returned` is rolled back, and the consumer never sees that intermediate state.

A log-based approach can read the database's own change log. PostgreSQL **logical decoding** translates portions of its write-ahead log, the storage log used for database recovery, into a stream of logical changes. A connector such as Debezium can apply that mechanism and publish change records for downstream consumers. The trigger fixture demonstrates the capture and replay contract in SQLite. Its change table is explicitly maintained by triggers, while a log-based connector reads database changes through PostgreSQL's decoding interface.

## 9.6.5.2 Join a consistent snapshot to the change stream

A new replica needs rows that existed before it started. Acme reads a **snapshot**, a consistent view of the source, and records a corresponding source position. Reading the rows and position in one source snapshot matters. If the rows are read first, a change could commit before a separate position query. The consumer would then start beyond an event that was absent from its copy.

The lab reads the latest position and the parcel rows within one SQLite read transaction. At position 2, it sees P17 and P18, both dispatched. Those two source writes are already represented in the snapshot, so streaming starts **after** position 2.

```text
Snapshot at 2 -> P17 dispatched and P18 dispatched
Change 3      -> P17 delivered
Change 4      -> insert P19 dispatched
Change 5      -> delete P18
```

The destination applies entries in order. An upsert inserts a missing parcel or overwrites its status if the parcel already exists. A deletion removes the key, even though there is no current source row to fetch. The destination also saves the last applied position in the same transaction as the data. A retry can read its checkpoint and skip positions it already applied. See [9.6.2 Exactly-once vs at-least-once processing](QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2).

Run [mirror_parcels_from_change_log.py](code/9.6.5/mirror_parcels_from_change_log.py) with `python code/9.6.5/mirror_parcels_from_change_log.py`. It was tested under Python 3.13.11 with SQLite 3.45.1. It uses two in-memory databases, one copying consumer, and an ordered, untrimmed change log. The run checked the source rollback, applied the committed updates through position 5, and replayed the same batch. The replica ended with P17 delivered and P19 dispatched.

## 9.6.5.3 Give the copier a recovery boundary it can honor

A real change stream has its own positions and ordering rules. PostgreSQL can use a **replication slot**, persistent state that tracks what portion of the database log a consumer might still need. A stalled consumer can cause log data to accumulate on the source. If required history becomes unavailable before a consumer resumes, its checkpoint no longer describes a safe starting position. The replica needs another consistent snapshot or another authoritative source for the gap. Advancing to the next available position would lose changes such as a deletion.

Acme needs to monitor both time since the last applied change and the volume of retained history behind its consumers. It also needs a plan for schema changes and for transactional boundaries when multiple source rows must become visible together. CDC captures row changes. If consumers need an explicit business message such as “dispatch approved,” an application-written [4.8.1 transactional outbox](QA-4.8.1-transactional-outbox-and-inbox.md#topic-4-8-1) can express that intent directly and still use CDC to transport it.

## 9.6.5.4 Try it yourself

A new replica copies P18 while the parcel is still present. The source then deletes P18. A separate query records a checkpoint after the delete, and the replica begins streaming strictly after that checkpoint. What does the replica get wrong? Can retrying the same procedure repair it?

<details>
<summary>Worked answer</summary>

The copied snapshot contains P18, and the stream starts past the operation that would remove it. Retrying from that checkpoint cannot recover the skipped delete. Rebuild using a consistent snapshot linked to the change position, or replay a known missing range that includes the deletion. The two boundaries have to describe the same source state.

</details>

A reliable copy starts with a point in time it can name and advances by changes it can replay. When either boundary is uncertain, the report needs evidence before it can claim to reflect the source.

## 9.6.5.5 Complete runnable example

```python file=mirror_parcels_from_change_log.py
import sqlite3
from contextlib import closing

SOURCE_SCHEMA = """
    CREATE TABLE parcels (parcel TEXT PRIMARY KEY NOT NULL, status TEXT NOT NULL);
    CREATE TABLE changes (
        position INTEGER PRIMARY KEY AUTOINCREMENT,
        op TEXT NOT NULL, parcel TEXT NOT NULL, status TEXT
    );
    CREATE TRIGGER capture_insert AFTER INSERT ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('upsert', NEW.parcel, NEW.status);
    END;
    CREATE TRIGGER capture_update AFTER UPDATE OF status ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('upsert', NEW.parcel, NEW.status);
    END;
    CREATE TRIGGER capture_delete AFTER DELETE ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('delete', OLD.parcel, NULL);
    END;
"""

TARGET_SCHEMA = """
    CREATE TABLE replica (parcel TEXT PRIMARY KEY NOT NULL, status TEXT NOT NULL);
    CREATE TABLE progress (stream INTEGER PRIMARY KEY, position INTEGER NOT NULL);
"""


def seed_replica(source, target):
    with source:
        (boundary,) = source.execute("SELECT COALESCE(MAX(position), 0) FROM changes").fetchone()
        rows = source.execute("SELECT parcel, status FROM parcels").fetchall()
    with target:
        target.executemany("INSERT INTO replica VALUES (?, ?)", rows)
        target.execute("INSERT INTO progress VALUES (0, ?)", (boundary,))
    return boundary


def changes_after(source, boundary):
    with source:
        return source.execute("""
            SELECT position, op, parcel, status FROM changes
            WHERE position > ? ORDER BY position
        """, (boundary,)).fetchall()


def apply_changes(target, changes):
    with target:
        (position,) = target.execute("SELECT position FROM progress WHERE stream = 0").fetchone()
        for seq, op, parcel, status in changes:
            if seq <= position:
                continue
            if op == "delete":
                target.execute("DELETE FROM replica WHERE parcel = ?", (parcel,))
            elif op == "upsert":
                target.execute("""
                    INSERT INTO replica VALUES (?, ?)
                    ON CONFLICT(parcel) DO UPDATE SET status = excluded.status
                """, (parcel, status))
            else:
                raise ValueError(f"Unexpected change operation: {op}")
            position = seq
        target.execute("UPDATE progress SET position = ? WHERE stream = 0", (position,))


def main():
    with (
        closing(sqlite3.connect(":memory:", autocommit=False)) as source,
        closing(sqlite3.connect(":memory:", autocommit=False)) as target,
    ):
        with source:
            source.executescript(SOURCE_SCHEMA)
            source.execute("INSERT INTO parcels VALUES ('P17', 'dispatched'), ('P18', 'dispatched')")
        with target:
            target.executescript(TARGET_SCHEMA)

        boundary = seed_replica(source, target)
        assert boundary == 2
        with source:
            source.execute("UPDATE parcels SET status = 'delivered' WHERE parcel = 'P17'")
        with source:
            source.execute("INSERT INTO parcels VALUES ('P19', 'dispatched')")
        with source:
            source.execute("DELETE FROM parcels WHERE parcel = 'P18'")
        source.execute("UPDATE parcels SET status = 'returned' WHERE parcel = 'P19'")
        source.rollback()

        batch = changes_after(source, boundary)
        assert batch == [
            (3, "upsert", "P17", "delivered"),
            (4, "upsert", "P19", "dispatched"),
            (5, "delete", "P18", None),
        ]
        apply_changes(target, batch)
        apply_changes(target, batch)
        final = target.execute("SELECT * FROM replica ORDER BY parcel").fetchall()
        assert final == [("P17", "delivered"), ("P19", "dispatched")]
        assert target.execute("SELECT position FROM progress").fetchone() == (5,)
        print("Snapshot position:", boundary, "| Committed changes:", batch)
        print("Replica after replay:", final)


if __name__ == "__main__":
    main()
```

## Sources

- [PostgreSQL 18, Logical Decoding Concepts](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html). Explains extracting changes from the write-ahead log, exported snapshots, and replication-slot resource retention.
- [Debezium Connector for PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html). Describes consistent initial snapshots followed by streamed changes and the connector's change event format.
- [SQLite CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html). Documents trigger timing and access to old and new row values.
- [SQLite Transactions](https://www.sqlite.org/lang_transaction.html). Describes the consistent read view and explicit transaction behavior used in the fixture.

Verified on: 2026-12-30
