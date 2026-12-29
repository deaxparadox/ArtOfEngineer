<a id="topic-9-1-4"></a>
# 9.1.4 ETL vs ELT

Acme's dispatch export labels the same site with both `" a01 "` and `"A01"`. If the dashboard groups these strings as delivered, it shows a separate bucket for each. The export also includes a recipient contact reference used by the dispatch app. The analytical system is approved to receive event ID, scan minute, and device site code. The team has to decide what to clean before loading and what it can safely deal with afterward.

## 9.1.4.1 Establish the destination boundary first

To **extract** is to read records out of a source, such as a database export. To **transform** is to reshape the records or apply rules to them. To **load** is to write them to a destination that will store or serve them. The names **ETL** and **ELT** describe where the business transformation sits relative to that load. At Acme, the destination is an analytical store with a staging area and a published table. **Staging** is a restricted place for input prepared for further processing.

In the runnable example both approaches start by selecting the allowed fields. The source fixture stands in for a restricted export, and all contact references are invented.

```python
def extract(export):
    return [(event, code, minute) for event, code, minute, _contact in export]
```

The fourth value is read while unpacking the source record and dropped from the tuples sent downstream. In a deployed pipeline Acme could select only the permitted columns in its source query so even the exported file omits the contact field. Loading first can be a choice about when to map site codes. The data policy still decides which fields may cross the boundary.

## 9.1.4.2 ETL maps the site outside the destination

In **extract, transform, load (ETL)**, Acme turns scanner codes into canonical site IDs before writing the destination table. A Python worker could make this transformation from a CSV export, a comma-separated text file. Here the fixture supplies a list of rows ready to process.

```python
rows = [
    (event, SITE_MAP[code.strip(" ").upper()], minute)
    for event, code, minute in extracted
]
```

For `e1`, `strip(" ")` removes leading and trailing spaces. `upper()` changes `a01` to `A01`, and the mapping returns `A`. The worker then passes `("e1", "A", 2)` to SQLite. This example assumes site codes made from ASCII letters, digits, and spaces so the Python and SQL normalization rules agree. The smaller, typed output can simplify permissions and reduce the destination's processing. Recomputing a mapping in the future still needs access to an approved export with the original codes.

The lab constructs the list before inserting any of it. For code `X99`, the dictionary lookup raises `KeyError` and the worker never starts this load. A larger job would usually stream data in chunks or write to a hidden table first, then publish only after the necessary validation. Chunking changes how much can already have been written when an error happens.

## 9.1.4.3 ELT maps the site inside the destination

In **extract, load, transform (ELT)**, Acme loads the allowed fields with the original site code into staging. The destination's SQL engine transforms them into the output. That engine can join a large table of scans with a maintained site mapping without sending all the staged rows back through a Python worker.

```sql
INSERT INTO elt
SELECT s.event_id, a.site, s.minute
FROM stage AS s
LEFT JOIN aliases AS a ON a.code = UPPER(TRIM(s.code))
```

The `aliases` table maps normalized device codes to site IDs. A `LEFT JOIN` preserves each staged record and fills unmatched alias fields with SQL's missing-value marker, `NULL`. For `e1`, `TRIM` and `UPPER` produce `A01`, the join returns A, and the row matches ETL. For `e4`, code `X99` has no match. The `site NOT NULL` constraint in the output rejects publication. Using an inner join would drop the scan and let the report look complete, even though one record was omitted.

```text
                    -> normalize in Python -> load output
Approved fields ---+
                    -> load staging -> normalize with SQL
```

Because staging and publication commit separately, the ELT path retains `X99` for investigation. It deletes the old published rows and writes their replacement in one transaction. If the replacement fails, rollback restores the old rows. This also lets the worker retry publication without extracting the export again. Acme should expose that the previous result is still being served, especially if a supervisor could mistake it for this interval's final count.

## 9.1.4.4 Compare the two paths on the same data

Run [compare_transform_boundaries.py](code/9.1.4/compare_transform_boundaries.py) with `python code/9.1.4/compare_transform_boundaries.py`. It was run with Python 3.13.11 and SQLite 3.45.1. The in-memory database models the boundary at the first destination write. It uses a three-row initial ETL load and a full ELT rebuild. The ETL test for the bad code checks rejection before that additional load, and the ELT test checks that the previous published result survives. The example does not model credentials, network reads, or incremental ETL loads.

Both paths produced `[("e1", "A", 2), ("e2", "B", 4), ("e3", "A", 7)]`. With the extra fixture `e4`, ETL rejected before loading its row. ELT committed the staged row and rejected the new publication. The first behavior is suitable for a field or record that the destination may never hold. The second can speed up investigation and reprocessing for records that the destination is permitted to retain. Both paths need an explicit policy for invalid records, checks for the completeness of outputs, and a recovery procedure for failed runs.

