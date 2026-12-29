"""Guide's local teaching system; authenticated callers and data are fixtures."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from typing import Callable

CODE_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CODE_ROOT / "8.10.1"), str(CODE_ROOT / "8.10.2")]
from fuse_policy_ranks import reciprocal_rank_fusion
from rank_policy_terms import bm25

SCHEMA = """
CREATE TABLE source (
    tenant TEXT, doc TEXT, revision INTEGER, topic TEXT, body TEXT, readers TEXT,
    PRIMARY KEY (tenant, doc)
);
CREATE TABLE search_work (tenant TEXT, doc TEXT, PRIMARY KEY (tenant, doc));
CREATE TABLE indexed (tenant TEXT, doc TEXT, revision INTEGER, PRIMARY KEY (tenant, doc));
CREATE TABLE visit (tenant TEXT, owner TEXT, id TEXT, PRIMARY KEY (tenant, id));
CREATE TABLE reviewer (tenant TEXT, subject TEXT, PRIMARY KEY (tenant, subject));
CREATE TABLE run (
    tenant TEXT, owner TEXT, id TEXT, visit TEXT, day TEXT, doc TEXT,
    revision INTEGER, deadline INTEGER, phase TEXT, attempts INTEGER DEFAULT 0,
    PRIMARY KEY (tenant, owner, id)
);
CREATE TABLE draft (
    id INTEGER PRIMARY KEY, tenant TEXT, owner TEXT, run_id TEXT,
    UNIQUE (tenant, owner, run_id)
);
CREATE TABLE event (tenant TEXT, owner TEXT, run_id TEXT, kind TEXT);
"""


@dataclass(frozen=True)
class Actor:
    tenant: str
    subject: str

    def key(self):
        return self.tenant, self.subject


@dataclass(frozen=True)
class Evidence:
    doc: str
    revision: int
    topic: str
    text: str

    @property
    def citation(self):
        return self.doc, self.revision


@dataclass(frozen=True)
class Proposal:
    actor: Actor
    run: str
    visit: str
    day: str
    doc: str
    revision: int
    deadline: int


@dataclass(frozen=True)
class Selection:
    citation: tuple[str, int] | None = None
    complete: bool = True


@dataclass(frozen=True)
class Answer:
    status: str
    quote: str | None = None
    citation: tuple[str, int] | None = None


@contextmanager
def write(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def ingest(db, tenant, doc, revision, topic, body, readers):
    with write(db):
        row = db.execute("""
            INSERT INTO source VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (tenant, doc) DO UPDATE
            SET revision=excluded.revision, topic=excluded.topic,
                body=excluded.body, readers=excluded.readers
            WHERE excluded.revision > source.revision
            RETURNING revision
        """, (tenant, doc, revision, topic, body, json.dumps(sorted(readers)))).fetchone()
        if row:
            db.execute("INSERT OR IGNORE INTO search_work VALUES (?, ?)", (tenant, doc))
    return row is not None


def refresh(db):
    with write(db):
        pending = db.execute("""
            SELECT s.tenant, s.doc, s.revision, s.body IS NOT NULL
            FROM search_work AS w JOIN source AS s USING (tenant, doc)
        """).fetchall()
        for tenant, doc, revision, live in pending:
            if live:
                db.execute("INSERT OR REPLACE INTO indexed VALUES (?, ?, ?)",
                           (tenant, doc, revision))
            else:
                db.execute("DELETE FROM indexed WHERE tenant=? AND doc=?", (tenant, doc))
        db.execute("DELETE FROM search_work")
    return len(pending)


def eligible(db, actor, citation):
    doc, revision = citation
    row = db.execute("""
        SELECT topic, body, readers FROM source
        WHERE tenant=? AND doc=? AND revision=? AND body IS NOT NULL
    """, (actor.tenant, doc, revision)).fetchone()
    if row is None or actor.subject not in json.loads(row[2]):
        return None
    return Evidence(doc, revision, row[0], row[1])


def document_rank(db, actor, question, mode, neural=None):
    indexed = db.execute("SELECT doc, revision FROM indexed WHERE tenant=? ORDER BY doc",
                         (actor.tenant,)).fetchall()
    passages = {}
    for ref in indexed:
        evidence = eligible(db, actor, ref)
        if evidence and evidence.topic != "annotation":
            passages[evidence.doc] = evidence
    if not passages:
        return []

    lexical = [doc for doc, _ in bm25({key: p.text for key, p in passages.items()}, question)]
    if mode == "lexical":
        return [passages[key] for key in lexical]
    dense = neural.dense(actor, question, list(passages.values()))
    if mode == "dense":
        return [passages[key] for key in dense]
    keys = [key for key, _ in reciprocal_rank_fusion((lexical, dense))]
    ordered = [passages[key] for key in keys]
    if mode == "hybrid+rerank":
        return neural.rerank(question, ordered[:4]) + ordered[4:]
    if mode != "hybrid":
        raise ValueError("unknown retrieval mode")
    return ordered


class Guide:
    def __init__(self, db):
        self.db = db
        self.cache = {}

    def shortlist(self, actor, question, depth=2):
        snapshot = tuple(self.db.execute("SELECT doc, revision FROM indexed WHERE tenant=? ORDER BY doc",
                                         (actor.tenant,)))
        revisions = tuple(self.db.execute("SELECT doc, revision FROM source WHERE tenant=? ORDER BY doc",
                                          (actor.tenant,)))
        key = (actor, question, depth, snapshot, revisions)
        if key not in self.cache:
            ranked = document_rank(self.db, actor, question, "lexical")[:depth]
            self.cache[key] = tuple(item.citation for item in ranked)
        return [item for ref in self.cache[key] if (item := eligible(self.db, actor, ref))]

    def release(self, actor, topic, candidates, selection):
        offered = {evidence.citation for evidence in candidates}
        if not selection.complete:
            return Answer("incomplete")
        if selection.citation not in offered:
            return Answer("unanswerable")
        evidence = eligible(self.db, actor, selection.citation)
        if evidence is None or evidence.topic != topic:
            return Answer("unanswerable")
        return Answer("answered", evidence.text, evidence.citation)

    def ask(self, actor, question, topic, choose: Callable | None = None, *,
            mode="lexical", depth=2, neural=None):
        if mode == "lexical":
            candidates = self.shortlist(actor, question, depth)
        else:
            candidates = document_rank(self.db, actor, question, mode, neural)[:depth]
        if topic == "unsupported" or not candidates:
            return Answer("unanswerable")
        try:
            picked = choose(question, candidates) if choose else Selection(candidates[0].citation)
        except TimeoutError:
            return Answer("unavailable")
        return self.release(actor, topic, candidates, picked)


def record(db, actor, run, kind):
    db.execute("INSERT INTO event VALUES (?, ?, ?, ?)", (*actor.key(), run, kind))


def checkpoint(db, actor, run):
    row = db.execute("""
        SELECT visit, day, doc, revision, deadline, phase, attempts FROM run
        WHERE tenant=? AND owner=? AND id=?
    """, (*actor.key(), run)).fetchone()
    if row is None:
        return None
    return Proposal(actor, run, *row[:5]), row[5], row[6]


def trace(db, actor, run):
    return tuple(row[0] for row in db.execute("""
        SELECT kind FROM event WHERE tenant=? AND owner=? AND run_id=? ORDER BY rowid
    """, (*actor.key(), run)))


def ready_source(db, proposal):
    authority = db.execute("SELECT owner FROM visit WHERE tenant=? AND id=?",
                           (proposal.actor.tenant, proposal.visit)).fetchone()
    proof = eligible(db, proposal.actor, (proposal.doc, proposal.revision))
    return authority == (proposal.actor.subject,) and proof is not None and proof.topic == "entry"


def propose(db, actor, run, arguments, deadline):
    if type(arguments) is not dict or set(arguments) != {"visit", "day"}:
        raise ValueError("expected visit and day")
    visit, day = arguments["visit"], arguments["day"]
    if not isinstance(visit, str) or not isinstance(day, str) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("invalid review arguments")
    with write(db):
        row = db.execute("SELECT revision FROM source WHERE tenant=? AND doc='weekend'",
                         (actor.tenant,)).fetchone()
        if row is None:
            raise PermissionError("review unavailable")
        proposal = Proposal(actor, run, visit, day, "weekend", row[0], deadline)
        if not ready_source(db, proposal):
            raise PermissionError("review unavailable")
        db.execute("INSERT INTO run VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'waiting', 0)",
                   (*actor.key(), run, visit, day, proposal.doc, proposal.revision, deadline))
        record(db, actor, run, "proposal_created")
        return proposal


def approve(db, reviewer, shown, now):
    actor, run = shown.actor, shown.run
    with write(db):
        permission = db.execute("SELECT 1 FROM reviewer WHERE tenant=? AND subject=?",
                                reviewer.key()).fetchone()
        current = checkpoint(db, actor, run)
        if reviewer.tenant != actor.tenant or not permission or current != (shown, "waiting", 0):
            return False
        if now >= shown.deadline or not ready_source(db, shown):
            return False
        db.execute("UPDATE run SET phase='ready' WHERE tenant=? AND owner=? AND id=?",
                   (*actor.key(), run))
        record(db, actor, run, "approved")
        return True


def dispatch(db, actor, run, now, *, unavailable=False, lose_reply=False):
    with write(db):
        saved = checkpoint(db, actor, run)
        if saved is None:
            return "unavailable", None
        proposal, phase, attempts = saved
        if phase == "waiting":
            return phase, None
        if not ready_source(db, proposal):
            return "review_again", None

        receipt = db.execute("SELECT id FROM draft WHERE tenant=? AND owner=? AND run_id=?",
                             (*actor.key(), run)).fetchone()
        if receipt is None:
            if attempts >= 2 or now >= proposal.deadline:
                return "budget_exhausted", None
            db.execute("UPDATE run SET attempts=attempts+1 WHERE tenant=? AND owner=? AND id=?",
                       (*actor.key(), run))
            record(db, actor, run, "dispatch_attempt")
            if unavailable:
                return "retry_later", None
            receipt = (db.execute("INSERT INTO draft (tenant, owner, run_id) VALUES (?, ?, ?)",
                                  (*actor.key(), run)).lastrowid,)
    if lose_reply:
        raise TimeoutError("receipt lost after draft commit")
    with write(db):
        if not ready_source(db, proposal):
            return "review_again", None
        changed = db.execute("""
            UPDATE run SET phase='done'
            WHERE tenant=? AND owner=? AND id=? AND phase<>'done'
        """, (*actor.key(), run))
        if changed.rowcount:
            record(db, actor, run, "draft_confirmed")
    return "draft_created", receipt[0]


def connect(path):
    return sqlite3.connect(path, autocommit=True)


ACME = Actor("acme", "sam")
OTHER = Actor("other", "sam")
MANAGER = Actor("acme", "manager")
QUESTION = "Who approves Saturday entry at Site A?"
ENTRY = "The site access manager approves Saturday entry at Site A."
DOCS = (
    ("weekend", 10, "entry", ENTRY),
    ("contractor", 1, "badge", "C42 contractor badges expire seven days after issuance."),
    ("employee", 1, "badge", "E42 temporary employee badges expire thirty days after issuance."),
    ("escort", 1, "escort", "Visitors need an escort inside the Site A lab."),
    ("desk", 1, "arrival", "Visitors check in at the front desk on arrival."),
    ("map", 1, "arrival", "The Site A map shows the Saturday visitor entrance."),
    ("notice", 1, "annotation", "Fixture annotation attached to the review packet."),
)


def seed(db):
    db.executescript(SCHEMA)
    for doc, revision, topic, text in DOCS:
        ingest(db, "acme", doc, revision, topic, text, ("sam", "manager"))
    ingest(db, "other", "weekend", 4, "entry", "Saturday entry uses the other tenant desk.", ("sam",))
    with write(db):
        db.execute("INSERT INTO visit VALUES ('acme', 'sam', 'visit-17')")
        db.execute("INSERT INTO reviewer VALUES ('acme', 'manager')")
    refresh(db)


def demo(path):
    with closing(connect(path)) as db:
        seed(db)
        guide = Guide(db)
        answer = guide.ask(ACME, QUESTION, "entry")
        assert answer == Answer("answered", ENTRY, ("weekend", 10))
        assert guide.ask(OTHER, QUESTION, "entry").citation == ("weekend", 4)
        assert guide.ask(ACME, "Where is the cafeteria?", "unsupported").status == "unanswerable"
        assert guide.ask(ACME, QUESTION, "entry", lambda *_: Selection(("weekend", 10), complete=False)) == Answer("incomplete")
        assert guide.ask(ACME, QUESTION, "entry", lambda *_: Selection(("weekend", 4))) == Answer("unanswerable")
        assert guide.ask(ACME, "What is in the review packet?", "entry") == Answer("unanswerable")

        def timeout(*_):
            raise TimeoutError("fixture provider unavailable")

        assert guide.ask(ACME, QUESTION, "entry", timeout) == Answer("unavailable")
        try:
            propose(db, ACME, "wrong", {"visit": "visit-17", "day": True}, 100)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid arguments reached the action workflow")

        proposal = propose(db, ACME, "review-17", {"visit": "visit-17", "day": "2027-01-02"}, 100)
        assert dispatch(db, ACME, proposal.run, 10) == ("waiting", None)
        assert checkpoint(db, OTHER, proposal.run) is None and trace(db, OTHER, proposal.run) == ()

    with closing(connect(path)) as db:
        saved = checkpoint(db, ACME, proposal.run)[0]
        assert saved == proposal and approve(db, MANAGER, saved, 20)
        assert dispatch(db, ACME, proposal.run, 25, unavailable=True) == ("retry_later", None)
        try:
            dispatch(db, ACME, proposal.run, 30, lose_reply=True)
        except TimeoutError:
            pass
        else:
            raise AssertionError("receipt should be lost")

    def retry(now):
        with closing(connect(path)) as db:
            return dispatch(db, ACME, proposal.run, now)

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(retry, (105, 106))) == [("draft_created", 1)] * 2

    with closing(connect(path)) as db:
        assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)
        assert trace(db, ACME, proposal.run) == (
            "proposal_created", "approved", "dispatch_attempt", "dispatch_attempt", "draft_confirmed",
        )
        guide = Guide(db)
        assert guide.ask(ACME, QUESTION, "entry") == answer
        timed = propose(db, ACME, "review-budget", {"visit": "visit-17", "day": "2027-01-09"}, 130)
        assert approve(db, MANAGER, timed, 110)
        for now in (111, 112):
            assert dispatch(db, ACME, timed.run, now, unavailable=True) == ("retry_later", None)
        assert dispatch(db, ACME, timed.run, 113) == ("budget_exhausted", None)

        pending = propose(db, ACME, "review-revoked", {"visit": "visit-17", "day": "2027-01-09"}, 200)
        assert approve(db, MANAGER, pending, 110)
        assert ingest(db, "acme", "weekend", 11, "entry", ENTRY, ("manager",))
        assert dispatch(db, ACME, pending.run, 115) == ("review_again", None)
        assert db.execute("SELECT COUNT(*) FROM draft").fetchone() == (1,)
        assert db.execute("SELECT revision FROM indexed WHERE tenant='acme' AND doc='weekend'").fetchone() == (10,)
        assert guide.ask(ACME, QUESTION, "entry").status == "unanswerable"
        assert eligible(db, ACME, ("weekend", 10)) is None
        assert not ingest(db, "acme", "weekend", 10, "entry", ENTRY, ("sam",))
        assert ingest(db, "acme", "notice", 2, "annotation", None, ())
        assert refresh(db) == 2
        print("W10 cited; stale index and cached reply withheld after revocation")
        print("approval resumed; receipt recovered after timeout; drafts=1; tenant trace isolated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask", help="ask the fixed lexical path as the Acme fixture caller")
    parser.add_argument("--topic", choices=("entry", "badge", "escort", "arrival", "unsupported"),
                        default="entry")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "guide.db"
        if args.ask is None:
            demo(path)
        else:
            with closing(connect(path)) as db:
                seed(db)
                print(Guide(db).ask(ACME, args.ask, args.topic))


if __name__ == "__main__":
    main()
