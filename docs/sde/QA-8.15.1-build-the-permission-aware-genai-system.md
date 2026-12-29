<a id="topic-8-15-1"></a>
# 8.15.1 build the GenAI system in 17.2

A coordinator asks Guide who approves Saturday entry at Site A. A correct answer quotes W10, which names the site access manager. Later the same coordinator asks for a review draft for `visit-17`. That request crosses another boundary. Guide needs to retain the intent, wait for an authorized decision, and recover after a lost receipt without producing a second draft. This is the integrated exercise in [17.2](README.md#topic-17-2).

## 8.15.1.1 Start with a question whose source can change

Use the same local identity `sam` and document key `weekend` in Acme and another tenant. Their approved Saturday procedures differ. Persist each source with its tenant, document ID, revision, access control list, topic, and body. In this lab every source is one searchable passage. The `indexed` table stores a reference to the revision last published into search. An update or deletion also records pending search work in the same transaction. A worker can refresh only affected entries, and a late older write cannot undo a deletion or revocation. See [8.10.9](QA-8.10.9-stable-identifiers-provenance-and-citations.md#topic-8-10-9) and [8.10.10](QA-8.10.10-incremental-ingestion-and-deduplication.md#topic-8-10-10).

```text
Source + pending search work -> published reference
             |                            |
             +---- current scope check <--+
                          |
                   eligible evidence -> quote and citation
```

When the index still contains revision 10, Sam may lose access before the refresh that publishes revision 11. The program loads a reference only through the authoritative source table, with the current actor’s tenant, exact revision, and reader membership. If the new source is not searchable yet, there may temporarily be no answer for a user who still has access. A cached candidate list includes actor and version scope. Each candidate still passes the current check before use.

```python
if row is None or actor.subject not in json.loads(row[2]):
    return None
return Evidence(doc, revision, row[0], row[1])
```

The answer wrapper accepts a citation only from the offered eligible set and rechecks it at release. It can return `unanswerable`, `incomplete`, or `unavailable` without quoting saved text. The default command uses lexical retrieval and quotes the top eligible matching-topic passage. The companion exercise uses real local dense retrieval, reranking, and a language model that selects a citation. In both paths the text returned to the caller is the canonical authorized quote.

## 8.15.1.2 Give the write its own durable identity and review

A draft proposal freezes the tenant, subject, `visit-17`, review day, source reference, and deadline. Guide parses the date, checks who owns the visit, and saves the proposal in `waiting`. Another connection can read that record after a restart. An authorized reviewer sees the exact proposal. Approval only advances that record to `ready`. Before performing the write, Guide checks that the policy reference and caller scope are still current.

The local receiver and workflow share one SQLite database. An immediate transaction reserves the writer before reading the authority and draft state. In the same transaction, it checks the budget, debits the attempt, and inserts a draft under the unique tenant, subject, and run identity. After commit, the worker records that the run saw the receipt in a separate transaction. That split makes it possible to simulate a timeout after the actual effect and before workflow confirmation. See [8.11.2 Checkpoint boundaries](QA-8.11.2-checkpoint-boundaries.md#topic-8-11-2).

```python
if receipt is None:
    if attempts >= 2 or now >= proposal.deadline:
        return "budget_exhausted", None
    # The transaction charges one attempt and may create one draft.
```

A retry first looks for a receipt under the same durable identity. If a prior attempt committed, Guide can confirm that draft after the deadline without authorizing another write. If there is no receipt, the deadline and two-attempt limit determine whether a new write may start. The lab’s clock is supplied as a fixture input. A deployment needs a trusted clock, authority checks at the effect boundary, and an idempotency contract at any remote receiver.

## 8.15.1.3 Reproduce the failures at the normal boundaries

Run from the SDE directory with Python 3.13 and SQLite 3.35 or newer. The lab was run with Python 3.13.11 and SQLite 3.45.1. The standard-library path needs no hosted endpoint, network service, or project data. It uses authenticated identity fixtures and a disposable database. Both the demo and the single-query mode are normal entry points for this local implementation.

```sh
python code/8.15.1/guide_lab.py
python code/8.15.1/guide_lab.py --ask 'Who approves Saturday entry at Site A?'
```

The run exercised a provider timeout and an incomplete choice, malformed draft arguments, a plain untrusted annotation carried as data, and a selected reference outside the offered set. It paused a valid proposal, reopened the database, approved the stored values, and injected an outage before the first effect and a lost reply after the successful commit. Two concurrent resume callers then received the same receipt. Acme’s stale search entry could no longer release W10 after revocation. An already approved second proposal was also blocked, and the other tenant could not see Acme’s checkpoint or trace.

| Roadmap exercise | Evidence to read or rerun |
| --- | --- |
| [17.2.1](README.md#topic-17-2-1) | Scoped ingestion, lexical retrieval, citations, explicit abstention |
| [17.2.2](README.md#topic-17-2-2) | Versioned comparison in [8.15.2](QA-8.15.2-defend-model-retrieval-and-orchestration-choices.md#topic-8-15-2) |
| [17.2.3](README.md#topic-17-2-3) | Persisted proposal, exact review, typed draft and bounded dispatch |
| [17.2.4](README.md#topic-17-2-4) | Prepared outage, interrupted workflow, stale source and partial result |
| [17.2.5](README.md#topic-17-2-5) | Revocation before refresh, one committed draft, scoped cache and traces |
| [17.2.6](README.md#topic-17-2-6) | Paired workflow comparison, latency, resource accounting, limitations |

The demo models partial streaming as a proposal with incomplete status. A streaming server would have to test the real transport and ensure it does not release protected output before the complete selection and current eligibility check. The local test checks observable effects and authority gates with prepared inputs.

## 8.15.1.4 Try making the refresh worker late

After the policy revocation, leave the index at W10 and let a background job resend the old source ingest. Does the policy answer come back?

**Worked answer.** The upsert checks the new revision against the current head, so revision 10 cannot overwrite 11. An index or cache hit must resolve that exact revision under current scope and fails. The system can report unavailable evidence while the index catches up. That short interval is one of the failure cases to show when defending a system design.

## 8.15.1.5 Complete runnable implementation

The file [guide_lab.py](code/8.15.1/guide_lab.py) reuses the lexical ranking and reciprocal rank fusion helpers from [8.10.1](QA-8.10.1-lexical-retrieval-bm25-and-dense-retrieval.md#topic-8-10-1) and [8.10.2](QA-8.10.2-hybrid-fusion.md#topic-8-10-2). The lexical path runs directly. The evaluator supplies a neural adapter to the same rank and answer interfaces.

```python file=guide_lab.py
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
```

## Sources

- SQLite explains immediate transactions and serialization of writes across connections. [Transaction](https://www.sqlite.org/lang_transaction.html), [Isolation in SQLite](https://www.sqlite.org/isolation.html)
- W3C describes source identities and derivations in provenance records. [PROV Data Model](https://www.w3.org/TR/prov-dm/)
- OWASP documents per-request authorization and deny-by-default behavior. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- AWS explains stable intent identities, safe retries, and uncertain replies. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

Verified on: 2026-12-29
