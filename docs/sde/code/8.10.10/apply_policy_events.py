from contextlib import closing
import sqlite3

SCHEMA = """
CREATE TABLE document (
    tenant TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    body TEXT,
    PRIMARY KEY (tenant, doc_id)
);
CREATE TABLE outbox (
    tenant TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    body TEXT,
    PRIMARY KEY (tenant, doc_id, revision)
);
"""


def apply_event(db, tenant, doc_id, revision, body):
    with db:
        changed = db.execute(
            """
            INSERT INTO document (tenant, doc_id, revision, body)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (tenant, doc_id) DO UPDATE
            SET revision = excluded.revision, body = excluded.body
            WHERE excluded.revision > document.revision
            RETURNING revision
            """,
            (tenant, doc_id, revision, body),
        ).fetchone()
        if changed is None:
            return False
        db.execute(
            "INSERT INTO outbox VALUES (?, ?, ?, ?)",
            (tenant, doc_id, revision, body),
        )
    return True


def main():
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.executescript(SCHEMA)
        db.commit()

        event = ("acme", "weekend-entry", 10, "Ask the site access manager.")
        assert apply_event(db, *event)
        assert not apply_event(db, *event)
        assert not apply_event(db, "acme", "weekend-entry", 9, "Ask the shift supervisor.")
        assert apply_event(db, "acme", "weekend-entry", 11, None)
        assert not apply_event(db, *event)

        # Make the outbox fail after the document update has run.
        db.execute("""
            CREATE TRIGGER fail_revision_12 BEFORE INSERT ON outbox
            WHEN NEW.revision = 12
            BEGIN
                SELECT RAISE(ABORT, 'simulated outbox failure');
            END
        """)
        db.commit()
        try:
            apply_event(db, "acme", "weekend-entry", 12, "Restored policy.")
        except sqlite3.IntegrityError as error:
            assert "simulated outbox failure" in str(error)
        else:
            raise AssertionError("outbox write should have failed")

        head = db.execute("SELECT revision, body FROM document").fetchone()
        events = db.execute("SELECT revision FROM outbox ORDER BY revision").fetchall()
        assert head == (11, None)
        assert events == [(10,), (11,)]
        print("head:", head, "outbox revisions:", [rev for (rev,) in events])


if __name__ == "__main__":
    main()
