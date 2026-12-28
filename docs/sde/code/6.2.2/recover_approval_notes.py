"""Recover exact notes for surviving Guide revisions in a local SQLite drill."""

from contextlib import closing
import sqlite3


RECOVER_NOTES = """
UPDATE source_revision AS live
SET approval_note = old.approval_note
FROM pre_drop_notes AS old
WHERE live.tenant = old.tenant AND live.source_id = old.source_id
  AND live.revision = old.revision AND live.approval_note IS NULL
"""


def main() -> None:
    with closing(sqlite3.connect(":memory:")) as live, closing(
        sqlite3.connect(":memory:")
    ) as snapshot:
        live.execute("""
            CREATE TABLE source_revision (
                tenant TEXT NOT NULL,
                source_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                state TEXT NOT NULL,
                approval_note TEXT NOT NULL,
                PRIMARY KEY (tenant, source_id, revision)
            )
        """)
        live.executemany(
            "INSERT INTO source_revision VALUES (?, ?, ?, ?, ?)",
            [
                ("acme", "manual", 7, "published", "Reviewed Acme scope"),
                ("beta", "manual", 7, "published", "Reviewed Beta scope"),
            ],
        )
        live.commit()
        live.backup(snapshot)

        with live:
            live.execute("""
                UPDATE source_revision SET state = 'superseded'
                WHERE tenant = 'acme' AND source_id = 'manual' AND revision = 7
            """)
            live.execute("""
                INSERT INTO source_revision VALUES
                    ('acme', 'manual', 8, 'published', 'Reviewed revised scope')
            """)

        live.execute("ALTER TABLE source_revision DROP COLUMN approval_note")
        with live:
            live.execute("DELETE FROM source_revision WHERE tenant = 'beta'")
        live.execute("ALTER TABLE source_revision ADD COLUMN approval_note TEXT")
        assert live.execute("SELECT approval_note FROM source_revision").fetchall() == [
            (None,), (None,)
        ]

        live.execute("""
            CREATE TEMP TABLE pre_drop_notes (
                tenant TEXT NOT NULL,
                source_id TEXT NOT NULL,
                revision INTEGER NOT NULL,
                approval_note TEXT NOT NULL,
                PRIMARY KEY (tenant, source_id, revision)
            )
        """)
        notes = snapshot.execute(
            "SELECT tenant, source_id, revision, approval_note FROM source_revision"
        ).fetchall()
        with live:
            live.executemany("INSERT INTO pre_drop_notes VALUES (?, ?, ?, ?)", notes)
            restored = live.execute(RECOVER_NOTES).rowcount
            restored_on_retry = live.execute(RECOVER_NOTES).rowcount
            assert (restored, restored_on_retry) == (1, 0)

        rows = live.execute("""
            SELECT tenant, source_id, revision, state, approval_note
            FROM source_revision
            ORDER BY tenant, source_id, revision
        """).fetchall()
        assert rows == [
            ("acme", "manual", 7, "superseded", "Reviewed Acme scope"),
            ("acme", "manual", 8, "published", None),
        ]
        print("Restored Acme 7. Acme 8 still needs evidence. Beta stays deleted.")


if __name__ == "__main__":
    main()
