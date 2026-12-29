import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE site_version (
        site_key INTEGER PRIMARY KEY,
        site_id TEXT NOT NULL,
        region TEXT NOT NULL CHECK (region IN ('North', 'Central')),
        valid_from INTEGER NOT NULL,
        valid_to INTEGER,
        CHECK (valid_to IS NULL OR valid_from < valid_to),
        UNIQUE (site_id, valid_from)
    );
    CREATE UNIQUE INDEX one_open_version
        ON site_version(site_id) WHERE valid_to IS NULL;
    CREATE TABLE dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        occurred INTEGER NOT NULL,
        site_key INTEGER NOT NULL REFERENCES site_version(site_key)
    );
    INSERT INTO site_version(site_id, region, valid_from)
    VALUES ('A', 'North', 0), ('B', 'Central', 0);
"""

SITE_AT_EVENT = """
    SELECT site_key
    FROM site_version
    WHERE site_id = ? AND valid_from <= ?
      AND (valid_to IS NULL OR ? < valid_to)
"""

HISTORICAL_REPORT = """
    SELECT v.region, COUNT(*)
    FROM dispatch AS f
    JOIN site_version AS v ON v.site_key = f.site_key
    GROUP BY v.region
    ORDER BY v.region
"""

CURRENT_REPORT = """
    SELECT current.region, COUNT(*)
    FROM dispatch AS f
    JOIN site_version AS recorded ON recorded.site_key = f.site_key
    JOIN site_version AS current
      ON current.site_id = recorded.site_id AND current.valid_to IS NULL
    GROUP BY current.region
    ORDER BY current.region
"""


def move_site(db, site_id, region, effective):
    with db:
        current = db.execute(
            "SELECT site_key, valid_from FROM site_version "
            "WHERE site_id = ? AND valid_to IS NULL",
            (site_id,),
        ).fetchone()
        if current is None or effective <= current[1]:
            raise ValueError("Expected an existing site and a later effective minute")
        key, _ = current
        affected = db.execute(
            "SELECT 1 FROM dispatch WHERE site_key = ? AND occurred >= ? LIMIT 1",
            (key, effective),
        ).fetchone()
        if affected is not None:
            raise ValueError("Existing dispatches require restatement")
        db.execute("UPDATE site_version SET valid_to = ? WHERE site_key = ?", (effective, key))
        db.execute(
            "INSERT INTO site_version(site_id, region, valid_from) VALUES (?, ?, ?)",
            (site_id, region, effective),
        )


def record_dispatch(db, event_id, site_id, occurred):
    with db:
        matches = db.execute(SITE_AT_EVENT, (site_id, occurred, occurred)).fetchall()
        if len(matches) != 1:
            raise ValueError("Expected exactly one site version at event time")
        (site_key,) = matches[0]
        db.execute(
            "INSERT INTO dispatch VALUES (?, ?, ?)",
            (event_id, occurred, site_key),
        )


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        record_dispatch(db, "e1", "A", 2)
        record_dispatch(db, "e2", "B", 4)
        move_site(db, "A", "Central", 7)
        record_dispatch(db, "e3", "A", 7)  # Received at minute 12.
        record_dispatch(db, "e5", "A", 6)  # Received at minute 14.

        assignments = db.execute(
            "SELECT event_id, site_key FROM dispatch ORDER BY event_id"
        ).fetchall()
        assert assignments == [("e1", 1), ("e2", 2), ("e3", 3), ("e5", 1)]
        historical = db.execute(HISTORICAL_REPORT).fetchall()
        current = db.execute(CURRENT_REPORT).fetchall()
        assert historical == [("Central", 2), ("North", 2)]
        assert current == [("Central", 4)]
        print("Event-to-version keys:", assignments)
        print("Regions at dispatch:", historical, "| current regions:", current)

        try:
            move_site(db, "A", "Unrecognized", 20)
        except sqlite3.IntegrityError:
            assert db.execute(SITE_AT_EVENT, ("A", 20, 20)).fetchall() == [(3,)]
            assert db.execute(CURRENT_REPORT).fetchall() == current
            print("Invalid change rolled back. Site A still has version 3.")
        else:
            raise AssertionError("Expected the region constraint to reject the change")

        record_dispatch(db, "e6", "A", 9)
        try:
            move_site(db, "A", "North", 8)  # After the last move and before e6.
        except ValueError as error:
            assert error.args == ("Existing dispatches require restatement",)
            assert db.execute(SITE_AT_EVENT, ("A", 9, 9)).fetchall() == [(3,)]
            print("Backdated change requires restatement.")
        else:
            raise AssertionError("Expected the backdated change to be refused")

        try:
            record_dispatch(db, "unknown-site", "D", 5)
        except ValueError:
            assert db.execute("SELECT COUNT(*) FROM dispatch").fetchone() == (5,)
            print("Unresolved site stayed out of the published facts.")
        else:
            raise AssertionError("Expected dispatch with no site version to fail")


if __name__ == "__main__":
    main()
