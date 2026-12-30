import sqlite3
import sys
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from dispatch_pipeline import (
    CLEAN, DAY, DataQualityError, extract, publish, rows_in_report,
    seed_fixture, select_manifest, transform, write_parquet_once,
)
from run_dispatch_project import run_airflow


class DispatchProjectTest(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory(prefix="acme-dispatch-test-"))
        self.root = Path(folder)
        seed_fixture(self.root)

    def stage(self, revision):
        manifest = select_manifest(self.root, DAY, revision)
        bronze = extract(self.root, manifest)
        return manifest, transform(self.root, manifest, bronze)

    def test_raw_and_curated_preserve_expected_grains(self):
        manifest = select_manifest(self.root, DAY, 2)
        bronze = extract(self.root, manifest)
        self.assertEqual(pq.read_table(bronze)["event_id"].to_pylist(),
                         ["e1", "e2", "e1", "e8", "e3"])
        curated = transform(self.root, manifest, bronze)
        rows = pq.read_table(curated).to_pylist()
        self.assertEqual([row["event_id"] for row in rows], ["e1", "e2", "e3", "e8"])
        self.assertEqual(rows[0]["site"], "A")
        self.assertIsNone(rows[-1]["wait_minutes"])

    def test_replay_keeps_one_release_and_rejects_replaced_artifact(self):
        manifest, curated = self.stage(2)
        self.assertEqual(self.stage(2), (manifest, curated))
        self.assertEqual(publish(self.root, manifest, curated), manifest.reference)
        self.assertEqual(publish(self.root, manifest, curated), manifest.reference)
        with duckdb.connect(str(self.root / "warehouse.duckdb"), read_only=True) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM publication").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM fact").fetchone(), (4,))

        original = pq.read_table(curated)
        with self.assertRaisesRegex(DataQualityError, "different rows"):
            write_parquet_once(curated, original.slice(1))
        self.assertTrue(pq.read_table(curated).equals(original))

    def test_late_revision_wins_and_an_old_retry_cannot_reactivate(self):
        first = self.stage(1)
        corrected = self.stage(2)
        publish(self.root, *first)
        self.assertEqual(rows_in_report(self.root), [(1, "A", 1, 1, 2), (1, "B", 2, 1, 12)])
        publish(self.root, *corrected)
        publish(self.root, *first)
        self.assertEqual(rows_in_report(self.root), [(2, "A", 2, 2, 8), (2, "B", 2, 1, 12)])

    def test_missing_manifest_and_mismatched_counts_are_blockers(self):
        with self.assertRaisesRegex(DataQualityError, "No sealed source"):
            select_manifest(self.root, DAY, 9)
        manifest = select_manifest(self.root, DAY, 2)
        bronze = extract(self.root, manifest)
        inconsistent = replace(manifest, expected_by_site={"A": 1, "B": 2})
        with self.assertRaisesRegex(DataQualityError, "totals differ"):
            transform(self.root, inconsistent, bronze)
        self.assertEqual(rows_in_report(self.root), [])

    def test_conflicting_delivery_is_not_a_retry(self):
        with closing(sqlite3.connect(self.root / "source.sqlite", autocommit=False)) as db, db:
            db.execute("UPDATE delivery SET wait_minutes = 4 WHERE revision = 2 AND arrival_id = 3")
        manifest = select_manifest(self.root, DAY, 2)
        bronze = extract(self.root, manifest)
        with self.assertRaisesRegex(DataQualityError, "Conflicting deliveries for event e1"):
            transform(self.root, manifest, bronze)

    def test_warehouse_constraint_rolls_back_release(self):
        publish(self.root, *self.stage(1))
        before = rows_in_report(self.root)
        manifest, curated = self.stage(2)
        rows = pq.read_table(curated).to_pylist()
        rows[0]["wait_minutes"] = -1
        invalid = self.root / "invalid-curated.parquet"
        pq.write_table(pa.Table.from_pylist(rows, schema=CLEAN), invalid)
        with self.assertRaises(duckdb.ConstraintException):
            publish(self.root, manifest, invalid)
        self.assertEqual(rows_in_report(self.root), before)
        with duckdb.connect(str(self.root / "warehouse.duckdb"), read_only=True) as db:
            self.assertEqual(db.execute("SELECT revision FROM publication").fetchall(), [(1,)])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM fact WHERE revision = 2").fetchone(), (0,))

    def test_airflow_stops_publication_on_unknown_device(self):
        publish(self.root, *self.stage(2))
        before = rows_in_report(self.root)
        result = run_airflow(self.root, 3)
        log = (self.root / "airflow-r3" / "run.log").read_text()
        self.assertEqual(result, 1, log[-3000:])
        self.assertIn("Unknown device code 'X99' at arrival 6", log)
        with closing(sqlite3.connect(self.root / "airflow-r3" / "airflow.db")) as db:
            states = dict(db.execute("SELECT task_id, state FROM task_instance"))
        self.assertEqual(states, {
            "pin_input": "success",
            "land_parquet": "success",
            "validate_and_transform": "failed",
            "publish_report": "upstream_failed",
        })
        self.assertEqual(rows_in_report(self.root), before)
        with duckdb.connect(str(self.root / "warehouse.duckdb"), read_only=True) as db:
            self.assertEqual(db.execute("SELECT revision FROM publication").fetchall(), [(2,)])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM fact WHERE revision = 3").fetchone(), (0,))


if __name__ == "__main__":
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout, verbosity=2))
