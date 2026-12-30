import json
import os
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

DAY = "2026-12-28"
TRANSFORM_VERSION = "counts-v1"
SITES = {"A01": "A", "B01": "B"}
RAW = pa.schema([
    ("arrival_id", pa.int32()),
    ("event_id", pa.string()),
    ("device_code", pa.string()),
    ("occurred_minute", pa.int32()),
    ("wait_minutes", pa.int32()),
])
CLEAN = pa.schema([
    ("event_id", pa.string()),
    ("site", pa.string()),
    ("occurred_minute", pa.int32()),
    ("wait_minutes", pa.int32()),
])

SOURCE_SCHEMA = """
    CREATE TABLE manifest (
        day TEXT NOT NULL, revision INTEGER NOT NULL, expected_by_site TEXT NOT NULL,
        PRIMARY KEY (day, revision)
    );
    CREATE TABLE delivery (
        day TEXT NOT NULL, revision INTEGER NOT NULL, arrival_id INTEGER NOT NULL,
        event_id TEXT NOT NULL, device_code TEXT NOT NULL,
        occurred_minute INTEGER NOT NULL, wait_minutes INTEGER,
        PRIMARY KEY (day, revision, arrival_id)
    );
"""

WAREHOUSE_SCHEMA = """
    CREATE TABLE publication (
        day DATE NOT NULL, revision INTEGER NOT NULL, manifest VARCHAR NOT NULL,
        transform VARCHAR NOT NULL,
        PRIMARY KEY (day, revision)
    );
    CREATE TABLE fact (
        day DATE NOT NULL, revision INTEGER NOT NULL, event_id VARCHAR NOT NULL,
        site VARCHAR NOT NULL CHECK (site IN ('A', 'B')),
        occurred_minute INTEGER NOT NULL CHECK (occurred_minute BETWEEN 0 AND 1439),
        wait_minutes INTEGER CHECK (wait_minutes >= 0),
        PRIMARY KEY (day, revision, event_id),
        FOREIGN KEY (day, revision) REFERENCES publication(day, revision)
    );
    CREATE TABLE active (
        day DATE PRIMARY KEY, revision INTEGER NOT NULL,
        FOREIGN KEY (day, revision) REFERENCES publication(day, revision)
    );
    CREATE VIEW site_report AS
    SELECT f.day, f.revision, f.site, COUNT(*) AS dispatches,
           COUNT(f.wait_minutes) AS observed_waits, SUM(f.wait_minutes) AS total_wait
    FROM fact f JOIN active a ON f.day = a.day AND f.revision = a.revision
    GROUP BY f.day, f.revision, f.site;
"""


class DataQualityError(ValueError):
    pass


@dataclass(frozen=True)
class Manifest:
    day: str
    revision: int
    expected_by_site: dict[str, int]

    @property
    def reference(self):
        return f"dispatch-{self.day}-r{self.revision}"


def seed_fixture(root):
    root.mkdir(parents=True, exist_ok=True)
    if any(root.iterdir()):
        raise ValueError(f"Choose an empty workspace: {root}")

    first = (
        (1, "e1", " a01 ", 542, 2),
        (2, "e2", "B01", 544, 12),
        (3, "e1", " a01 ", 542, 2),
        (4, "e8", "B01", 549, None),
    )
    corrected = (*first, (5, "e3", "A01", 547, 6))
    bad = (*corrected, (6, "e4", "X99", 548, 3))
    with closing(sqlite3.connect(root / "source.sqlite", autocommit=False)) as db, db:
        db.executescript(SOURCE_SCHEMA)
        for revision, rows, expected in (
            (1, first, {"A": 1, "B": 2}),
            (2, corrected, {"A": 2, "B": 2}),
            (3, bad, {"A": 2, "B": 2}),
        ):
            db.execute("INSERT INTO manifest VALUES (?, ?, ?)", (DAY, revision, json.dumps(expected)))
            db.executemany(
                "INSERT INTO delivery VALUES (?, ?, ?, ?, ?, ?, ?)",
                [(DAY, revision, *row) for row in rows],
            )
    with duckdb.connect(str(root / "warehouse.duckdb"), config={"threads": 1}) as db:
        db.execute(WAREHOUSE_SCHEMA)


def open_source(root):
    source_uri = (root / "source.sqlite").resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(source_uri, uri=True, autocommit=False)


