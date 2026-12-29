<a id="topic-9-1-2"></a>
# 9.1.2 OLTP vs OLAP

The scanner asks whether it can dispatch P17. A shift lead opens a report that compares an entire week across several sites. Both operations start from parcel data, and the first version of Acme's service runs both against the same database. When the report becomes popular, a scanning request has to compete with a query that reads a week of history. How did two SQL statements come to ask for such different jobs?

## 9.1.2.1 Record one dispatch completely

**Online transaction processing (OLTP)** serves a system's day-to-day operations. For Acme, recording one dispatch requires two writes. Mark the parcel as dispatched and keep the corresponding history event introduced in [9.1.1 Data lifecycle](QA-9.1.1-data-lifecycle.md#topic-9-1-1). If the app marks the parcel first and loses power before inserting the event, the next scanner sees `dispatched`, yet the report has no evidence of it. A **transaction** groups the two writes so the database can commit them together or undo them together. The all-or-nothing property is called atomicity. [3.4.1 ACID](QA-3.4.1-acid.md#topic-3-4-1)

The following excerpt is from the runnable example. The database already has one row per parcel, with each new parcel marked `pending`.

```python
with db:
    update = db.execute(
        "UPDATE parcels SET status = 'dispatched' "
        "WHERE parcel_id = ? AND status = 'pending'",
        (parcel,),
    )
    if update.rowcount != 1:
        return False
    db.execute(
        "INSERT INTO dispatch_events VALUES (?, ?, ?, ?)",
        (event, parcel, site, minute),
    )
```

The question marks bind supplied values to the statement. For P17 on the first call, the conditional update changes one row and `rowcount` is 1. The insert records `e1`. The SQLite connection uses `autocommit=False`, and exiting `with db:` commits on success or rolls back when an exception escapes. If a scanner repeats the request for P17, the update finds no pending row. Returning `False` skips a second insert. In this toy interface it means “no transition applied.” A real API may need to tell an accepted retry from a missing parcel.

The example also passes the already used ID `e1` for P19. Here the update *does* match a pending row, but the history table rejects the duplicate ID. The script catches the error outside the transaction block and reads P19 back as `pending`. The history still has one `e1` row. Repeating the operation with P19's intended ID, `e3`, commits the transition. That is the part a sequential update followed by an independent insert would miss.

## 9.1.2.2 Ask a question over many dispatches

**Online analytical processing (OLAP)** supports questions about collections of records. Acme's shortest report asks how many dispatches happened per site from 09:00 up to 09:10 UTC. It reads the committed history using the scan minute from the start of the hour.

```sql
SELECT site, COUNT(*)
FROM dispatch_events
WHERE dispatch_minute >= ? AND dispatch_minute < ?
GROUP BY site
ORDER BY site
```

With parameters 0 and 10, the filter keeps minutes 2, 4, and 7. `GROUP BY site` puts `e1` and `e3` in the A group and `e2` in the B group. `COUNT(*)` counts rows in each group. The result is A → 2 and B → 1. A site without a matching row is absent. A dashboard that must show sites with zero dispatches can start with the complete list of sites and join the counts to it.

Run [compare_dispatch_queries.py](code/9.1.2/compare_dispatch_queries.py) with `python code/9.1.2/compare_dispatch_queries.py`. The test used Python 3.13.11 and SQLite 3.45.1, with an in-memory database. `EXPLAIN QUERY PLAN` shows the strategy SQLite chose for each read. The observed plan used the primary-key index to locate P17. The report scanned `dispatch_events` and used a temporary tree structure to group the rows. The exact plan can change with indexes, data, and engine version. The three-row check demonstrates the query shapes and rollback behavior without measuring performance.

## 9.1.2.3 Give each workload room to run

An **index** is an auxiliary structure that helps locate rows by their values. It can reduce the work to look up one parcel or a narrow time range. A query covering most dispatches still needs to account for most of those events unless there is a suitable summary. Over a month and many sites, the report may also need to read site or carrier records. As reports grow, they can take processing time, memory, and storage bandwidth that the scanners need.

Acme can keep a separate analytical copy. A **column-oriented** layout stores values for the same field together so a report can read the site and time fields without reading every other field from each event. A **precomputed aggregate** saves a group result such as the hourly count per site. It makes a recurring dashboard cheaper to serve. A query that also needs carrier cannot reconstruct it from a site-only count. Acme would still need detailed data or a relevant summary.

