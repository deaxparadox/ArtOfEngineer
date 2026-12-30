import sqlite3
from contextlib import closing

SOURCE_SCHEMA = """
    CREATE TABLE parcels (parcel TEXT PRIMARY KEY NOT NULL, status TEXT NOT NULL);
    CREATE TABLE changes (
        position INTEGER PRIMARY KEY AUTOINCREMENT,
        op TEXT NOT NULL, parcel TEXT NOT NULL, status TEXT
    );
    CREATE TRIGGER capture_insert AFTER INSERT ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('upsert', NEW.parcel, NEW.status);
    END;
    CREATE TRIGGER capture_update AFTER UPDATE OF status ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('upsert', NEW.parcel, NEW.status);
    END;
    CREATE TRIGGER capture_delete AFTER DELETE ON parcels BEGIN
        INSERT INTO changes(op, parcel, status) VALUES ('delete', OLD.parcel, NULL);
    END;
"""

TARGET_SCHEMA = """
    CREATE TABLE replica (parcel TEXT PRIMARY KEY NOT NULL, status TEXT NOT NULL);
    CREATE TABLE progress (stream INTEGER PRIMARY KEY, position INTEGER NOT NULL);
"""


def seed_replica(source, target):
    with source:
        (boundary,) = source.execute("SELECT COALESCE(MAX(position), 0) FROM changes").fetchone()
        rows = source.execute("SELECT parcel, status FROM parcels").fetchall()
    with target:
        target.executemany("INSERT INTO replica VALUES (?, ?)", rows)
        target.execute("INSERT INTO progress VALUES (0, ?)", (boundary,))
    return boundary


def changes_after(source, boundary):
    with source:
        return source.execute("""
            SELECT position, op, parcel, status FROM changes
            WHERE position > ? ORDER BY position
        """, (boundary,)).fetchall()


def apply_changes(target, changes):
    with target:
        (position,) = target.execute("SELECT position FROM progress WHERE stream = 0").fetchone()
        for seq, op, parcel, status in changes:
            if seq <= position:
                continue
            if op == "delete":
                target.execute("DELETE FROM replica WHERE parcel = ?", (parcel,))
            elif op == "upsert":
                target.execute("""
                    INSERT INTO replica VALUES (?, ?)
                    ON CONFLICT(parcel) DO UPDATE SET status = excluded.status
                """, (parcel, status))
            else:
                raise ValueError(f"Unexpected change operation: {op}")
            position = seq
        target.execute("UPDATE progress SET position = ? WHERE stream = 0", (position,))


def main():
    with (
        closing(sqlite3.connect(":memory:", autocommit=False)) as source,
        closing(sqlite3.connect(":memory:", autocommit=False)) as target,
    ):
        with source:
            source.executescript(SOURCE_SCHEMA)
            source.execute("INSERT INTO parcels VALUES ('P17', 'dispatched'), ('P18', 'dispatched')")
        with target:
            target.executescript(TARGET_SCHEMA)

        boundary = seed_replica(source, target)
        assert boundary == 2
        with source:
            source.execute("UPDATE parcels SET status = 'delivered' WHERE parcel = 'P17'")
        with source:
            source.execute("INSERT INTO parcels VALUES ('P19', 'dispatched')")
        with source:
            source.execute("DELETE FROM parcels WHERE parcel = 'P18'")
        source.execute("UPDATE parcels SET status = 'returned' WHERE parcel = 'P19'")
        source.rollback()

        batch = changes_after(source, boundary)
        assert batch == [
            (3, "upsert", "P17", "delivered"),
            (4, "upsert", "P19", "dispatched"),
            (5, "delete", "P18", None),
        ]
        apply_changes(target, batch)
        apply_changes(target, batch)
        final = target.execute("SELECT * FROM replica ORDER BY parcel").fetchall()
        assert final == [("P17", "delivered"), ("P19", "dispatched")]
        assert target.execute("SELECT position FROM progress").fetchone() == (5,)
        print("Snapshot position:", boundary, "| Committed changes:", batch)
        print("Replica after replay:", final)


if __name__ == "__main__":
    main()