## 9.1.4.5 Try it yourself

The Site A owner confirms that `X99` was a temporary alias for Site A. What does each path need to publish a corrected result? What changes if `X99` names different sites before and after a device move?

<details>
<summary>Worked answer</summary>

ETL needs the previously rejected record from an approved source or retained extract and the corrected mapping. ELT already has the staged record and can update the destination mapping before repeating publication. If the alias was reused, neither path can safely use a single timeless mapping for `X99`. Use a mapping with effective times and resolve it using the scan's event time. Record the mapping version so a replay can distinguish reproducing the original output from correcting it.

</details>

Acme has chosen where its data changes shape. Its next decision is where to keep table-shaped results and the source files that help explain them. [9.1.5 Lake, warehouse, and lakehouse](QA-9.1.5-lake-warehouse-and-lakehouse.md#topic-9-1-5)

## 9.1.4.6 Complete runnable example

```python file=compare_transform_boundaries.py
import sqlite3
from contextlib import closing

EXPORT = (
    ("e1", " a01 ", 2, "contact-p17"),
    ("e2", "B01", 4, "contact-p18"),
    ("e3", "A01", 7, "contact-p19"),
)
SITE_MAP = {"A01": "A", "B01": "B"}


def extract(export):
    return [(event, code, minute) for event, code, minute, _contact in export]


def load_etl(db, extracted):
    rows = [
        (event, SITE_MAP[code.strip(" ").upper()], minute)
        for event, code, minute in extracted
    ]
    with db:
        db.executemany("INSERT INTO etl VALUES (?, ?, ?)", rows)


def stage_elt(db, extracted):
    with db:
        db.executemany("INSERT INTO stage VALUES (?, ?, ?)", extracted)


def publish_elt(db):
    with db:
        db.execute("DELETE FROM elt")
        db.execute("""
            INSERT INTO elt
            SELECT s.event_id, a.site, s.minute
            FROM stage AS s
            LEFT JOIN aliases AS a ON a.code = UPPER(TRIM(s.code))
        """)


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute(
                "CREATE TABLE stage ("
                "event_id TEXT PRIMARY KEY, code TEXT, minute INTEGER)"
            )
            db.execute("CREATE TABLE aliases (code TEXT PRIMARY KEY, site TEXT)")
            db.executemany("INSERT INTO aliases VALUES (?, ?)", SITE_MAP.items())
            for table in ("etl", "elt"):
                db.execute(
                    f"CREATE TABLE {table} ("
                    "event_id TEXT PRIMARY KEY, site TEXT NOT NULL, minute INTEGER)"
                )

        extracted = extract(EXPORT)
        load_etl(db, extracted)
        stage_elt(db, extracted)
        publish_elt(db)
        etl = db.execute("SELECT * FROM etl ORDER BY event_id").fetchall()
        elt = db.execute("SELECT * FROM elt ORDER BY event_id").fetchall()
        assert etl == elt == [("e1", "A", 2), ("e2", "B", 4), ("e3", "A", 7)]
        print("ETL and ELT published:", elt)

        unknown = extract((("e4", "X99", 8, "contact-p20"),))
        try:
            load_etl(db, unknown)
        except KeyError as error:
            print("ETL rejected before load:", error.args[0])
        else:
            raise AssertionError("Expected ETL to reject the unknown site")

        stage_elt(db, unknown)
        try:
            publish_elt(db)
        except sqlite3.IntegrityError:
            assert db.execute("SELECT * FROM elt ORDER BY event_id").fetchall() == elt
            assert db.execute("SELECT code FROM stage WHERE event_id = 'e4'").fetchone() == (
                "X99",
            )
            print("ELT retained X99 in staging and kept the previous output")
        else:
            raise AssertionError("Expected ELT publication to reject the unknown site")


if __name__ == "__main__":
    main()
```

## Sources

- [Google Cloud BigQuery, Introduction to loading, transforming, and exporting data](https://docs.cloud.google.com/bigquery/docs/load-transform-export-intro?hl=en#elt-or-etl). Identifies the point of loading relative to transformation.
- [SQLite built-in scalar SQL functions](https://www.sqlite.org/lang_corefunc.html). Documents the default character handling of `TRIM` and ASCII behavior of `UPPER`.
- [SQLite SELECT](https://www.sqlite.org/lang_select.html#determination_of_input_data_from_clause_processing_). Describes outer joins and the `NULL` values for missing matches.
- [SQLite transaction control](https://www.sqlite.org/lang_transaction.html). Documents the transaction boundary underlying the failed-publication rollback.

Verified on: 2026-12-29
