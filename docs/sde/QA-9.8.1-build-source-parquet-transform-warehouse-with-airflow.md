<a id="topic-9-8-1"></a>
# 9.8.1 Build source → Parquet → transform → warehouse with Airflow

The 28 December dispatch report says Site A handled one departure. A recovered scan shows that P19 also left Site A during that day. Acme wants to rebuild the result from the recovered export and explain the change from the original scanner deliveries to the counts a manager can query. A retry should be able to finish that publication without counting the same dispatch again.

## 9.8.1.1 Start with the report and find the records that support it

The project uses a SQLite source and a DuckDB warehouse. SQLite holds the dispatch deliveries and a **manifest**, the record of which day and revision are ready to read and how many unique dispatches each site expects. DuckDB stores the analytical facts and exposes a view, a named query that groups the selected facts by site. Between them, Parquet files let Acme inspect what crossed each boundary. Airflow ties the handoffs to a daily UTC interval.

```text
SQLite manifest and deliveries
        |
        v
Bronze Parquet: five source deliveries
        |
        v
Curated Parquet: four unique dispatches
        |
        v
DuckDB facts -> current site report
```

For the fixture, minutes count forward from 00:00 UTC, so `e1` at 09:02 has minute 542. Revision 1 includes three events. Revision 2 adds the recovered `e3`, the dispatch for P19. The fixture commits each manifest with its deliveries and treats the committed snapshot as sealed. A later correction gets its own revision. Revision 3 exercises that boundary with an unknown device code, `X99`, that has no approved site.

| Event | Canonical site | Wait minutes | What arrives in revision 2 |
| --- | --- | ---: | --- |
| `e1` | A | 2 | Original and retry |
| `e2` | B | 12 | Original |
| `e3` | A | 6 | Recovered scan |
| `e8` | B | Missing | Original |