def select_manifest(root, day, revision):
    if date.fromisoformat(day).isoformat() != day or type(revision) is not int or revision < 1:
        raise DataQualityError("Expected a calendar day and a positive integer revision")
    with closing(open_source(root)) as db:
        row = db.execute(
            "SELECT expected_by_site FROM manifest WHERE day = ? AND revision = ?",
            (day, revision),
        ).fetchone()
    if row is None:
        raise DataQualityError(f"No sealed source for {day} revision {revision}")
    return Manifest(day, revision, json.loads(row[0]))


def write_parquet_once(path, table):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".tmp") as temporary:
        pq.write_table(table, temporary.name)
        try:
            os.link(temporary.name, path)
        except FileExistsError:
            if not pq.read_table(path).equals(table):
                raise DataQualityError(f"Artifact already exists with different rows: {path.name}")
    return path


def extract(root, manifest):
    with closing(open_source(root)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT arrival_id, event_id, device_code, occurred_minute, wait_minutes
            FROM delivery WHERE day = ? AND revision = ? ORDER BY arrival_id
        """, (manifest.day, manifest.revision)).fetchall()
    table = pa.Table.from_pylist([dict(row) for row in rows], schema=RAW)
    path = root / "bronze" / manifest.day / f"r{manifest.revision}.parquet"
    return write_parquet_once(path, table)


def transform(root, manifest, bronze):
    normalized = {}
    for row in pq.read_table(bronze).to_pylist():
        key = row["event_id"]
        site = SITES.get(row["device_code"].strip().upper())
        minute = row["occurred_minute"]
        wait = row["wait_minutes"]
        if site is None:
            raise DataQualityError(
                f"Unknown device code {row['device_code']!r} at arrival {row['arrival_id']}"
            )
        if not key or not 0 <= minute < 1440 or (wait is not None and wait < 0):
            raise DataQualityError(f"Invalid event ID, time, or wait at arrival {row['arrival_id']}")
        fact = {"event_id": key, "site": site, "occurred_minute": minute, "wait_minutes": wait}
        if key in normalized and normalized[key] != fact:
            raise DataQualityError(f"Conflicting deliveries for event {key}")
        normalized[key] = fact
    counts = Counter(row["site"] for row in normalized.values())
    if counts != Counter(manifest.expected_by_site):
        raise DataQualityError("Clean dispatch totals differ from the source manifest")
    table = pa.Table.from_pylist([normalized[key] for key in sorted(normalized)], schema=CLEAN)
    path = root / "curated" / manifest.day / f"r{manifest.revision}-{TRANSFORM_VERSION}.parquet"
    return write_parquet_once(path, table)


def publish(root, manifest, curated):
    staged = pq.read_table(curated)
    key = (date.fromisoformat(manifest.day), manifest.revision)
    release = (manifest.reference, TRANSFORM_VERSION)
    with duckdb.connect(str(root / "warehouse.duckdb"), config={"threads": 1}) as db:
        db.register("staged_dispatches", staged)
        db.execute("BEGIN TRANSACTION")
        prior = db.execute(
            "SELECT manifest, transform FROM publication WHERE day = ? AND revision = ?", key
        ).fetchone()
        if prior is None:
            db.execute("INSERT INTO publication VALUES (?, ?, ?, ?)", (*key, *release))
            db.execute("""
                INSERT INTO fact
                SELECT ?, ?, event_id, site, occurred_minute, wait_minutes FROM staged_dispatches
            """, key)
        else:
            rows = db.execute("""
                SELECT event_id, site, occurred_minute, wait_minutes
                FROM fact WHERE day = ? AND revision = ? ORDER BY event_id
            """, key).fetchall()
            proposed = db.execute("""
                SELECT event_id, site, occurred_minute, wait_minutes
                FROM staged_dispatches ORDER BY event_id
            """).fetchall()
            if prior != release or rows != proposed:
                raise DataQualityError("Publication revision already identifies a different result")
        db.execute("""
            INSERT INTO active VALUES (?, ?)
            ON CONFLICT (day) DO UPDATE SET revision = excluded.revision
            WHERE excluded.revision > active.revision
        """, key)
        db.commit()
    return manifest.reference


def rows_in_report(root):
    with duckdb.connect(str(root / "warehouse.duckdb"), read_only=True) as db:
        return db.execute("""
            SELECT revision, site, dispatches, observed_waits, total_wait
            FROM site_report WHERE day = ? ORDER BY site
        """, (DAY,)).fetchall()
