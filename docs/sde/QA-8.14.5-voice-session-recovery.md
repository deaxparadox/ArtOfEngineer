<a id="topic-8-14-5"></a>
# 8.14.5 Session recovery

The coordinator finishes asking about Saturday entry. Guide stores the completed question, but the browser loses connectivity before receiving acknowledgement. On reconnect the client resends it. A new media stream is useful. It does not itself tell Guide whether the question was already accepted.

## 8.14.5.1 Recover conversation state separately from the connection

A **session** is the application-owned conversation and workflow context. A transport connection carries one period of interaction. A session may survive a broken connection. WebRTC, a set of browser real-time communication APIs, can reestablish connectivity in some conditions. Reopening that media path does not reconstruct the application’s completed turns, pending approval, or already-issued draft receipts.

Store an authenticated session reference bound to tenant and subject, a highest contiguous acknowledged turn sequence, and immutable accepted turn records. Acknowledgement means the application has durably accepted the turn. It does not imply the model answered it or a downstream draft exists. Keep the previously confirmed playout prefix, interruption status, and any effect receipts in their proper stores. On reconnect authorize the session again and start a new media generation. Retransmit only what the application’s replay contract can accept safely. If speech was never committed or enough media is missing, ask the caller to repeat it.

## 8.14.5.2 Reopen the committed turn after a lost acknowledgement

The fixture accepts final turns on one scoped session. Inside the transaction, Guide verifies the scope and sequence. An ordered new turn is inserted and the session acknowledgement is advanced together. A repeated sequence is compared to the saved text. A different payload at that same position is a conflict, and a sequence arriving ahead of the next one does not advance the acknowledgement.

```python
if sequence <= acknowledged:
    saved = db.execute(
        "SELECT text FROM turn WHERE tenant = ? AND subject = ? "
        "AND session_id = ? AND sequence = ?",
        (*scope, sequence),
    ).fetchone()
    return ("replayed" if saved == (text,) else "conflict"), acknowledged
```

Run [resume_committed_voice_turn.py](code/8.14.5/resume_committed_voice_turn.py) with Python 3.13 and SQLite. The test used SQLite 3.45.1. It reopens the database in a new connection after the first completion. The browser sees `replayed, 1` for its retry and there is one turn row. A gap and a different tenant are denied. In a deployed system the scope comes from authenticated and currently authorized session access; the fixture supplies it explicitly.

```python file=resume_committed_voice_turn.py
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
```

If accepting a turn should launch work, record the dispatch request in the same transaction or have a worker discover accepted turns durably. Starting from the same turn must reuse its operation identity and reconcile any existing effects. Run cleanup and retention over transcripts as ordinary sensitive data, using [8.13.6](QA-8.13.6-user-correction-deletion-and-retention.md#topic-8-13-6).

## 8.14.5.3 Try resuming during an old reply

Guide reconnects with one committed user turn and an assistant response marked interrupted. Which bytes should the browser automatically replay?

**Worked answer.** Discard old-generation audio. Recover committed conversation state and the last trustworthy playback acknowledgement. If a reply or work is still pending, surface that state through the new connection. Record the recovery outcome so a service-level metric can distinguish a recovered session from handling the question twice.

## Sources

- W3C specifies WebRTC connection and ICE-restart behavior. [WebRTC recommendation](https://www.w3.org/TR/webrtc/#dom-rtcpeerconnection-restartice)
- SQLite documents immediate transactions and atomic commit and rollback. [Transaction](https://www.sqlite.org/lang_transaction.html)
- LangGraph describes checkpoint persistence and session state recovery in graph-based systems. [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)

Verified on: 2026-12-29