This separates a source delivery from a dispatch fact, as in [9.1.6 Medallion architecture](QA-9.1.6-medallion-architecture.md#topic-9-1-6). If the source rows were directly counted, A would appear to have three departures. If total wait were divided by all B dispatches, B's one known wait would be understated. The warehouse keeps the event grain and exposes the observed-wait count alongside the dispatch count.

## 9.8.1.2 Make each Airflow task hand over a small, named result

The [DAG definition](code/9.8.1/acme_dispatch_dag.py) uses the daily data-interval timetable from [9.5.1 Airflow DAGs](QA-9.5.1-airflow-dags.md#topic-9-5-1). The first task pins the manifest for the day in the task context and the revision in run configuration. The next two tasks produce different Parquet artifacts. Passing the outputs as arguments makes the dependencies explicit.

```python
selection = pin_input()
bronze = land_parquet(selection)
curated = validate_and_transform(selection, bronze)
publish_report(selection, curated)
```

At run time the DAG passes a manifest dictionary and file paths through XCom, Airflow's handoff for small task results. The source rows and transformed rows stay in the files. The local fixture runs all tasks against the same filesystem. A distributed deployment needs a shared artifact location with a way to commit complete versions.

In [the pipeline module](code/9.8.1/dispatch_pipeline.py), the extraction query selects both the day and revision and orders by arrival ID. The bronze layer records what the source sent. Arrival 1 and arrival 3 both identify `e1`, and both appear in `r2.parquet` with their original device codes. Collapsing them to one row here would erase the evidence the next task needs to decide whether the deliveries agree.

The writer builds a complete file at a temporary path and then creates the final name with a **hard link**, a second filesystem name for the same file. Using the same directory keeps that link on one filesystem. If a retry finds the final name, it checks the existing rows against the intended table. A match reuses the file. Different rows under the same revision fail. This keeps an incomplete write from appearing under the final name. The convention assumes that each source revision stays sealed across task reads and that access to the artifact directory is controlled by the pipeline.

## 9.8.1.3 Validate the change of grain before loading

The curated layer needs one fact per dispatch. The transform reads the bronze file, normalizes `" a01 "` to `"A01"`, and looks up Site A. Once the time and wait have passed their bounds checks, the following fragment compares the proposed fact with any earlier fact under the same event ID. `key` is the source event ID and `normalized` starts as an empty dictionary.

```python
fact = {"event_id": key, "site": site, "occurred_minute": minute, "wait_minutes": wait}
if key in normalized and normalized[key] != fact:
    raise DataQualityError(f"Conflicting deliveries for event {key}")
normalized[key] = fact
```

Arrival 1 creates `normalized["e1"]` with Site A, minute 542, and wait 2. Arrival 3 proposes the same dictionary values, so assigning them again leaves one entry. If arrival 3 instead reported wait 4, the exception would stop the run before the assignment could replace the original wait. That leaves a disagreement for an engineer to investigate without letting arrival order choose the published value.

The final dictionary for revision 2 has keys `e1`, `e2`, `e3`, and `e8`. Before writing curated Parquet, the worker compares its count by site with the manifest's A=2 and B=2. This catches a missing event when its removal changes a site total. If the wrong event replaces a valid event at the same site, the totals can still agree. Revision 3 fails at the earlier device lookup, which is why a count check alone would miss part of the contract.

## 9.8.1.4 Publish the selected revision in one warehouse transaction

The load reads the curated Parquet as an Arrow table and registers it as a queryable relation in DuckDB. Each stored fact is keyed by `(day, revision, event_id)`. The transaction writes the release record and facts, then advances the active revision for that day. The report view joins facts to the active revision, so it sees one selected revision per date. The conditional update follows the same rule as [9.5.2 Idempotent tasks and retries](QA-9.5.2-idempotent-tasks-and-retries.md#topic-9-5-2).

```sql
INSERT INTO active VALUES (?, ?)
ON CONFLICT (day) DO UPDATE SET revision = excluded.revision
WHERE excluded.revision > active.revision
```

The two `?` placeholders receive the day and proposed revision. When that day already has an active row, `excluded.revision` is the proposed value and `active.revision` is the stored one. If 1 is active and the load commits 2, `2 > 1` advances the pointer. A later replay of revision 1 tries `1 > 2`, which leaves the pointer at 2. A replay of revision 2 checks the prior manifest reference, transformation version, and loaded facts. Any new facts must commit with the pointer for the new revision to become visible.

Use the [project README](code/9.8.1/README.md) to run [run_dispatch_project.py](code/9.8.1/run_dispatch_project.py). The verified run used Python 3.13.11, Airflow 3.1.8, PyArrow 27.0.0, and DuckDB 1.4.4. Airflow processed 28 December UTC with all four tasks successful. The run checked five deliveries in bronze, four facts in curated Parquet, and these warehouse rows.

| Active revision | Site | Dispatches | Observed waits | Total wait minutes |
| ---: | --- | ---: | ---: | ---: |
| 2 | A | 2 | 2 | 8 |
| 2 | B | 2 | 1 | 12 |

The test harness executes a real local DAG run without starting a persistent Airflow deployment. The fixture handles one day with a few records in memory. Larger inputs need bounded reads and writes, and a multi-worker deployment needs shared storage and an appropriate warehouse commit and concurrency model.

## 9.8.1.5 Try it yourself

A new mapping policy changes a previously unknown code to Site B. An engineer proposes overwriting the old curated Parquet and then retrying the same release. What should Acme preserve, and what should the next run carry?

<details>
<summary>Worked answer</summary>

Keep the original deliveries and their prior result or failure record as evidence. Assign a new publication revision with a manifest and transformation version that describe the corrected inputs and rule. Stage and validate the new facts against the resulting source contract. Publish through the guarded warehouse transaction so readers can distinguish the old result from the correction.

</details>

## 9.8.1.6 Runnable project entry point

The following script is the entry point for the project. It uses [the pipeline module](code/9.8.1/dispatch_pipeline.py), [the DAG definition](code/9.8.1/acme_dispatch_dag.py), and the dependencies in the [project README](code/9.8.1/README.md).

```python file=run_dispatch_project.py
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from dispatch_pipeline import DAY, TRANSFORM_VERSION, rows_in_report, seed_fixture

PROJECT = Path(__file__).resolve().parent


def run_airflow(root, revision):
    home = root / f"airflow-r{revision}"
    dags = home / "dags"
    dags.mkdir(parents=True, exist_ok=True)
    for filename in ("acme_dispatch_dag.py", "dispatch_pipeline.py"):
        shutil.copy2(PROJECT / filename, dags / filename)
    env = {
        **os.environ,
        "ACME_PROJECT_ROOT": str(root),
        "AIRFLOW_HOME": str(home),
        "AIRFLOW__DATABASE__SQL_ALCHEMY_CONN": f"sqlite:///{home / 'airflow.db'}",
        "AIRFLOW__CORE__DAGS_FOLDER": str(dags),
        "AIRFLOW__CORE__LOAD_EXAMPLES": "False",
        "PYTHONPATH": str(dags),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    runner = """
import sys

import pendulum

from acme_dispatch_dag import dispatch_dag

end = pendulum.datetime(2026, 12, 29, tz="UTC")
run = dispatch_dag.test(
    logical_date=end, run_after=end, run_conf={"revision": int(sys.argv[1])}
)
print("DagRun:", run.state, run.data_interval_start, run.data_interval_end)
if run.data_interval_start != end.subtract(days=1) or run.data_interval_end != end:
    raise RuntimeError("Unexpected Airflow data interval")
raise SystemExit(0 if run.state == "success" else 1)
"""
    with (home / "run.log").open("w", encoding="utf-8") as log:
        subprocess.run(
            [str(Path(sys.executable).with_name("airflow")), "db", "migrate"],
            env=env, cwd=root, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=25,
        )
        result = subprocess.run(
            [sys.executable, "-c", runner, str(revision)],
            env=env, cwd=root, stdout=log, stderr=subprocess.STDOUT, timeout=40,
        )
    return result.returncode


def run_demo(root):
    seed_fixture(root)
    if run_airflow(root, 2):
        raise RuntimeError((root / "airflow-r2" / "run.log").read_text())
    bronze = pq.read_table(root / "bronze" / DAY / "r2.parquet")
    curated = pq.read_table(root / "curated" / DAY / f"r2-{TRANSFORM_VERSION}.parquet")
    report = rows_in_report(root)
    assert bronze.num_rows == 5 and curated.num_rows == 4
    assert report == [(2, "A", 2, 2, 8), (2, "B", 2, 1, 12)]
    print("Bronze deliveries:", bronze.num_rows, "| Curated dispatches:", curated.num_rows)
    print("Active warehouse report:", report)


def main():
    parser = argparse.ArgumentParser(description="Run the Acme dispatch project on local Airflow.")
    parser.add_argument("--workspace", type=Path, help="empty directory in which to keep the run")
    args = parser.parse_args()
    if args.workspace is not None:
        root = args.workspace.resolve()
        run_demo(root)
        print("Artifacts:", root)
    else:
        with TemporaryDirectory(prefix="acme-dispatch-") as folder:
            run_demo(Path(folder))


if __name__ == "__main__":
    main()
```

The retained workspace lets a reviewer follow any displayed number back to the deliveries that produced it. The next lesson checks what the same reviewer can see when publication fails. [9.8.2 Include tests and a README](QA-9.8.2-include-tests-and-a-readme.md#topic-9-8-2)

## Sources

- [Apache Airflow 3.1.8, Timetables](https://airflow.apache.org/docs/apache-airflow/3.1.8/authoring-and-scheduling/timetable.html) and [XComs](https://airflow.apache.org/docs/apache-airflow/3.1.8/core-concepts/xcoms.html). Describe the interval and small task handoffs used by the DAG.
- [Apache Arrow 27.0.0, Parquet write_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.write_table.html) and [read_table](https://arrow.apache.org/docs/python/generated/pyarrow.parquet.read_table.html). Document the Parquet artifact operations.
- [DuckDB 1.4, Import from Apache Arrow](https://duckdb.org/docs/1.4/guides/python/import_arrow) and [Transaction Management](https://duckdb.org/docs/1.4/sql/statements/transactions). Describe querying Arrow data and committing warehouse changes together.
- [DuckDB 1.4, INSERT Statement](https://duckdb.org/docs/1.4/sql/statements/insert) and [Python 3.13 os.link](https://docs.python.org/3.13/library/os.html#os.link). Document the guarded update and local file linking used for publication.

Verified on: 2026-12-30
