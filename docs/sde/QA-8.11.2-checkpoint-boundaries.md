<a id="topic-8-11-2"></a>
# 8.11.2 Checkpoint boundaries

Guide sends the approved request to create the review draft for `visit-17`. The draft service commits it, but Guide restarts before it can save the receipt. A fresh worker sees no receipt in the run. It needs a way to continue without making a second draft.

## 8.11.2.1 Save progress at a boundary with meaning

A **checkpoint** is a stored recovery point. Saving a branch decision or completed lookup can preserve work that would be expensive or unreliable to regenerate. Immediately before a write, Guide needs durable knowledge of the approved arguments and a stable operation identity, here `intent-17`. Afterward, it needs the service receipt. Those are two different checkpoints around a separate system.

```text
Run DB          save intent-17           save receipt 1
                     |                        ^
                     v                        |
Draft service       receive -> commit 1 -> reply
                                    |
                             crash window
```

More frequent checkpoints can reduce replayed work. They cost storage and write latency and leave a gap when the downstream service commits independently. Guide must be able to recover from that gap. If the checkpoint and the draft lived in one transactional database, the application could consider updating them atomically. Once the service is independent, its attempt handling or lookup contract has to carry part of the recovery promise.

## 8.11.2.2 Reopen the run after the downstream commit

The toy service stores one draft per intent in one SQLite file. The run uses a different file. This excerpt first recognizes a completed checkpoint. With a null receipt, it calls the service using the **stored** intent.

```python
if receipt is not None:
    return receipt
receipt = send_draft(service_db, intent)
```

On the first call, the service inserts row 1 and commits as its database context exits. The caller then raises the simulated timeout before updating its own file. When the script reopens both databases, the run still has a null receipt and the service has one row. The second call encounters the unique intent, reads the existing row, and writes receipt 1 into the run. A third call returns from the saved checkpoint.

Run [resume_draft_checkpoint.py](code/8.11.2/resume_draft_checkpoint.py) with Python 3.13 and SQLite. It uses temporary files and one sequential caller. The fixed fixture maps one intent to one set of arguments. Replay conflict handling and concurrent writes are developed in [8.11.8](QA-8.11.8-idempotent-side-effects.md#topic-8-11-8).

```python file=resume_draft_checkpoint.py
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def create_fixture(run_db, service_db):
    with closing(sqlite3.connect(run_db)) as db, db:
        db.execute("CREATE TABLE run (id TEXT PRIMARY KEY, intent TEXT, receipt INTEGER)")
        db.execute("INSERT INTO run VALUES ('run-17', 'intent-17', NULL)")
    with closing(sqlite3.connect(service_db)) as db, db:
        db.execute("""
            CREATE TABLE draft (id INTEGER PRIMARY KEY, intent TEXT UNIQUE NOT NULL)
        """)


def send_draft(service_db, intent):
    with closing(sqlite3.connect(service_db)) as db, db:
        db.execute("INSERT INTO draft (intent) VALUES (?) ON CONFLICT DO NOTHING", (intent,))
        return db.execute("SELECT id FROM draft WHERE intent = ?", (intent,)).fetchone()[0]


def resume(run_db, service_db, *, lose_reply=False):
    with closing(sqlite3.connect(run_db)) as db, db:
        intent, receipt = db.execute(
            "SELECT intent, receipt FROM run WHERE id = 'run-17'"
        ).fetchone()
        if receipt is not None:
            return receipt

        receipt = send_draft(service_db, intent)
        if lose_reply:
            raise TimeoutError("service committed; run did not record its receipt")

        db.execute("UPDATE run SET receipt = ? WHERE id = 'run-17'", (receipt,))
        return receipt


def main():
    with TemporaryDirectory() as folder:
        run_db = Path(folder) / "run.db"
        service_db = Path(folder) / "drafts.db"
        create_fixture(run_db, service_db)
        try:
            resume(run_db, service_db, lose_reply=True)
        except TimeoutError:
            pass
        else:
            raise AssertionError("fixture should lose the first reply")

        with closing(sqlite3.connect(run_db)) as db:
            assert db.execute("SELECT receipt FROM run").fetchone() == (None,)
        with closing(sqlite3.connect(service_db)) as db:
            assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)

        assert resume(run_db, service_db) == resume(run_db, service_db) == 1
        with closing(sqlite3.connect(service_db)) as db:
            assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)
        print("one committed draft; run recovered receipt", 1)


if __name__ == "__main__":
    main()
```

The run recovered receipt 1 with one committed draft. In a graph runtime, know what your checkpointer commits and what work can re-execute when a node or a group of parallel nodes resumes. See the actual SQLite-backed LangGraph example in [8.3.5](QA-8.3.5-langgraph-state-and-checkpointing.md#topic-8-3-5).

## 8.11.2.3 Try a checkpoint at the wrong time

Guide saves “draft created” before issuing the service call. What does the next worker conclude if the current worker stops between those actions?

**Worked answer.** It skips the service call yet the draft does not exist. Persist readiness and the operation identity before dispatch. Record success with confirmation from the service. Similar care applies to a model decision whose output can change if Guide calls again during recovery.

## Sources

- LangGraph explains persistence and resuming from stored graph state. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- SQLite documents commit and rollback across a transaction. [Transaction](https://www.sqlite.org/lang_transaction.html)
- AWS examines uncertain responses and reusing a logical request identifier. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

Verified on: 2026-12-29
