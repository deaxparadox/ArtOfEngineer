import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE star_site (
        site_id TEXT PRIMARY KEY NOT NULL,
        site_name TEXT NOT NULL,
        region_code TEXT NOT NULL,
        region_name TEXT NOT NULL
    );
    CREATE TABLE snow_region (
        region_code TEXT PRIMARY KEY NOT NULL,
        region_name TEXT NOT NULL
    );
    CREATE TABLE snow_site (
        site_id TEXT PRIMARY KEY NOT NULL,
        site_name TEXT NOT NULL,
        region_code TEXT NOT NULL REFERENCES snow_region(region_code)
    );
    CREATE TABLE star_dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES star_site(site_id)
    );
    CREATE TABLE snow_dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES snow_site(site_id)
    );

    INSERT INTO snow_region VALUES ('N', 'North'), ('C', 'Central');
    INSERT INTO snow_site VALUES
        ('A', 'Harbor', 'N'), ('B', 'Hill', 'C'), ('C', 'Quayside', 'N');
    INSERT INTO star_site
        SELECT s.site_id, s.site_name, s.region_code, r.region_name
        FROM snow_site AS s JOIN snow_region AS r USING (region_code);
    INSERT INTO star_dispatch VALUES ('e1', 'A'), ('e2', 'B'), ('e3', 'A');
    INSERT INTO snow_dispatch SELECT event_id, site_id FROM star_dispatch;
"""

STAR_REPORT = """
    SELECT s.region_code, s.region_name, COUNT(*) AS dispatches
    FROM star_dispatch AS f
    JOIN star_site AS s ON s.site_id = f.site_id
    GROUP BY s.region_code, s.region_name
    ORDER BY s.region_code
"""

SNOW_REPORT = """
    SELECT r.region_code, r.region_name, COUNT(*) AS dispatches
    FROM snow_dispatch AS f
    JOIN snow_site AS s ON s.site_id = f.site_id
    JOIN snow_region AS r ON r.region_code = s.region_code
    GROUP BY r.region_code, r.region_name
    ORDER BY r.region_code
"""


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        expected = [("C", "Central", 1), ("N", "North", 2)]
        assert db.execute(STAR_REPORT).fetchall() == expected
        assert db.execute(SNOW_REPORT).fetchall() == expected
        print("Both reports:", expected)

        with db:
            # Simulate a partial refresh of the repeated region label.
            db.execute("UPDATE star_site SET region_name = 'Northern' WHERE site_id = 'A'")
        inconsistency = db.execute("""
            SELECT region_code, COUNT(DISTINCT region_name)
            FROM star_site
            GROUP BY region_code
            HAVING COUNT(DISTINCT region_name) > 1
        """).fetchall()
        assert inconsistency == [("N", 2)]
        print("Region labels after partial star refresh:", inconsistency)

        with db:
            star_rows = db.execute(
                "UPDATE star_site SET region_name = 'Northern' "
                "WHERE region_code = 'N' AND region_name <> 'Northern'"
            ).rowcount
            snow_rows = db.execute(
                "UPDATE snow_region SET region_name = 'Northern' WHERE region_code = 'N'"
            ).rowcount
        renamed = [("C", "Central", 1), ("N", "Northern", 2)]
        assert db.execute(STAR_REPORT).fetchall() == renamed
        assert db.execute(SNOW_REPORT).fetchall() == renamed
        print("Published rename:", renamed)
        print("Star rows changed: 1 partial +", star_rows, "| Snowflake rows:", snow_rows)


if __name__ == "__main__":
    main()
