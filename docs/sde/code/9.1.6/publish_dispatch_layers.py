import sqlite3
from contextlib import closing

FIRST_DELIVERIES = (
    ("e1", " a01 ", 2, 3),
    ("e2", "B01", 4, 6),
    ("e1", " a01 ", 2, 8),
)
LATER_DELIVERIES = (("e3", "A01", 7, 12), ("e4", "X99", 8, 13))

SCHEMA = """
    CREATE TABLE bronze (
        arrival_id INTEGER PRIMARY KEY,
        event_id TEXT NOT NULL,
        code TEXT NOT NULL,
        occurred INTEGER NOT NULL,
        arrived INTEGER NOT NULL
    );
    CREATE TABLE aliases (code TEXT PRIMARY KEY, site TEXT NOT NULL);
    INSERT INTO aliases VALUES ('A01', 'A'), ('B01', 'B');
    CREATE VIEW resolved AS
        SELECT b.arrival_id, b.event_id, b.occurred, a.site
        FROM bronze AS b
        LEFT JOIN aliases AS a ON a.code = UPPER(TRIM(b.code));
    CREATE TABLE rejects (arrival_id INTEGER PRIMARY KEY, reason TEXT NOT NULL);
    CREATE TABLE silver (
        event_id TEXT PRIMARY KEY, site TEXT NOT NULL, occurred INTEGER NOT NULL
    );
    CREATE TABLE gold (site TEXT PRIMARY KEY, dispatches INTEGER NOT NULL);
"""


def land(db, deliveries):
    with db:
        db.executemany(
            "INSERT INTO bronze(event_id, code, occurred, arrived) VALUES (?, ?, ?, ?)",
            deliveries,
        )


def publish(db):
    with db:
        db.execute("DELETE FROM rejects")
        db.execute("""
            INSERT INTO rejects
            SELECT arrival_id, 'unknown site code'
            FROM resolved
            WHERE site IS NULL
        """)
        db.execute("DELETE FROM silver")
        db.execute("""
            INSERT INTO silver
            SELECT DISTINCT event_id, site, occurred
            FROM resolved
            WHERE site IS NOT NULL
        """)
        db.execute("DELETE FROM gold")
        db.execute("""
            INSERT INTO gold
            SELECT site, COUNT(*)
            FROM silver
            WHERE occurred >= 0 AND occurred < 10
            GROUP BY site
        """)


def read_gold(db):
    return db.execute("SELECT * FROM gold ORDER BY site").fetchall()


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.executescript(SCHEMA)

        land(db, FIRST_DELIVERIES)
        publish(db)
        first = read_gold(db)
        assert first == [("A", 1), ("B", 1)]
        print("First publication:", first)

        land(db, LATER_DELIVERIES)
        publish(db)
        revised = read_gold(db)
        assert revised == [("A", 2), ("B", 1)]
        assert db.execute("SELECT COUNT(*) FROM bronze").fetchone() == (5,)
        assert db.execute("SELECT COUNT(*) FROM silver").fetchone() == (3,)
        assert db.execute("SELECT * FROM rejects").fetchall() == [(5, "unknown site code")]
        publish(db)
        assert read_gold(db) == revised
        print("Revised publication:", revised)
        print("5 bronze deliveries, 3 silver events, 1 rejected delivery")

        land(db, (("e3", "B01", 7, 14),))
        try:
            publish(db)
        except sqlite3.IntegrityError:
            assert read_gold(db) == revised
            assert db.execute("SELECT site FROM silver WHERE event_id = 'e3'").fetchone() == (
                "A",
            )
            assert db.execute("SELECT COUNT(*) FROM bronze").fetchone() == (6,)
            print("Conflicting e3 kept the previous publication and raw evidence")
        else:
            raise AssertionError("Expected conflicting event ID to fail")


if __name__ == "__main__":
    main()
