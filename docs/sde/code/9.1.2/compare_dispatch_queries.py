import sqlite3
from contextlib import closing

STATUS_SQL = "SELECT status FROM parcels WHERE parcel_id = ?"
COUNT_SQL = """
    SELECT site, COUNT(*)
    FROM dispatch_events
    WHERE dispatch_minute >= ? AND dispatch_minute < ?
    GROUP BY site
    ORDER BY site
"""


def dispatch(db, parcel, event, site, minute):
    with db:
        update = db.execute(
            "UPDATE parcels SET status = 'dispatched' "
            "WHERE parcel_id = ? AND status = 'pending'",
            (parcel,),
        )
        if update.rowcount != 1:
            return False
        db.execute(
            "INSERT INTO dispatch_events VALUES (?, ?, ?, ?)",
            (event, parcel, site, minute),
        )
    return True


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute(
                "CREATE TABLE parcels ("
                "parcel_id TEXT PRIMARY KEY, status TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE dispatch_events ("
                "event_id TEXT PRIMARY KEY, parcel_id TEXT NOT NULL, "
                "site TEXT NOT NULL, dispatch_minute INTEGER NOT NULL)"
            )
            db.executemany(
                "INSERT INTO parcels VALUES (?, 'pending')",
                [("P17",), ("P18",), ("P19",)],
            )

        first = dispatch(db, "P17", "e1", "A", 2)
        second = dispatch(db, "P18", "e2", "B", 4)
        retry = dispatch(db, "P17", "e1", "A", 2)
        assert first and second and not retry
        try:
            dispatch(db, "P19", "e1", "A", 7)
        except sqlite3.IntegrityError:
            assert db.execute(STATUS_SQL, ("P19",)).fetchone() == ("pending",)
            print("P19 after conflicting event ID: pending")
        else:
            raise AssertionError("Expected duplicate event ID to fail")
        third = dispatch(db, "P19", "e3", "A", 7)
        assert third

        status = db.execute(STATUS_SQL, ("P17",)).fetchone()[0]
        counts = db.execute(COUNT_SQL, (0, 10)).fetchall()
        assert status == "dispatched"
        assert counts == [("A", 2), ("B", 1)]
        print("P17 status:", status)
        print("Counts:", counts)
        for label, query, parameters in (
            ("parcel lookup", STATUS_SQL, ("P17",)),
            ("site report", COUNT_SQL, (0, 10)),
        ):
            plan = db.execute("EXPLAIN QUERY PLAN " + query, parameters)
            print(label + ":", [row[3] for row in plan])


if __name__ == "__main__":
    main()
