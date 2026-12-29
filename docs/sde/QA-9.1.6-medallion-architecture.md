<a id="topic-9-1-6"></a>
# 9.1.6 Medallion architecture

Acme's shift lead sees two deliveries of `e1` in a troubleshooting export, one dispatch in a validated event table, and no event IDs at all on the dashboard. All three views are useful. The export tells someone that the scanner retried. The validated event table supplies one trusted dispatch for analysis. The dashboard answers how many parcels left each site. If a single table has to serve all three readers, every query must know which records represent retries, which site codes are valid, and how to count.

## 9.1.6.1 Preserve what arrived so someone can explain it

The **medallion architecture** names three logical layers for progressively preparing data. **Bronze** retains permitted source records with enough delivery metadata to investigate and replay them. **Silver** produces validated detail that downstream teams can reuse. **Gold** publishes data shaped for a particular business question. Acme can implement those responsibilities as tables in a warehouse, as managed tables on a lakehouse, or across several systems. The names describe what readers can expect at each step.

Acme starts with the allowed fields from [9.1.4 ETL vs ELT](QA-9.1.4-etl-vs-elt.md#topic-9-1-4). Bronze assigns each received row a unique `arrival_id`. The scanner's `event_id` can repeat when it retries. Both records for `e1` survive, one arriving at minute 3 and the other at minute 8. If bronze used `event_id` as its unique key and overwrote earlier receipts, Acme could lose the evidence that the service ever received the first delivery.

```text
Bronze: each accepted delivery plus arrival time
   |
   v
Silver: one validated row per dispatch event
   |
   v
Gold: one dispatch count per site for the 09:00 window
```

The word **grain** describes what one row represents. It changes twice in this diagram. First the pipeline resolves repeated deliveries of a single event. Then it combines events into a count. Giving each table a clear grain keeps an analyst from accidentally counting the number of retry messages.

## 9.1.6.2 Resolve duplicates before grouping anything

A named query called a **view** joins bronze deliveries to Acme's site mappings. The view, `resolved`, keeps the arrival ID and makes an unknown code visible as a missing site. The pipeline writes each unresolved arrival's ID and a reason to a reject table. That gives the pipeline owner a precise way to locate the original data, without forcing report consumers to interpret invalid rows.

The accepted records feed this silver insert. This excerpt assumes `resolved` has already mapped `a01` and `A01` to the canonical site A.

```sql
INSERT INTO silver
SELECT DISTINCT event_id, site, occurred
FROM resolved
WHERE site IS NOT NULL
```

For `e1`, both arrivals project to `("e1", "A", 2)`. `DISTINCT` keeps one copy of an identical projected row. Keeping `arrival_id` in this projection would make those rows distinct again. Conversely, if two resolved rows for `e3` disagree about the site, both reach the insert, and silver's primary key on `event_id` rejects the attempt. The pipeline has insufficient evidence to pick one by arrival order. It would need a trusted correction or revision rule. Silently ignoring the second insert would turn accidental input order into a business rule.

## 9.1.6.3 Publish one measure and repair it from detail

Gold narrows the reusable silver detail to a report. Here its only window is from 09:00 up to 09:10 UTC.

```sql
INSERT INTO gold
SELECT site, COUNT(*)
FROM silver
WHERE occurred >= 0 AND occurred < 10
GROUP BY site
```

In the first publication, three arrivals yield two silver rows, so gold shows A=1 and B=1. After the delayed `e3` and the unknown-site `e4` arrive, bronze has five deliveries, silver has three dispatches, and the reject table points to the fifth arrival. Gold becomes A=2 and B=1. The late `e3` changes the original interval because its event time is 09:07. If there were several windows, their start times would also belong in the gold key. A daily report could either sum compatible interval counts or recompute from detail, depending on what the measure means.

Run [publish_dispatch_layers.py](code/9.1.6/publish_dispatch_layers.py) with `python code/9.1.6/publish_dispatch_layers.py`. It was run with Python 3.13.11 and SQLite 3.45.1. The script loads one permitted payload shape and takes full snapshots of silver, rejects, and gold. Each publish clears and rebuilds those tables in one SQLite transaction. Running it twice over the same inputs yields the same count. In the failure check, a sixth bronze arrival claims `e3` belongs to B. The conflicting silver insert rolls back publication. The previous silver and gold results survive, and the conflicting bronze arrival stays available because its ingestion committed separately.

On large inputs, Acme would need to recompute just the affected keys or windows and demonstrate that those updates agree with a full rebuild. Multiple separately published tables need an explicit way to tie their versions together. The three layer names supply neither a cross-table transaction nor a freshness deadline. Keep the latest successful publication and its input boundary visible, and track rejects and time spent behind incoming data so a partial view is apparent.

## 9.1.6.4 Try it yourself

During the second publication Acme's pipeline rejects `e4`, which arrived with an unknown code and occurred at minute 8. The owner verifies that this code means Site B. Assuming the conflicting sixth arrival has yet to occur, which layer would you change and what should the next publication show?

<details>
<summary>Worked answer</summary>

Update the approved site mapping used when bronze is read into silver. Keep the original delivery so a later audit can see the code the scanner sent. Rebuilding silver now yields four events and the fifth arrival no longer appears in the reject table for that run. Gold shows A=2 and B=2. The arrival landed after the first report, but its scan time belongs to the first window. A separately retained record of previous publications would show that the earlier valid result for the known inputs was A=2 and B=1.

</details>

A report is easier to trust when a reader can follow a number back to validated events and from there to what arrived. The choice of what one row means carries that reasoning into the analytical models in [9.2 Analytical data modelling](README.md#topic-9-2).

## 9.1.6.5 Complete runnable example

```python file=publish_dispatch_layers.py
import sqlite3
from contextlib import closing

FIRST_DELIVERIES = (
    ("e1", " a01 ", 2, 3),
    ("e2", "B01", 4, 6),
    ("e1", " a01 ", 2, 8),
)
LATER_DELIVERIES = (("e3", "A01", 7, 12), ("e4", "X99", 8, 13))

SCHEMA = """
    CREATE TABLE bronze (
        arrival_id INTEGER PRIMARY KEY,
        event_id TEXT NOT NULL,
        code TEXT NOT NULL,
        occurred INTEGER NOT NULL,
        arrived INTEGER NOT NULL
    );
    CREATE TABLE aliases (code TEXT PRIMARY KEY, site TEXT NOT NULL);
    INSERT INTO aliases VALUES ('A01', 'A'), ('B01', 'B');
    CREATE VIEW resolved AS
        SELECT b.arrival_id, b.event_id, b.occurred, a.site
        FROM bronze AS b
        LEFT JOIN aliases AS a ON a.code = UPPER(TRIM(b.code));
    CREATE TABLE rejects (arrival_id INTEGER PRIMARY KEY, reason TEXT NOT NULL);
    CREATE TABLE silver (
        event_id TEXT PRIMARY KEY, site TEXT NOT NULL, occurred INTEGER NOT NULL
    );
    CREATE TABLE gold (site TEXT PRIMARY KEY, dispatches INTEGER NOT NULL);
"""


def land(db, deliveries):
    with db:
        db.executemany(
            "INSERT INTO bronze(event_id, code, occurred, arrived) VALUES (?, ?, ?, ?)",
            deliveries,
        )


def publish(db):
    with db:
        db.execute("DELETE FROM rejects")
        db.execute("""
            INSERT INTO rejects
            SELECT arrival_id, 'unknown site code'
            FROM resolved
            WHERE site IS NULL
        """)
        db.execute("DELETE FROM silver")
        db.execute("""
            INSERT INTO silver
            SELECT DISTINCT event_id, site, occurred
            FROM resolved
            WHERE site IS NOT NULL
        """)
        db.execute("DELETE FROM gold")
        db.execute("""
            INSERT INTO gold
            SELECT site, COUNT(*)
            FROM silver
            WHERE occurred >= 0 AND occurred < 10
            GROUP BY site
        """)


def read_gold(db):
    return db.execute("SELECT * FROM gold ORDER BY site").fetchall()


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.executescript(SCHEMA)

        land(db, FIRST_DELIVERIES)
        publish(db)
        first = read_gold(db)
        assert first == [("A", 1), ("B", 1)]
        print("First publication:", first)

        land(db, LATER_DELIVERIES)
        publish(db)
        revised = read_gold(db)
        assert revised == [("A", 2), ("B", 1)]
        assert db.execute("SELECT COUNT(*) FROM bronze").fetchone() == (5,)
        assert db.execute("SELECT COUNT(*) FROM silver").fetchone() == (3,)
        assert db.execute("SELECT * FROM rejects").fetchall() == [(5, "unknown site code")]
        publish(db)
        assert read_gold(db) == revised
        print("Revised publication:", revised)
        print("5 bronze deliveries, 3 silver events, 1 rejected delivery")

        land(db, (("e3", "B01", 7, 14),))
        try:
            publish(db)
        except sqlite3.IntegrityError:
            assert read_gold(db) == revised
            assert db.execute("SELECT site FROM silver WHERE event_id = 'e3'").fetchone() == (
                "A",
            )
            assert db.execute("SELECT COUNT(*) FROM bronze").fetchone() == (6,)
            print("Conflicting e3 kept the previous publication and raw evidence")
        else:
            raise AssertionError("Expected conflicting event ID to fail")


if __name__ == "__main__":
    main()
```

## Sources

- [Databricks, What is the medallion lakehouse architecture?](https://docs.databricks.com/aws/en/lakehouse/medallion). Describes raw bronze data, validation and deduplication in silver, and business-oriented gold data.
- [SQLite SELECT](https://www.sqlite.org/lang_select.html). Defines outer joins, grouping, and duplicate removal for the projections used here.
- [SQLite transaction control](https://www.sqlite.org/lang_transaction.html). Describes commit and rollback behavior shared by all tables in the example's publication transaction.

Verified on: 2026-12-29
