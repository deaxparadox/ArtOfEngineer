<a id="topic-9-6-2"></a>
# 9.6.2 Exactly-once vs at-least-once processing

A consumer increments Site A for `e1` and crashes before acknowledging its input. The source sends the record again. Later, the scanner retries the dispatch itself, and the source stores a new copy at another position. Acme wants one contribution to its count. To get it, the consumer must check both the log position and the event ID against its stored progress.

## 9.6.2.1 Find the failure between the effect and the acknowledgement

**At-least-once delivery** means a record can be delivered again so an interruption need not lose it, provided the delivery and retention assumptions hold. If the consumer acknowledges before storing the result, a crash in the gap can lose the effect. If it writes first and acknowledges afterward, a crash in that gap can cause a repeat. The latter pattern can be safe when the destination handles replays. See [9.5.2 Idempotent tasks and retries](QA-9.5.2-idempotent-tasks-and-retries.md#topic-9-5-2).

**Exactly-once processing** needs a named effect and boundary. In this lab it means that each valid dispatch contributes once to the committed SQLite counts, even if the processing code runs more than once. The input is a synthetic ordered stream with consecutive **offsets**, numbers that identify records in that stream. The **checkpoint** stores the next offset the database expects.

| Offset | Event | Meaning |
| ---: | --- | --- |
| 0 | `e1`, Site A | First record of this departure |
| 1 | `e2`, Site B | Another departure |
| 2 | `e3`, Site A | Another departure |
| 3 | `e1`, Site A | Scanner retry stored as a second record |

An offset is scoped to its stream. At offset 3, the consumer has reached a new position, but the business event ID is still `e1`. Using only offsets would count it twice. Using only IDs would not tell the consumer which part of the input log it had durably processed.

## 9.6.2.2 Commit progress with the count

The consumer starts a SQLite write transaction before checking progress. `BEGIN IMMEDIATE` starts a write transaction before reading the checkpoint. Treat the following as part of that transaction.

```python
if offset > expected:
    raise ValueError(f"Expected offset {expected}, got {offset}")
if offset == expected:
    inserted = db.execute(
        "INSERT INTO seen VALUES (?, ?) ON CONFLICT(event_id) DO NOTHING",
        (event_id, site),
    ).rowcount
```

In this fixture the offsets are contiguous. If the database expects 1 and receives 2, it stops rather than skipping over 1. If the incoming offset is below the checkpoint, the source is replaying a position Acme already committed. When the position matches, the unique-key insert decides whether this event is new. For a new ID, the transaction increments its site's count. For a repeated ID, it verifies that the stored site agrees. A different site under the same event ID is a conflict. Either way, a successfully processed record advances the position to `offset + 1`. SQLite commits the effect and that checkpoint together.

At offset 0, the first simulated failure occurs after preparing the count and the next offset but before commit. Both changes roll back, so the checkpoint stays at 0. The next attempt commits A=1 and checkpoint 1. The lab then replays offset 0 as if that acknowledgement had been lost. The reader sees that the checkpoint is already 1 and leaves the count unchanged. Offset 3 matches the checkpoint when it arrives, but its event ID matches the prior `e1` record. The transaction advances the checkpoint to 4 while leaving A at two dispatches.

## 9.6.2.3 Bound the guarantee to the destination that commits it

Run [commit_dispatch_and_offset.py](code/9.6.2/commit_dispatch_and_offset.py) with `python code/9.6.2/commit_dispatch_and_offset.py`. It was tested with Python 3.13.11 and SQLite 3.45.1. The script uses a temporary destination, a new connection for each attempt, and an ordered list of prepared records. The observed final checkpoint was 4 and the report was A=2, B=1. The lab models one input stream with an unchanging record at each offset. Production consumers must follow the source's position semantics. For example, a broker can have offsets scoped per partition and gaps in the offsets it returns to a particular consumer.

Kafka transactions can commit Kafka output records and consumed offsets together when a Kafka-to-Kafka pipeline uses the relevant transactional producer and consumption settings. An external database or HTTP side effect requires its own coordination. For this example, recovery trusts the destination checkpoint. A real consumer can seek back to that position if the source still retains the records. Protect each stream against overlapping owners or stale workers as needed, and retain the deduplication keys through the retry horizon. Removing an event ID while new duplicate deliveries can still arrive weakens the one-effect rule.

## 9.6.2.4 Try it yourself

Suppose Acme stores source offsets in the broker after committing its count in SQLite. An engineer says the broker's acknowledgement is enough to make the SQLite transaction exactly once. What happens if the broker acknowledgement is lost? What state would let the next worker recover?

<details>
<summary>Worked answer</summary>

The count can be committed while the broker still considers the record unsettled. The next worker can receive the same position. Store the progress in the same destination transaction as the effect, or make the destination operation idempotent using a durable key. Then the replay can observe the existing effect. A separate acknowledgement tells the source about progress and cannot by itself prevent a duplicate write across that gap.

</details>

A consumer may hold its position and replay an older record after a deployment. It still needs to be able to read the schema under which that record was written. [9.6.3 Schema evolution](QA-9.6.3-schema-evolution.md#topic-9-6-3)

## 9.6.2.5 Complete runnable example

```python file=commit_dispatch_and_offset.py
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = """
    CREATE TABLE cursor_state (stream INTEGER PRIMARY KEY, next_offset INTEGER NOT NULL);
    INSERT INTO cursor_state VALUES (0, 0);
    CREATE TABLE seen (event_id TEXT PRIMARY KEY NOT NULL, site TEXT NOT NULL);
    CREATE TABLE totals (site TEXT PRIMARY KEY NOT NULL, count INTEGER NOT NULL);
"""


def consume(path, offset, event_id, site, *, fail_before_commit=False):
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            (expected,) = db.execute(
                "SELECT next_offset FROM cursor_state WHERE stream = 0"
            ).fetchone()
            if offset > expected:
                raise ValueError(f"Expected offset {expected}, got {offset}")
            if offset == expected:
                inserted = db.execute(
                    "INSERT INTO seen VALUES (?, ?) ON CONFLICT(event_id) DO NOTHING",
                    (event_id, site),
                ).rowcount
                if inserted:
                    db.execute("""
                        INSERT INTO totals VALUES (?, 1)
                        ON CONFLICT(site) DO UPDATE SET count = count + 1
                    """, (site,))
                else:
                    actual = db.execute("SELECT site FROM seen WHERE event_id = ?", (event_id,))
                    if actual.fetchone() != (site,):
                        raise ValueError("Event ID repeated with conflicting site")
                db.execute("UPDATE cursor_state SET next_offset = ? WHERE stream = 0", (offset + 1,))
                if fail_before_commit:
                    raise TimeoutError("Worker interrupted before commit")
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise


def state(path):
    with closing(sqlite3.connect(path, autocommit=False)) as db:
        (next_offset,) = db.execute("SELECT next_offset FROM cursor_state").fetchone()
        return next_offset, dict(db.execute("SELECT site, count FROM totals ORDER BY site"))


def main():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.executescript(SCHEMA)
        try:
            consume(path, 0, "e1", "A", fail_before_commit=True)
        except TimeoutError:
            assert state(path) == (0, {})
        else:
            raise AssertionError("Expected the pre-commit interruption")

        # Commit on one connection. Simulate the acknowledgement being lost.
        consume(path, 0, "e1", "A")
        assert state(path) == (1, {"A": 1})
        consume(path, 0, "e1", "A")
        assert state(path) == (1, {"A": 1})

        try:
            consume(path, 2, "e3", "A")
        except ValueError:
            assert state(path) == (1, {"A": 1})
        else:
            raise AssertionError("Expected the consumer to detect the missing position")

        consume(path, 1, "e2", "B")
        consume(path, 2, "e3", "A")
        consume(path, 3, "e1", "A")
        assert state(path) == (4, {"A": 2, "B": 1})
        print("Same-offset and new-offset retries counted e1 once.")
        print("Committed next offset and report:", state(path))


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Kafka 4.1 Design, Message Delivery Semantics](https://kafka.apache.org/41/design/design/#message-delivery-semantics). Explains the effect of committing before or after processing, Kafka transactions, and external-system boundaries.
- [SQLite Transaction Control](https://www.sqlite.org/lang_transaction.html). Explains `BEGIN IMMEDIATE`, writer concurrency, and transaction rollback.
- [SQLite UPSERT](https://www.sqlite.org/lang_upsert.html). Documents the unique-key insert and update statements used in the consumer.

Verified on: 2026-12-30
