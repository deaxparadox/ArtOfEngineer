from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

SCHEMA = """
CREATE TABLE talk_session (
    tenant TEXT, subject TEXT, session_id TEXT, acknowledged INTEGER,
    PRIMARY KEY (tenant, subject, session_id)
);
CREATE TABLE turn (
    tenant TEXT, subject TEXT, session_id TEXT, sequence INTEGER, text TEXT,
    PRIMARY KEY (tenant, subject, session_id, sequence)
);
"""


def accept_final(path, scope, sequence, text):
    with closing(sqlite3.connect(path, autocommit=True)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            outcome = update_turn(db, scope, sequence, text)
            db.execute("COMMIT")
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        return outcome


def update_turn(db, scope, sequence, text):
    head = db.execute("""
        SELECT acknowledged FROM talk_session
        WHERE tenant = ? AND subject = ? AND session_id = ?
    """, scope).fetchone()
    if head is None:
        return "unavailable", None
    (acknowledged,) = head

    if sequence <= acknowledged:
        saved = db.execute("""
            SELECT text FROM turn WHERE tenant = ? AND subject = ?
            AND session_id = ? AND sequence = ?
        """, (*scope, sequence)).fetchone()
        status = "replayed" if saved == (text,) else "conflict"
        return status, acknowledged
    if sequence != acknowledged + 1:
        return "gap", acknowledged

    db.execute("INSERT INTO turn VALUES (?, ?, ?, ?, ?)", (*scope, sequence, text))
    db.execute("""
        UPDATE talk_session SET acknowledged = ?
        WHERE tenant = ? AND subject = ? AND session_id = ?
    """, (sequence, *scope))
    return "accepted", sequence


def main():
    with TemporaryDirectory() as folder:
        database = Path(folder) / "voice.db"
        scope = ("acme", "sam", "voice-17")
        with closing(sqlite3.connect(database)) as db, db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO talk_session VALUES (?, ?, ?, 0)", scope)

        words = "Who signs off on Saturday entry?"
        accept_final(database, scope, 1, words)  # The client loses this acknowledgement.
        assert accept_final(database, scope, 1, words) == ("replayed", 1)
        assert accept_final(database, scope, 1, "A different completed turn.") == ("conflict", 1)
        assert accept_final(database, scope, 3, words) == ("gap", 1)
        assert accept_final(database, ("other", "sam", "voice-17"), 2, words) == (
            "unavailable", None,
        )
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT COUNT(*) FROM turn").fetchone() == (1,)
        print("reconnected at acknowledgement 1; exactly one committed turn")


if __name__ == "__main__":
    main()
