<a id="topic-9-5-4"></a>
# 9.5.4 dbt (concept)

Acme already loads its dispatches into a warehouse. Two reports each contain a copy of the SQL that cleans site labels, and only one copy gets fixed when the scanner changes its padding. The reporting team wants one versioned definition of a cleaned dispatch and one place to check it before the daily counts are built.

## 9.5.4.1 Give the SQL a dependency it can declare

**dbt** is a tool for building data transformations in a warehouse or query engine. In the [ELT flow from 9.1.4](QA-9.1.4-etl-vs-elt.md#topic-9-1-4), the raw dispatch table is already loaded. dbt takes over the transformation. A **model** in this lesson is a SQL query that describes a relation, such as a table or view that the next model can read.

Acme declares the pre-existing table `raw_dispatches` as a **source** in its dbt project. The staged model uses `source` to reference that table.

```sql
select event_id, dispatch_day, upper(trim(site)) as site, wait_minutes
from {{ source('acme', 'raw_dispatches') }}
```

Double braces mark a **Jinja** expression. dbt evaluates these expressions while compiling the model to SQL for the configured engine. Here `source('acme', 'raw_dispatches')` resolves the declared source to a database relation and records the dependency. On the row for `e1`, trimming `" a "` and uppercasing produces A. This fixture starts after the device-to-site mapping and normalizes a known site label.

The site report uses `ref('stg_dispatches')` to refer to the model by its project name. dbt resolves the name and knows to build that model before this one. If someone types the staging table's physical name directly, the warehouse may execute the SQL successfully, but dbt has no `ref` call from which to infer the dependency.

```sql
{{ config(materialized='table') }}

select
    dispatch_day,
    site,
    count(*) as dispatches,
    count(wait_minutes) as observed_waits,
    sum(wait_minutes) as total_wait
from {{ ref('stg_dispatches') }}
group by dispatch_day, site
```

A **materialization** is how dbt realizes a model. A view stores its query definition. Readers execute that definition against the underlying relations. A table stores the calculated rows when the model is built. Here the staged model is a view and the site report is a table. An **incremental** model can update a subset of its persisted results. Its author still has to decide which records or dates need recomputation, including late changes to earlier days.

## 9.5.4.2 Check the staged grain before building the report

Acme expects one row per dispatch event. Its project declares two **data tests**, queries that look for violations of the expectations on the staged table. This model property declares that `event_id` must exist and be unique across its rows.

```yaml
models:
  - name: stg_dispatches
    columns:
      - name: event_id
        data_tests:
          - not_null
          - unique
```

In the clean fixture, the warehouse contains four events from 28 December. The staged IDs `e1`, `e2`, `e3`, and `e8` satisfy both tests. The final table aggregates them as in [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1).

| Site | Dispatches | Observed waits | Total wait |
| --- | ---: | ---: | ---: |
| A | 2 | 2 | 8 |
| B | 2 | 1 | 12 |

Acme then adds a second copy of `e1`. The stage view contains both copies, so `unique` fails. With `dbt build` and the default failure severity in this example, the dependent report is skipped. The previous report table still contains the valid results. This is a dependency gate within the build. Earlier models can already have changed, so a report that needs several tables to switch revisions together still needs its own publication boundary.

## 9.5.4.3 Put the model build inside the wider workflow

The **adapter** connects dbt to an engine and translates its model-building operations into that engine's commands. Run [build_dispatch_models.py](code/9.5.4/build_dispatch_models.py) using the [dbt lab setup](code/README.md#run-9-5). The fixture writes a minimal project and connection profile into a temporary directory and creates the source table in DuckDB. It runs dbt Core 1.11.11 with dbt-duckdb 1.11.1 and DuckDB 1.4.4 under Python 3.13.11. The script checks `run_results.json` for each build, queries the actual report rows, and verifies that the second build reports a failed uniqueness test and a skipped report model.

In a deployed pipeline, Airflow can wait for the raw input, start the transformation command, and decide what happens after it finishes. dbt can manage the dependencies among the selected SQL models and their tests within that step. The orchestrator still needs to pass the intended date or snapshot, bound retries, and keep warehouse results separate from Airflow task status. The dbt fixture rebuilds a tiny table over its whole source. A production run that publishes only one day would need model logic and an output contract for that interval.

## 9.5.4.4 Try it yourself

Acme adds a second report that reads `stg_dispatches` and breaks the wait totals down by site and hour. During `dbt build`, what should happen to the two reports when the staging model's uniqueness test fails? What additional field would the stage have to expose to support the new grouping?

<details>
<summary>Worked answer</summary>

Both selected reports should be blocked by the failing staging test if they declare that dependency through `ref`. The stage needs a dispatch time or a derived hour, kept at the same one-event grain. A date alone cannot distinguish the 09:00 interval from the 10:00 interval. The report can group those event rows by site and hour after the shared checks pass.

</details>

A schedule tells Acme which work to start. The task contract and the model tests tell it which results are ready to trust.

## 9.5.4.5 Complete runnable example

```python file=build_dispatch_models.py
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

PROJECT = """name: acme_dispatch
version: '1.0'
config-version: 2
profile: acme_dispatch
"""

PROFILE = """acme_dispatch:
  target: lab
  outputs:
    lab:
      type: duckdb
      path: dispatch.duckdb
      schema: main
      threads: 1
"""

MODEL_PROPERTIES = """version: 2
sources:
  - name: acme
    schema: main
    tables:
      - name: raw_dispatches
models:
  - name: stg_dispatches
    columns:
      - name: event_id
        data_tests:
          - not_null
          - unique
"""

STAGED = """
select event_id, dispatch_day, upper(trim(site)) as site, wait_minutes
from {{ source('acme', 'raw_dispatches') }}
"""

REPORT = """
{{ config(materialized='table') }}

select
    dispatch_day,
    site,
    count(*) as dispatches,
    count(wait_minutes) as observed_waits,
    sum(wait_minutes) as total_wait
from {{ ref('stg_dispatches') }}
group by dispatch_day, site
"""


def build(project):
    output = project / "target" / "run_results.json"
    output.unlink(missing_ok=True)
    command = [
        str(Path(sys.executable).with_name("dbt")), "build",
        "--project-dir", str(project), "--profiles-dir", str(project),
    ]
    result = subprocess.run(
        command,
        cwd=project,
        env={**os.environ, "DBT_SEND_ANONYMOUS_USAGE_STATS": "false"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    if not output.exists():
        raise RuntimeError(result.stdout + result.stderr)
    statuses = {
        row["unique_id"]: row["status"]
        for row in json.loads(output.read_text())["results"]
    }
    return result.returncode, statuses


def report(db):
    return db.execute("""
        SELECT site, dispatches, observed_waits, total_wait
        FROM site_day_dispatches ORDER BY site
    """).fetchall()


def main():
    with TemporaryDirectory() as folder:
        project = Path(folder)
        (project / "models").mkdir()
        for name, contents in {
            "dbt_project.yml": PROJECT,
            "profiles.yml": PROFILE,
            "models/dispatch.yml": MODEL_PROPERTIES,
            "models/stg_dispatches.sql": STAGED,
            "models/site_day_dispatches.sql": REPORT,
        }.items():
            (project / name).write_text(contents, encoding="utf-8")

        database = project / "dispatch.duckdb"
        with duckdb.connect(str(database)) as db:
            db.execute("""
                CREATE TABLE raw_dispatches AS
                SELECT * FROM (VALUES
                    ('e1', DATE '2026-12-28', ' a ', 2),
                    ('e2', DATE '2026-12-28', 'B', 12),
                    ('e3', DATE '2026-12-28', 'A', 6),
                    ('e8', DATE '2026-12-28', 'B', NULL)
                ) AS fixture(event_id, dispatch_day, site, wait_minutes)
            """)
        code, statuses = build(project)
        assert code == 0 and list(statuses.values()).count("pass") == 2
        assert statuses["model.acme_dispatch.site_day_dispatches"] == "success"

        with duckdb.connect(str(database)) as db:
            original = report(db)
            assert original == [("A", 2, 2, 8), ("B", 2, 1, 12)]
            db.execute("INSERT INTO raw_dispatches SELECT * FROM raw_dispatches WHERE event_id = 'e1'")

        code, statuses = build(project)
        assert code != 0
        assert any(key.startswith("test.acme_dispatch.unique_stg_dispatches_event_id.")
                   and status == "fail" for key, status in statuses.items())
        assert statuses["model.acme_dispatch.site_day_dispatches"] == "skipped"
        with duckdb.connect(str(database), read_only=True) as db:
            assert report(db) == original
        print("Clean dbt build:", original)
        print("Duplicate e1 failed the upstream test and skipped the downstream report.")


if __name__ == "__main__":
    main()
```

## Sources

- [dbt Developer Hub, ref](https://docs.getdbt.com/reference/dbt-jinja-functions/ref) and [source](https://docs.getdbt.com/reference/dbt-jinja-functions/source). Describe relation resolution and how dbt records dependencies.
- [dbt Developer Hub, About dbt build](https://docs.getdbt.com/reference/commands/build). Explains running models and tests in graph order and skipping dependent nodes after a test failure.
- [dbt Developer Hub, Materializations](https://docs.getdbt.com/docs/build/materializations). Describes views, tables, and incremental models.
- [dbt Developer Hub, Run results JSON file](https://docs.getdbt.com/reference/artifacts/run-results-json). Describes the result artifact used to check the observed model and test statuses.

Verified on: 2026-12-30
