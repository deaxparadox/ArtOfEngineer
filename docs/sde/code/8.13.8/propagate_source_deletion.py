from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE source (
    tenant TEXT, id TEXT, revision INTEGER, live INTEGER,
    PRIMARY KEY (tenant, id)
);
CREATE TABLE copy (
    tenant TEXT, source_id TEXT, source_revision INTEGER, kind TEXT, body TEXT,
    PRIMARY KEY (tenant, source_id, kind)
);
CREATE TABLE cleanup (
    tenant TEXT, source_id TEXT, revision INTEGER, done INTEGER DEFAULT 0,
    PRIMARY KEY (tenant, source_id, revision)
);
"""


def write_copy(db, tenant, source_id, revision, kind, body):
    with db:
        result = db.execute("""
            INSERT INTO copy
            SELECT tenant, id, revision, ?, ?
            FROM source
            WHERE tenant = ? AND id = ? AND revision = ? AND live = 1
            ON CONFLICT (tenant, source_id, kind) DO UPDATE
            SET source_revision = excluded.source_revision, body = excluded.body
        """, (kind, body, tenant, source_id, revision))
        return result.rowcount == 1


def read_copy(db, tenant, source_id, kind):
    row = db.execute("""
        SELECT copy.body FROM copy
        JOIN source ON source.tenant = copy.tenant AND source.id = copy.source_id
        WHERE copy.tenant = ? AND copy.source_id = ? AND copy.kind = ?
          AND source.live = 1 AND source.revision = copy.source_revision
    """, (tenant, source_id, kind)).fetchone()
    return row[0] if row else None


def delete_source(db, tenant, source_id, revision):
    with db:
        updated = db.execute("""
            UPDATE source SET revision = ?, live = 0
            WHERE tenant = ? AND id = ? AND revision < ?
        """, (revision, tenant, source_id, revision))
        if updated.rowcount:
            db.execute("INSERT INTO cleanup (tenant, source_id, revision) VALUES (?, ?, ?)",
                       (tenant, source_id, revision))
    return updated.rowcount == 1


def clean_next(db, tenant, source_id, revision):
    with db:
        updated = db.execute("""
            UPDATE cleanup SET done = 1
            WHERE tenant = ? AND source_id = ? AND revision = ? AND done = 0
        """, (tenant, source_id, revision))
        if updated.rowcount:
            db.execute("""
                DELETE FROM copy
                WHERE tenant = ? AND source_id = ? AND source_revision < ?
            """, (tenant, source_id, revision))
    return updated.rowcount == 1


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        source = "visit-17-note"
        db.executemany("INSERT INTO source VALUES (?, ?, ?, 1)",
                       [("acme", source, 10), ("other", source, 10)])
        db.commit()
        for kind in ("vector", "summary", "answer"):
            assert write_copy(db, "acme", source, 10, kind, "Site A review note")
        assert write_copy(db, "other", source, 10, "summary", "Other tenant note")

        db.execute("""
            CREATE TRIGGER fail_cleanup BEFORE INSERT ON cleanup
            BEGIN
                SELECT RAISE(ABORT, 'fixture cleanup failure');
            END
        """)
        db.commit()
        try:
            delete_source(db, "acme", source, 11)
        except sqlite3.IntegrityError as error:
            assert "fixture cleanup failure" in str(error)
        else:
            raise AssertionError("cleanup write should have failed")
        assert read_copy(db, "acme", source, "answer") == "Site A review note"
        db.execute("DROP TRIGGER fail_cleanup")
        db.commit()

        assert delete_source(db, "acme", source, 11)
        assert not delete_source(db, "acme", source, 11)
        assert read_copy(db, "acme", source, "answer") is None
        assert db.execute("SELECT COUNT(*) FROM copy WHERE tenant = 'acme'").fetchone() == (3,)
        assert not write_copy(db, "acme", source, 10, "summary", "Site A review note")

        assert clean_next(db, "acme", source, 11)
        assert not clean_next(db, "acme", source, 11)
        assert db.execute("SELECT COUNT(*) FROM copy WHERE tenant = 'acme'").fetchone() == (0,)
        assert read_copy(db, "other", source, "summary") == "Other tenant note"
        print("three Acme copies withheld before cleanup, then removed; other tenant retained")


if __name__ == "__main__":
    main()
