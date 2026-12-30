# Acme daily dispatch pipeline

Airflow reads a sealed dispatch revision from SQLite, lands the raw deliveries in Parquet, turns them into one fact per dispatch, and publishes the complete revision to DuckDB. The example uses synthetic data for 28 December 2026 UTC.

## Run it locally

Use Python 3.13 on Linux with a local filesystem that supports hard links. The verified environment used Python 3.13.11, Airflow 3.1.8, PyArrow 27.0.0, and DuckDB 1.4.4.

Open this project directory and run the following commands.

```sh
dispatch_env=$(mktemp -d /tmp/acme-dispatch-venv.XXXXXX)
python -m venv "$dispatch_env"
. "$dispatch_env/bin/activate"
python -m pip install 'apache-airflow==3.1.8' \
    --constraint 'https://raw.githubusercontent.com/apache/airflow/constraints-3.1.8/constraints-3.13.txt'
python -m pip install 'pyarrow==27.0.0' 'duckdb==1.4.4'
python -m pip check
python -B run_dispatch_project.py
python -B test_dispatch_project.py
```

The runner creates a new source, warehouse, and Airflow metadata database in a temporary directory and removes them on exit. Airflow executes each task locally through `dag.test()`. To keep the files and logs, run this instead with a fresh workspace.

```sh
dispatch_workspace=$(mktemp -d /tmp/acme-dispatch-run.XXXXXX)
python -B run_dispatch_project.py --workspace "$dispatch_workspace"
python - "$dispatch_workspace" <<'PY'
import sys
from pathlib import Path

import duckdb

warehouse = Path(sys.argv[1]) / "warehouse.duckdb"
with duckdb.connect(str(warehouse), read_only=True) as db:
    print(db.execute("SELECT * FROM site_report ORDER BY day, site").fetchall())
PY
```

| File or directory | What to inspect |
| --- | --- |
| `source.sqlite` | Sealed manifests and deliveries, including repeated arrivals |
| `bronze/2026-12-28/r2.parquet` | Five deliveries in the corrected source revision |
| `curated/2026-12-28/r2-counts-v1.parquet` | Four validated dispatch facts |
| `warehouse.duckdb` | Report revisions, their facts, the active revision, and the `site_report` view |
| `airflow-r2/run.log` | Task status and the processed interval for the successful run |

Expected rows for revision 2 of `site_report` follow. `total_wait` only sums observed waits. The Site B parcel `e8` counts as dispatched even though its wait is missing.

| Day, UTC | Revision | Site | Dispatches | Observed waits | Total wait minutes |
| --- | ---: | --- | ---: | ---: | ---: |
| 2026-12-28 | 2 | A | 2 | 2 | 8 |
| 2026-12-28 | 2 | B | 2 | 1 | 12 |

## Follow the code

- [acme_dispatch_dag.py](acme_dispatch_dag.py) declares the four Airflow tasks and hands off the selected manifest and Parquet paths.
- [dispatch_pipeline.py](dispatch_pipeline.py) seeds the source, writes the two Parquet layers, checks the dispatch grain and source totals, and commits warehouse publications.
- [run_dispatch_project.py](run_dispatch_project.py) runs the successful fixture and checks the artifacts and report.
- [test_dispatch_project.py](test_dispatch_project.py) exercises missing and conflicting input, idempotent replay, correction order, warehouse rollback, and a failed Airflow run that leaves the prior report visible.

## Inputs and recovery

Revision 1 contains three distinct dispatches. Revision 2 adds the recovered `e3` at Site A. Revision 3 contains unknown code `X99` and is used by the failure test.

Airflow gets the day from its data interval and the revision from run configuration. The fixture uses one scheduled UTC day and a serialized writer for the local DuckDB file. Each Parquet artifact is named by day and revision. A repeated write must have the same contents. The publish task checks an existing warehouse revision for equality, and an older revision cannot move the active pointer backward. Allocate a new revision for a changed input snapshot or transformation policy.

During an investigation, compare the task state with the visible revision in `site_report`. A valid landing can exist even though transformation refused publication. A failed warehouse transaction leaves the previous active report and its facts in place. The project tests these properties with real Parquet and DuckDB files and a locally executed Airflow DAG. The fixtures are small enough to process in worker memory.

[Build lesson](../../QA-9.8.1-build-source-parquet-transform-warehouse-with-airflow.md#topic-9-8-1) · [Testing lesson](../../QA-9.8.2-include-tests-and-a-readme.md#topic-9-8-2)