Separating the workloads makes it easier to protect scanning latency. It also creates a data freshness obligation. The copy can lag and may need to combine data from several sources before publishing. For a few short reports, keeping the queries together can be simpler. Some engines support both workload shapes through **hybrid transactional and analytical processing (HTAP)**. Before moving either workload, inspect how much data the reports touch and whether scan-request latency rises when reports run. Even a read-only replica used for reporting can lag behind the source.

## 9.1.2.4 Try it yourself

The dispatch dashboard refreshes every 30 seconds. An operator proposes using its count to decide whether the next scan of P17 should be accepted. Which data would you consult and what would make the decision safe against simultaneous scans?

<details>
<summary>Worked answer</summary>

A site count cannot identify an individual parcel, and even a copy of P17's current status can be stale. Use the operational table and make the decision part of the conditional write. Once one transaction changes P17 from pending to dispatched, another successful transition from pending would require it to become pending again. Record the history event in that same transaction. For a real retry, the API can also look up the existing operation result by its stable ID.

</details>

The dispatch write needs an immediate outcome. The report can work from a published snapshot if the user knows how current it is. The next question is how often to refresh that snapshot. [9.1.3 Batch vs streaming](QA-9.1.3-batch-vs-streaming.md#topic-9-1-3)

## 9.1.2.5 Complete runnable example

```python file=compare_dispatch_queries.py
import sqlite3
from contextlib import closing

STATUS_SQL = "SELECT status FROM parcels WHERE parcel_id = ?"
COUNT_SQL = """
    SELECT site, COUNT(*)
    FROM dispatch_events
    WHERE dispatch_minute >= ? AND dispatch_minute < ?
    GROUP BY site
    ORDER BY site
"""


def dispatch(db, parcel, event, site, minute):
    with db:
        update = db.execute(
            "UPDATE parcels SET status = 'dispatched' "
            "WHERE parcel_id = ? AND status = 'pending'",
            (parcel,),
        )
        if update.rowcount != 1:
            return False
        db.execute(
            "INSERT INTO dispatch_events VALUES (?, ?, ?, ?)",
            (event, parcel, site, minute),
        )
    return True


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute(
                "CREATE TABLE parcels ("
                "parcel_id TEXT PRIMARY KEY, status TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE dispatch_events ("
                "event_id TEXT PRIMARY KEY, parcel_id TEXT NOT NULL, "
                "site TEXT NOT NULL, dispatch_minute INTEGER NOT NULL)"
            )
            db.executemany(
                "INSERT INTO parcels VALUES (?, 'pending')",
                [("P17",), ("P18",), ("P19",)],
            )

        first = dispatch(db, "P17", "e1", "A", 2)
        second = dispatch(db, "P18", "e2", "B", 4)
        retry = dispatch(db, "P17", "e1", "A", 2)
        assert first and second and not retry
        try:
            dispatch(db, "P19", "e1", "A", 7)
        except sqlite3.IntegrityError:
            assert db.execute(STATUS_SQL, ("P19",)).fetchone() == ("pending",)
            print("P19 after conflicting event ID: pending")
        else:
            raise AssertionError("Expected duplicate event ID to fail")
        third = dispatch(db, "P19", "e3", "A", 7)
        assert third

        status = db.execute(STATUS_SQL, ("P17",)).fetchone()[0]
        counts = db.execute(COUNT_SQL, (0, 10)).fetchall()
        assert status == "dispatched"
        assert counts == [("A", 2), ("B", 1)]
        print("P17 status:", status)
        print("Counts:", counts)
        for label, query, parameters in (
            ("parcel lookup", STATUS_SQL, ("P17",)),
            ("site report", COUNT_SQL, (0, 10)),
        ):
            plan = db.execute("EXPLAIN QUERY PLAN " + query, parameters)
            print(label + ":", [row[3] for row in plan])


if __name__ == "__main__":
    main()
```

## Sources

- [Microsoft Azure Architecture Center, Online analytical processing](https://learn.microsoft.com/en-us/azure/architecture/data-guide/relational-data/online-analytical-processing). Describes transaction and analysis workloads, reporting copies, and columnstore-based hybrid processing.
- [SQLite EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html). Explains `SEARCH`, `SCAN`, and temporary grouping structures.
- [Python 3.13 sqlite3, transaction control via autocommit](https://docs.python.org/3.13/library/sqlite3.html#transaction-control-via-the-autocommit-attribute). Documents the transaction mode and the connection context manager used by the example.

Verified on: 2026-12-29
