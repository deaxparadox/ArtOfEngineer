<a id="topic-8-11-8"></a>
# 8.11.8 Idempotent side effects

Guide’s worker times out after submitting the `visit-17` draft. Another worker starts a retry while the original service request may still be running. Looking for a draft in application memory before inserting one makes both workers depend on what they happened to read. The receiver has to bind the logical command and its effect together.

## 8.11.8.1 Give the approved action one durable identity

A **side effect** is an externally visible change, such as creating a row. **Idempotency** here means repeating one accepted command leaves one draft and returns the same receipt. Allocate the operation identity once, when Guide records the approved intent. Each network attempt can carry a new trace ID. All attempts that implement that one decision carry the same operation identity. If two independently approved drafts happen to have identical fields, each may still be a separate intended effect.

The receiver in this exercise fixes the operation to draft creation, scopes intent keys by tenant, and stores the normalized tuple of visit, site, and policy revision. The fixture schema covers only those arguments. A complete receiver would bind every material field and the contract version. A duplicate key arriving with different arguments is a conflict. Retain the receiver record for at least the supported retry and delayed-delivery window, with semantics for expired keys.

## 8.11.8.2 Put the check and the write inside the same transaction

Each caller opens its own SQLite connection. `BEGIN IMMEDIATE` acquires the write transaction before looking up the intent. The writers serialize. One sees no row and inserts a draft. The other sees the committed receipt and compares saved arguments. The uniqueness constraint on `(tenant, intent)` preserves the invariant in storage.

```python
if existing is None:
    receipt = db.execute(
        "INSERT INTO draft (tenant, intent, request) VALUES (?, ?, ?)",
        (tenant, intent, request),
    ).lastrowid
else:
    receipt, original = existing
    if original != request:
        raise ValueError("intent already used for a different draft")
```

The row is both the draft record and evidence of the accepted intent. `lastrowid` returns the generated row ID from that insert. The service returns the receipt after commit. The runnable [retry_draft_write.py](code/8.11.8/retry_draft_write.py) uses Python 3.13 with SQLite 3.45.1 in a temporary directory. Two threads rendezvous before using separate connections. One caller sees a simulated timeout after the receiver commits; the test allows either thread to reach the receiver first.

```python file=retry_draft_write.py
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier


def create_draft(path, tenant, intent, visit, site, revision):
    request = json.dumps([visit, site, revision], separators=(",", ":"))
    with closing(sqlite3.connect(path, autocommit=True, timeout=5)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            existing = db.execute(
                "SELECT id, request FROM draft WHERE tenant = ? AND intent = ?",
                (tenant, intent),
            ).fetchone()
            if existing is None:
                receipt = db.execute(
                    "INSERT INTO draft (tenant, intent, request) VALUES (?, ?, ?)",
                    (tenant, intent, request),
                ).lastrowid
            else:
                receipt, original = existing
                if original != request:
                    raise ValueError("intent already used for a different draft")
            db.execute("COMMIT")
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
    return receipt


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "drafts.db"
        with closing(sqlite3.connect(path)) as db:
            db.execute("""
                CREATE TABLE draft (
                    id INTEGER PRIMARY KEY, tenant TEXT NOT NULL,
                    intent TEXT NOT NULL, request TEXT NOT NULL,
                    UNIQUE (tenant, intent)
                )
            """)

        start = Barrier(2)

        def submit(*, lose_reply):
            start.wait(timeout=5)
            receipt = create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W10")
            if lose_reply:
                raise TimeoutError("reply lost after commit")
            return receipt

        with ThreadPoolExecutor(max_workers=2) as workers:
            lost = workers.submit(submit, lose_reply=True)
            confirmed = workers.submit(submit, lose_reply=False)
            try:
                lost.result()
            except TimeoutError:
                pass
            else:
                raise AssertionError("the first client should observe a timeout")
            receipt = confirmed.result()

        retry = create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W10")
        assert retry == receipt
        try:
            create_draft(path, "acme", "intent-17", "visit-17", "Site A", "W11")
        except ValueError as error:
            assert "different draft" in str(error)
        else:
            raise AssertionError("different operation reused the same intent")

        with closing(sqlite3.connect(path)) as db:
            count = db.execute("SELECT COUNT(*) FROM draft").fetchone()[0]
        assert count == 1
        print(f"concurrent submissions and a later retry resolved to draft {receipt}; rows={count}")


if __name__ == "__main__":
    main()
```

The run produced a single row with receipt 1, including a later retry. A W11 request under the old W10 intent failed. In a separate service, the receiver must support equivalent idempotency or expose enough authoritative outcome information for recovery. A local outbox can deliver a durable command repeatedly. It cannot by itself enforce one effect in a receiver that treats each delivery as new.

## 8.11.8.3 Try using the visit ID as the key

What happens if both an initial review and a later, independently authorized revision use `visit-17` as their idempotency key?

**Worked answer.** Reusing the key conflates two decisions. The later command either conflicts with the original arguments or returns the original receipt. Use a stable ID for each authorized intent, and keep it across that intent’s retries. If the service cannot tell Guide what happened to an intent, recovery moves from retry to reconciliation.

## Sources

- AWS describes caller-supplied idempotency identities, atomic mutation, and mismatch handling. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
- SQLite documents immediate transactions and serialized writers. [Transaction](https://www.sqlite.org/lang_transaction.html), [Isolation In SQLite](https://www.sqlite.org/isolation.html)
- Python 3.13 documents the SQLite transaction control used in the fixture. [sqlite3](https://docs.python.org/3.13/library/sqlite3.html#transaction-control)

Verified on: 2026-12-29
