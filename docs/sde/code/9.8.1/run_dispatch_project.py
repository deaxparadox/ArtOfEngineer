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
