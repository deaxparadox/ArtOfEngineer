import math
import sqlite3
from contextlib import closing

SCHEMA = """
    CREATE TABLE site (site_id TEXT PRIMARY KEY NOT NULL, name TEXT NOT NULL);
    CREATE TABLE dispatch (
        event_id TEXT PRIMARY KEY NOT NULL,
        site_id TEXT NOT NULL REFERENCES site(site_id),
        wait_minutes INTEGER NOT NULL CHECK (wait_minutes >= 0)
    );
    CREATE TABLE dispatch_tag (
        event_id TEXT NOT NULL REFERENCES dispatch(event_id),
        tag TEXT NOT NULL,
        PRIMARY KEY (event_id, tag)
    );
    CREATE TABLE backlog (
        site_id TEXT NOT NULL REFERENCES site(site_id),
        observed_minute INTEGER NOT NULL,
        pending INTEGER NOT NULL CHECK (pending >= 0),
        PRIMARY KEY (site_id, observed_minute)
    );

    INSERT INTO site VALUES ('A', 'Harbor'), ('B', 'Hill');
    INSERT INTO dispatch VALUES ('e1', 'A', 2), ('e2', 'B', 12), ('e3', 'A', 6);
    INSERT INTO dispatch_tag VALUES ('e1', 'fragile'), ('e1', 'priority'), ('e2', 'priority');
    INSERT INTO backlog VALUES ('A', 0, 8), ('A', 10, 5), ('B', 0, 4), ('B', 10, 3);
"""

DISPATCH_SUMMARY = """
    SELECT site_id, COUNT(*) AS dispatches, SUM(wait_minutes) AS total_wait
    FROM dispatch
    GROUP BY site_id
    ORDER BY site_id
"""

PRIORITY_SUMMARY = """
    SELECT COUNT(*), SUM(d.wait_minutes)
    FROM dispatch AS d
    WHERE EXISTS (
        SELECT 1
        FROM dispatch_tag AS t
        WHERE t.event_id = d.event_id AND t.tag = 'priority'
    )
"""

SITE_REPORT = """
    WITH sent AS (
        SELECT site_id, COUNT(*) AS dispatches
        FROM dispatch
        GROUP BY site_id
    )
    SELECT s.site_id, COALESCE(sent.dispatches, 0), b.pending
    FROM site AS s
    LEFT JOIN sent ON sent.site_id = s.site_id
    LEFT JOIN backlog AS b ON b.site_id = s.site_id AND b.observed_minute = 10
    ORDER BY s.site_id
"""


def main():
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.autocommit = False
        with db:
            db.executescript(SCHEMA)

        site_stats = db.execute(DISPATCH_SUMMARY).fetchall()
        assert site_stats == [("A", 2, 8), ("B", 1, 12)]
        average = sum(total for _, _, total in site_stats) / sum(
            count for _, count, _ in site_stats
        )
        assert math.isclose(average, 20 / 3)
        print("Site counts and minutes:", site_stats, "| fleet average:", round(average, 2))

        multiplied = db.execute("""
            SELECT COUNT(*), SUM(d.wait_minutes)
            FROM dispatch AS d
            LEFT JOIN dispatch_tag AS t ON t.event_id = d.event_id
        """).fetchone()
        priority = db.execute(PRIORITY_SUMMARY).fetchone()
        assert multiplied == (4, 22)
        assert priority == (2, 14)
        print("After joining tags:", multiplied, "| priority events only:", priority)

        snapshots = db.execute("""
            SELECT observed_minute, SUM(pending)
            FROM backlog
            GROUP BY observed_minute
            ORDER BY observed_minute
        """).fetchall()
        report = db.execute(SITE_REPORT).fetchall()
        assert snapshots == [(0, 12), (10, 8)]
        assert report == [("A", 2, 5), ("B", 1, 3)]
        print("Backlog at each observed minute:", snapshots)
        print("Dispatches by site with 09:10 backlog:", report)

        with db:
            db.execute("DELETE FROM backlog WHERE site_id = 'B' AND observed_minute = 10")
        assert db.execute(SITE_REPORT).fetchall() == [("A", 2, 5), ("B", 1, None)]
        print("Missing B observation stays unknown")


if __name__ == "__main__":
    main()
