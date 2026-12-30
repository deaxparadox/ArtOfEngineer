<a id="topic-9-5-3"></a>
# 9.5.3 Backfills

Acme learns that two published daily reports are incomplete. The pipeline used an early export for part of 28 December and missed `e3`. It also missed a Site B dispatch on the 29th. Today's report is correct and still running on its own schedule. The team needs to repair two days without replacing a third or counting old dispatches twice.

## 9.5.3.1 Choose the historical interval and input policy

A **backfill** creates or reprocesses outputs for a historical range. The question is which result each day should now represent. Reproducing an old publication uses its original input snapshot and transformation version. Repairing the report in this example uses a corrected input snapshot with the same counting rules. See [9.1.1 Data lifecycle](QA-9.1.1-data-lifecycle.md#topic-9-1-1) for why the distinction matters when investigating a number.

The target range is `[2026-12-28, 2026-12-30)` in UTC. It includes the 28th and 29th and excludes the 30th. Treating the end as exclusive lets adjacent backfills meet at their boundary without processing a day twice. Each corrected daily manifest pins the export revision and an independent expected count. The fixture supplies already bucketed, validated dispatch rows for each day. A real manifest would locate a sealed snapshot or a fixed set of files.

| Day | Published counts | Corrected staged counts |
| --- | --- | --- |
| 28 December | A=1, B=2 | A=2, B=2 |
| 29 December | A=1 | A=1, B=1 |
| 30 December | B=9 | Outside the backfill |

An archive might have no deliveries for one day. A sealed manifest explicitly confirming zero records supports an empty replacement for that day. A missing manifest supplies no such evidence. Discarding an old report because the export happens to be missing would turn a source outage into an official zero.

## 9.5.3.2 Stage the full range before making it visible

The lab's `build_range` loops over the day offsets. When start is the 28th and stop is the 30th, `(stop - start).days` is 2, so the loop visits offsets 0 and 1. The following excerpt is the selection and check inside each iteration.

```python
day = start + timedelta(days=offset)
manifest = archive.get(day)
if manifest is None:
    raise ValueError(f"Missing source manifest for {day}")
ids = {event for event, _ in manifest.events}
if len(ids) != len(manifest.events) or len(ids) != manifest.expected:
    raise ValueError(f"Incomplete or duplicated dispatch input for {day}")
```

The first comparison rejects a repeated ID, and the second compares the distinct input coverage with the expected count. The manifest for the 28th supplies `e1`, `e2`, `e3`, and `e8`. Those four rows yield two dispatches for each site. The 29th supplies `e10` for B and `e11` for A. If the 29th's input is unavailable, the build raises before publication and both existing daily reports survive.

A **staged** result has been built separately for checks before readers see it. In a larger job, Acme could write each staged day to a separate versioned location. It could compare source coverage, unique keys, counts per site, and expected differences before changing the published dataset. The intent here is to change only A on the 28th and B on the 29th. A change on the 30th would indicate incorrect bounds.

## 9.5.3.3 Guard promotion against another writer

Suppose a scheduled repair changes the 29th after this backfill starts. The backfill can no longer assume the version it reviewed is still the version it is replacing. The lab records the published versions while planning the run. Its final transaction verifies the current versions against that observation before replacing each day's counts.

```python
if previous == (build.version,):
    continue
if previous != (expected[build.day],):
    raise ValueError(f"Published version changed for {build.day}")
```

`build.version` combines the immutable input reference and counting-rule version. Equal versions represent the same deterministic output, so the code can recognize a repeat. A different current version requires review against the planned predecessor. In this fixture, `BEGIN IMMEDIATE` starts a SQLite write transaction before those checks. If the check fails on the second day after the first day has been replaced inside that transaction, rollback restores both days. Large backfills can obtain a similar visibility boundary by validating staged partitions before committing a versioned table snapshot. See [9.4.7 Small files](QA-9.4.7-small-files.md#topic-9-4-7).

Run [backfill_dispatch_days.py](code/9.5.3/backfill_dispatch_days.py) with `python code/9.5.3/backfill_dispatch_days.py`. The test used Python 3.13.11 and SQLite 3.45.1. It checks a missing manifest and simulates a stale observation for the 29th. Both leave the old reports visible. A successful promotion applies the expected changes while preserving B=9 on the 30th. Running the same promotion again leaves those results in place. The example stages and replaces two already published days in one local database. Distributed writers need a destination that can coordinate the chosen publication boundary.

## 9.5.3.4 Schedule the work within the available capacity

Airflow **catchup** lets a scheduler create missing scheduled runs. A backfill is an explicit request for past logical dates. Airflow 3.1.8 can select which existing run states are eligible for reprocessing. The `completed` policy allows another run for dates with finished runs, including failed runs. A dry run shows candidate logical dates. The actual scheduled set also depends on prior run states and the selected policy.

The Python lab uses an exclusive stop on the 30th. The Airflow 3.1.8 CLI asks for the earliest and latest logical dates, so the dry run specifies the 28th and 29th. With the DAG registered in the disposable [Airflow fixture](code/README.md#run-9-5), the following command listed both dates.

```sh
airflow backfill create --dag-id daily_dispatch \
    --from-date 2026-12-28 --to-date 2026-12-29 \
    --reprocess-behavior completed --max-active-runs 1 --dry-run
```

The dry run verifies the timetable's date selection. The Airflow fixture contains source data only for the 28th. The SQLite example above supplies both datasets and verifies the complete repair separately. Use backfill concurrency limits to retain capacity for the scheduled pipeline and the destination. Independent daily outputs can often run in parallel. A rolling total or a daily state built from the previous day may need an expanded rebuild range or a specific order. Airflow can run the tasks, while the pipeline's own publication logic decides what becomes visible.

## 9.5.3.5 Try it yourself

The 29th's old report says A=1. A corrected, sealed manifest explicitly says that day had zero dispatches. What should the backfill publish for that day? How does the answer change if the manifest is absent?

<details>
<summary>Worked answer</summary>

Preserve the verified empty result as a published revision for the 29th. In this fixture, replacing the day deletes the A row, inserts no new count rows, and records the new active version. A report that includes a complete list of sites can display zero for all of them. If the manifest is absent, retain the previous result and surface the missing input. The absence of data provides no evidence about how many dispatches occurred.

</details>

A backfill chooses when and for which data to run the transformations. The next lesson shows how dbt orders and checks the SQL models inside that transformation step. [9.5.4 dbt](QA-9.5.4-dbt-concept.md#topic-9-5-4)

## 9.5.3.6 Complete runnable example

```python file=backfill_dispatch_days.py
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import date, timedelta

FIRST = date(2026, 12, 28)
SECOND = date(2026, 12, 29)
STOP = date(2026, 12, 30)


@dataclass(frozen=True)
class Manifest:
    ref: str
    expected: int
    events: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class DayBuild:
    day: str
    version: str
    counts: tuple[tuple[str, int], ...]


ARCHIVE = {
    FIRST: Manifest("28-r2", 4, (("e1", "A"), ("e2", "B"), ("e3", "A"), ("e8", "B"))),
    SECOND: Manifest("29-r2", 2, (("e10", "B"), ("e11", "A"))),
}

SCHEMA = """
    CREATE TABLE active (day TEXT PRIMARY KEY NOT NULL, version TEXT NOT NULL);
    CREATE TABLE counts (
        day TEXT NOT NULL,
        site TEXT NOT NULL,
        dispatches INTEGER NOT NULL,
        PRIMARY KEY (day, site)
    );
    INSERT INTO active VALUES
        ('2026-12-28', '28-r1/counts-v1'),
        ('2026-12-29', '29-r1/counts-v1'),
        ('2026-12-30', '30-r1/counts-v1');
    INSERT INTO counts VALUES
        ('2026-12-28', 'A', 1), ('2026-12-28', 'B', 2),
        ('2026-12-29', 'A', 1), ('2026-12-30', 'B', 9);
"""


def build_range(start, stop, archive):
    if start >= stop:
        raise ValueError("Expected a nonempty half-open day range")
    outputs = []
    for offset in range((stop - start).days):
        day = start + timedelta(days=offset)
        manifest = archive.get(day)
        if manifest is None:
            raise ValueError(f"Missing source manifest for {day}")
        ids = {event for event, _ in manifest.events}
        if len(ids) != len(manifest.events) or len(ids) != manifest.expected:
            raise ValueError(f"Incomplete or duplicated dispatch input for {day}")
        totals = Counter(site for _, site in manifest.events)
        outputs.append(DayBuild(str(day), f"{manifest.ref}/counts-v1", tuple(sorted(totals.items()))))
    return outputs


def publish_range(db, outputs, expected):
    db.execute("BEGIN IMMEDIATE")
    try:
        for build in outputs:
            previous = db.execute(
                "SELECT version FROM active WHERE day = ?", (build.day,)
            ).fetchone()
            if previous == (build.version,):
                continue
            if previous != (expected[build.day],):
                raise ValueError(f"Published version changed for {build.day}")
            db.execute("DELETE FROM counts WHERE day = ?", (build.day,))
            db.executemany(
                "INSERT INTO counts VALUES (?, ?, ?)",
                [(build.day, site, count) for site, count in build.counts],
            )
            db.execute("UPDATE active SET version = ? WHERE day = ?", (build.version, build.day))
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def read_report(db):
    return db.execute("SELECT * FROM counts ORDER BY day, site").fetchall()


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.executescript(SCHEMA)
        old_report = read_report(db)
        observed = dict(db.execute("SELECT day, version FROM active"))

        try:
            build_range(FIRST, STOP, {FIRST: ARCHIVE[FIRST]})
        except ValueError:
            assert read_report(db) == old_report
            print("A missing 29 December manifest prevented publication.")
        else:
            raise AssertionError("Expected missing day to fail staging")

        outputs = build_range(FIRST, STOP, ARCHIVE)
        stale = {**observed, str(SECOND): "stale-observation"}
        try:
            publish_range(db, outputs, stale)
        except ValueError:
            assert read_report(db) == old_report
            assert dict(db.execute("SELECT day, version FROM active")) == observed
            print("A stale 29 December version rolled back both days.")
        else:
            raise AssertionError("Expected stale version to fail publication")

        publish_range(db, outputs, observed)
        new_report = read_report(db)
        assert new_report == [
            (str(FIRST), "A", 2), (str(FIRST), "B", 2),
            (str(SECOND), "A", 1), (str(SECOND), "B", 1),
            (str(STOP), "B", 9),
        ]
        publish_range(db, outputs, observed)
        assert read_report(db) == new_report
        print("Published report:", new_report)


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Airflow 3.1.8 Backfill](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/backfill.html). Describes historical run selection, reprocessing behavior, concurrency, and dry runs.
- [Apache Airflow 3.1.8 Dag Runs](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/dag-run.html). Defines data intervals and distinguishes catchup from an explicit backfill.
- [Apache Airflow 3.1.8 CLI reference, backfill create](https://airflow.apache.org/docs/apache-airflow/3.1.8/cli-and-env-variables-ref.html#create). Defines the minimum and maximum logical-date options for the dry run.
- [SQLite Transaction Control](https://www.sqlite.org/lang_transaction.html). Documents write transactions, `BEGIN IMMEDIATE`, and rollback.

Verified on: 2026-12-30
