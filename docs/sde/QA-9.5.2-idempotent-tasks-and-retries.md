<a id="topic-9-5-2"></a>
# 9.5.2 Idempotent tasks and retries

Acme's report task finishes writing the 28 December counts. Its worker loses the acknowledgement before Airflow records success. When a second worker picks up the retry, it cannot tell from the failed attempt alone whether the report was written. If the task blindly appends two more site totals, the dashboard can count the same departures twice.

## 9.5.2.1 Give the publication its own identity

An operation is **idempotent** when repeating the same logical operation produces the same effect as doing it once. This is the same distinction between request attempts and durable effects from [8.11.8 Idempotent side effects](QA-8.11.8-idempotent-side-effects.md#topic-8-11-8). Acme identifies a publication by the report day and revision. A worker attempt number identifies a try, so changing it would give a retry a new identity. The manifest, transformation version, and report counts belong to the publication's contents.

| Logical publication | Selected input | A | B |
| --- | --- | ---: | ---: |
| 28 December, revision 1 | `dispatch-r1` | 1 | 2 |
| 28 December, revision 2 | `dispatch-r2`, with `e3` | 2 | 2 |

Retrying revision 1 uses the same input and calculation. It can recover the same acknowledgement. Rebuilding with the corrected manifest deliberately creates revision 2. Acme chooses the new revision when authorizing the correction and pins both the manifest and transformation version before starting publication. A retry that reads “latest” again can get a different input and change the report under the same key.

## 9.5.2.2 Make the destination enforce the key

The lab uses SQLite and two tables. `report` stores one immutable report for each `(day, revision)`. `current_report` stores the revision the dashboard should serve. The report and its pointer commit in one transaction, the all-or-nothing unit introduced in [3.4.1 ACID](QA-3.4.1-acid.md#topic-3-4-1).

The first SQL fragment reserves the key by inserting the whole report. `ON CONFLICT ... DO NOTHING` leaves any already-committed report with that key in place.

```sql
INSERT INTO report VALUES (?, ?, ?, ?, ?)
ON CONFLICT(day, revision) DO NOTHING
```

On the first attempt for 28 December revision 1, the row is new. On a retry after commit, it already exists. In both cases the code reads the stored row and verifies that the manifest, transformation version, and counts match the request. The example serializes the counts as JSON with sorted keys so that a different order of site names has no effect on this comparison. If revision 1 is reused with revision 2's inputs or output, the check fails. Ignoring the conflict without the comparison would turn a changed request into a misleading success.

The next fragment updates what the dashboard serves. In SQLite's **upsert**, an insert with conflict handling, `excluded.revision` is the revision the statement was trying to write.

```sql
INSERT INTO current_report VALUES (?, ?)
ON CONFLICT(day) DO UPDATE SET revision = excluded.revision
WHERE excluded.revision > current_report.revision
```

An empty slot for the day takes revision 1. A successful correction advances it to 2. If an old worker retries revision 1 after revision 2 has committed, it can still recover the revision 1 acknowledgement. Its update condition is false, so the dashboard continues to read revision 2. This transaction is where Acme checks and applies the change together. Checking for an existing row in the worker and appending in a separate step would allow two attempts to both observe an empty slot.

## 9.5.2.3 Observe a write whose acknowledgement was lost

Run [publish_dispatch_once.py](code/9.5.2/publish_dispatch_once.py) with `python code/9.5.2/publish_dispatch_once.py`. The test uses Python 3.13.11 and SQLite 3.45.1 with a temporary database. The first attempt commits and then raises `TimeoutError` to simulate a lost reply. Two retries on separate connections both return the same revision 1 acknowledgement. The database has one revision 1 row. A later revision 2 is served even after another revision 1 retry. The script also shows that reusing revision 1 with different contents raises an error.

Pick the retry policy according to what might recover. A temporary storage outage can merit a bounded retry with increasing delays. **Backoff** increases the time between attempts, and **jitter** varies those delays so workers avoid trying again in unison. A conflicting publication key or a manifest that violates its contract needs an explicit resolution. In Airflow a task can raise `AirflowFailException` to mark a known permanent failure without consuming retries. Retrying one task cannot undo an effect in an external destination on its own. Sending an email or issuing a second write to another system needs a durable policy at that boundary too.

## 9.5.2.4 Try it yourself

Revision 2 is already visible for 28 December. A worker reruns revision 1 and obtains the receipt `("2026-12-28", 1)`. A teammate takes that receipt as evidence that revision 1 is now active. Which query would you use to settle the question?

<details>
<summary>Worked answer</summary>

Read `current_report` for the day and use its revision to find the matching `report` row. The receipt identifies a durable operation and remains replayable after later publications. The pointer is still 2, since the revision 1 retry could only move it forward. This is why Acme tracks the operation's acknowledgement and the currently visible report separately.

</details>

A safe retry can repeat one publication. A backfill has to decide which historical inputs and output partitions to rebuild before applying any writes. [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3)

## 9.5.2.5 Complete runnable example

```python file=publish_dispatch_once.py
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

DAY = "2026-12-28"

SCHEMA = """
    CREATE TABLE report (
        day TEXT NOT NULL,
        revision INTEGER NOT NULL,
        manifest TEXT NOT NULL,
        transform TEXT NOT NULL,
        counts TEXT NOT NULL,
        PRIMARY KEY (day, revision)
    );
    CREATE TABLE current_report (
        day TEXT PRIMARY KEY NOT NULL,
        revision INTEGER NOT NULL,
        FOREIGN KEY (day, revision) REFERENCES report(day, revision)
    );
"""


def publish(path, day, revision, manifest, transform, counts):
    key = (day, revision)
    payload = (manifest, transform, json.dumps(counts, sort_keys=True))

    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.execute("""
                INSERT INTO report VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(day, revision) DO NOTHING
            """, (*key, *payload))
            stored = db.execute("""
                SELECT manifest, transform, counts
                FROM report WHERE day = ? AND revision = ?
            """, key).fetchone()
            if stored != payload:
                raise ValueError("Publication key reused with different contents")
            db.execute("""
                INSERT INTO current_report VALUES (?, ?)
                ON CONFLICT(day) DO UPDATE SET revision = excluded.revision
                WHERE excluded.revision > current_report.revision
            """, key)
    return key


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "reports.sqlite"
        with closing(sqlite3.connect(path, autocommit=True)) as db:
            db.executescript(SCHEMA)

        def publish_first():
            return publish(path, DAY, 1, "dispatch-r1", "counts-v1", {"A": 1, "B": 2})

        def lose_acknowledgement():
            publish_first()
            raise TimeoutError("Worker lost the result after commit")

        try:
            lose_acknowledgement()
        except TimeoutError:
            with ThreadPoolExecutor(max_workers=2) as pool:
                retry_one = pool.submit(publish_first)
                retry_two = pool.submit(publish_first)
                assert retry_one.result() == retry_two.result() == (DAY, 1)

        corrected = publish(path, DAY, 2, "dispatch-r2", "counts-v1", {"A": 2, "B": 2})
        stale_receipt = publish_first()
        assert corrected == (DAY, 2) and stale_receipt == (DAY, 1)

        try:
            publish(path, DAY, 1, "dispatch-r2", "counts-v2", {"A": 2, "B": 2})
        except ValueError:
            print("Changed payload under revision 1 rejected.")
        else:
            raise AssertionError("Expected the publication identity conflict")

        with closing(sqlite3.connect(path)) as db:
            history = db.execute("SELECT revision, counts FROM report ORDER BY revision").fetchall()
            current = db.execute("SELECT revision FROM current_report WHERE day = ?", (DAY,)).fetchone()
        assert [(revision, json.loads(counts)) for revision, counts in history] == [
            (1, {"A": 1, "B": 2}),
            (2, {"A": 2, "B": 2}),
        ]
        assert current == (2,)
        print("Both retries recovered revision 1. Current revision:", current[0])


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Airflow 3.1.8 Best Practices, Creating a task](https://airflow.apache.org/docs/apache-airflow/3.1.8/best-practices.html#creating-a-task). Describes repeatable task outcomes, fixed input partitions, and upserts.
- [Apache Airflow 3.1.8 Tasks](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/tasks.html). Describes task states and exceptions that control retry behavior.
- [SQLite UPSERT](https://www.sqlite.org/lang_upsert.html). Explains conflict targets, the `excluded` value, and conditional updates.
- [Python 3.13 sqlite3 transaction control](https://docs.python.org/3.13/library/sqlite3.html#transaction-control-via-the-autocommit-attribute). Documents the connection mode and transaction handling used in the example.

Verified on: 2026-12-30
