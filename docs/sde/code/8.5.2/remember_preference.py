"""Store a cross-thread preference with a revision and expiry."""

from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


@dataclass(frozen=True)
class Scope:
    tenant: str
    subject: str


@dataclass(frozen=True)
class PreferenceEvent:
    revision: int
    style: str | None
    expires_at: int | None


SCHEMA = """
CREATE TABLE preference (
    tenant TEXT NOT NULL,
    subject TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT,
    revision INTEGER NOT NULL,
    expires_at INTEGER,
    PRIMARY KEY (tenant, subject, key)
)
"""


def apply_preference(db, scope, event):
    db.execute(
        """
        INSERT INTO preference (tenant, subject, key, value, revision, expires_at)
        VALUES (?, ?, 'brief_style', ?, ?, ?)
        ON CONFLICT (tenant, subject, key) DO UPDATE SET
            value = excluded.value,
            revision = excluded.revision,
            expires_at = excluded.expires_at
        WHERE excluded.revision > preference.revision
        """,
        (scope.tenant, scope.subject, event.style, event.revision, event.expires_at),
    )


def recall_preference(db, scope, now):
    row = db.execute(
        """
        SELECT value FROM preference
        WHERE tenant = ? AND subject = ? AND key = 'brief_style'
          AND value IS NOT NULL
          AND (expires_at IS NULL OR expires_at > ?)
        """,
        (scope.tenant, scope.subject, now),
    ).fetchone()
    return row[0] if row is not None else None


def main():
    caller = Scope("acme", "coordinator-17")
    first = PreferenceEvent(1, "detailed", 200)
    correction = PreferenceEvent(2, "concise", 200)
    forget = PreferenceEvent(3, None, None)

    with TemporaryDirectory() as directory:
        path = Path(directory) / "guide_memory.sqlite"
        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            db.execute(SCHEMA)
            apply_preference(db, caller, first)
            apply_preference(db, caller, correction)

        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            apply_preference(db, caller, first)
            assert recall_preference(db, caller, 150) == "concise"
            assert recall_preference(db, Scope("other", caller.subject), 150) is None
            assert recall_preference(db, Scope("acme", "coordinator-18"), 150) is None
            assert recall_preference(db, caller, 200) is None
            print("Across sessions:", recall_preference(db, caller, 150))
            print("At expiry:", recall_preference(db, caller, 200))
            apply_preference(db, caller, forget)

        with closing(sqlite3.connect(path, autocommit=False)) as db, db:
            apply_preference(db, caller, correction)
            assert recall_preference(db, caller, 150) is None
            print("After forgetting and replay:", recall_preference(db, caller, 150))


if __name__ == "__main__":
    main()
