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
