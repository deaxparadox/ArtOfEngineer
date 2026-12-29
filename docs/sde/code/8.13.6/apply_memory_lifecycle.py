from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE preference (
    tenant TEXT NOT NULL, subject TEXT NOT NULL, key TEXT NOT NULL,
    revision INTEGER NOT NULL, value TEXT, expires_at INTEGER,
    PRIMARY KEY (tenant, subject, key)
);
"""


def apply(db, identity, revision, value, expiry):
    with db:
        row = db.execute("""
            INSERT INTO preference VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (tenant, subject, key) DO UPDATE
            SET revision = excluded.revision, value = excluded.value,
                expires_at = excluded.expires_at
            WHERE preference.revision < excluded.revision
            RETURNING revision
        """, (*identity, revision, value, expiry)).fetchone()
    return row is not None


def recall(db, identity, now):
    row = db.execute("""
        SELECT value FROM preference
        WHERE tenant = ? AND subject = ? AND key = ?
          AND value IS NOT NULL AND expires_at > ?
    """, (*identity, now)).fetchone()
    return row[0] if row else None


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        db.commit()
        identity = ("acme", "sam", "brief_style")
        other = ("other", "sam", "brief_style")
        assert apply(db, identity, 7, "concise", 90)
        assert apply(db, other, 7, "concise", 90)
        assert apply(db, identity, 8, "detailed", 100)
        assert recall(db, identity, 99) == "detailed"
        assert recall(db, identity, 100) is None
        assert apply(db, identity, 9, None, None)
        assert not apply(db, identity, 8, "detailed", 100)
        assert not apply(db, identity, 9, None, None)
        assert recall(db, identity, 80) is None
        assert recall(db, other, 80) == "concise"
        assert db.execute("""
            SELECT revision, value FROM preference WHERE tenant = 'acme'
        """).fetchone() == (9, None)
        print("revision 9 tombstone retained; corrected value gone; other tenant unaffected")


if __name__ == "__main__":
    main()
