"""Permission-aware invoice retrieval and durable action simulation."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import json
from math import sqrt
from pathlib import Path
import re
import sqlite3
from time import time
from uuid import uuid4


CORPUS = Path(__file__).with_name("corpus-v1.json")
CONCEPTS = {
    "current": {"current", "latest", "due", "today", "owed", "payable", "final"},
    "prior": {"prior", "previous", "last", "older", "opening", "carryover"},
    "paid": {"paid", "receipt", "remittance", "settled", "transfer", "posted"},
    "fee": {"fee", "surcharge", "contract"},
    "operations": {"warehouse", "pallet", "loading"},
}
TOKEN = re.compile(r"[a-z]+")
INVOICE = re.compile(r"\bF-\d+\b", re.I)
ACTION = "notify_review"
STRATEGIES = ("lexical", "dense", "hybrid", "rerank")
MAX_TURNS = 2


@dataclass(frozen=True)
class Scope:
    tenant: str
    actor: str


@dataclass(frozen=True)
class Evidence:
    doc_id: str
    revision: int
    amount: int
    kind: str


def tokens(text):
    return set(TOKEN.findall(text.lower())) - {"f", "what", "was", "is", "the", "a", "amount",
                                               "notify", "review"}


def intent(words):
    # Specific prior/paid/fee cues take precedence over generic payable wording.
    return next((field for field in ("prior", "paid", "fee", "current")
                 if words & CONCEPTS[field]), None)


def vector(words):
    return tuple(len(words & group) for group in CONCEPTS.values())


def cosine(a, b):
    norm = sqrt(sum(x*x for x in a) * sum(y*y for y in b))
    return sum(x*y for x, y in zip(a, b)) / norm if norm else 0.0


def score(query_words, row, strategy, lexical_weight):
    _, _, kind, text, _ = row
    indexed = tokens(text)
    lexical = len(query_words & indexed) / max(1, len(query_words))
    dense = cosine(vector(query_words), vector(indexed))
    if strategy == "lexical":
        return lexical
    if strategy == "dense":
        return dense
    return lexical_weight * lexical + (1 - lexical_weight) * dense


def ranked_candidates(words, wanted, candidates, strategy, lexical_weight):
    ranked = [(score(words, row, strategy, lexical_weight), row) for row in candidates]
    ranked = [item for item in ranked if item[0] > 0]
    ranked.sort(key=lambda item: (-item[0], item[1][0]))
    if strategy == "rerank":
        ranked = sorted(ranked[:3], key=lambda item: (item[1][2] != wanted, -item[0], item[1][0]))
    return ranked


class Store:
    def __init__(self, path):
        self.path = path
        with self.transaction(write=True) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    tenant TEXT, id TEXT, invoice TEXT, kind TEXT, text TEXT,
                    amount INTEGER, revision INTEGER NOT NULL, active INTEGER NOT NULL,
                    PRIMARY KEY (tenant, id)
                );
                CREATE TABLE IF NOT EXISTS acl (
                    tenant TEXT, doc_id TEXT, actor TEXT,
                    PRIMARY KEY (tenant, doc_id, actor)
                );
                CREATE TABLE IF NOT EXISTS search_index (
                    tenant TEXT, id TEXT, invoice TEXT, kind TEXT, text TEXT, revision INTEGER,
                    PRIMARY KEY (tenant, id)
                );
                CREATE TABLE IF NOT EXISTS scope_version (id INTEGER PRIMARY KEY, version INTEGER);
                INSERT OR IGNORE INTO scope_version VALUES (1, 0);
                CREATE TABLE IF NOT EXISTS result_cache (
                    tenant TEXT, actor TEXT, query TEXT, strategy TEXT, version INTEGER,
                    doc_id TEXT, revision INTEGER,
                    PRIMARY KEY (tenant, actor, query, strategy)
                );
                CREATE TABLE IF NOT EXISTS workflows (
                    tenant TEXT, actor TEXT, id TEXT, doc_id TEXT, revision INTEGER,
                    amount INTEGER, attempts INTEGER NOT NULL, phase TEXT NOT NULL,
                    approved_until REAL,
                    PRIMARY KEY (tenant, actor, id)
                );
                CREATE TABLE IF NOT EXISTS effects (
                    tenant TEXT, actor TEXT, workflow TEXT, tool TEXT, receipt TEXT NOT NULL,
                    PRIMARY KEY (tenant, actor, workflow, tool)
                );
                CREATE TABLE IF NOT EXISTS trace_events (
                    tenant TEXT, actor TEXT, workflow TEXT, event TEXT
                );
            """)

    @contextmanager
    def transaction(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db

    def changed(self, db):
        db.execute("UPDATE scope_version SET version = version + 1 WHERE id = 1")

    def ingest(self, tenant, doc_id, invoice, kind, text, amount, readers):
        with self.transaction(write=True) as db:
            db.execute("""
                INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, 1, 1)
                ON CONFLICT (tenant, id) DO UPDATE SET
                    invoice=excluded.invoice, kind=excluded.kind, text=excluded.text,
                    amount=excluded.amount, revision=documents.revision+1, active=1
            """, (tenant, doc_id, invoice, kind, text, amount))
            db.execute("DELETE FROM acl WHERE tenant = ? AND doc_id = ?", (tenant, doc_id))
            db.executemany("INSERT INTO acl VALUES (?, ?, ?)",
                           [(tenant, doc_id, actor) for actor in readers])
            self.changed(db)

    def refresh(self, tenant, doc_id):
        with self.transaction(write=True) as db:
            db.execute("DELETE FROM search_index WHERE tenant = ? AND id = ?", (tenant, doc_id))
            db.execute("""
                INSERT INTO search_index
                SELECT tenant, id, invoice, kind, text, revision FROM documents
                WHERE tenant = ? AND id = ? AND active = 1
            """, (tenant, doc_id))
            self.changed(db)

    def revoke(self, scope, doc_id):
        with self.transaction(write=True) as db:
            db.execute("DELETE FROM acl WHERE tenant = ? AND doc_id = ? AND actor = ?",
                       (scope.tenant, doc_id, scope.actor))
            self.changed(db)

    def delete(self, tenant, doc_id):
        with self.transaction(write=True) as db:
            db.execute("UPDATE documents SET active = 0 WHERE tenant = ? AND id = ?",
                       (tenant, doc_id))
            self.changed(db)

    def accessible(self, db, scope, doc_id, revision):
        return db.execute("""
            SELECT d.amount, d.kind FROM documents AS d
            JOIN acl AS a ON a.tenant = d.tenant AND a.doc_id = d.id
            WHERE d.tenant = ? AND a.actor = ? AND d.id = ?
              AND d.revision = ? AND d.active = 1
        """, (scope.tenant, scope.actor, doc_id, revision)).fetchone()

    def answer(self, scope, query, strategy, *, lexical_weight=.4):
        if strategy not in STRATEGIES or not 0 <= lexical_weight <= 1:
            raise ValueError("Unknown strategy or invalid lexical weight")
        invoices = INVOICE.findall(query)
        words = tokens(query)
        wanted = intent(words)
        if len(invoices) != 1 or not wanted:
            return None
        with self.transaction(write=True) as db:
            version = db.execute("SELECT version FROM scope_version WHERE id = 1").fetchone()[0]
            key = (scope.tenant, scope.actor, query, f"{strategy}:{lexical_weight}")
            cached = db.execute("""
                SELECT doc_id, revision FROM result_cache
                WHERE tenant = ? AND actor = ? AND query = ? AND strategy = ? AND version = ?
            """, (*key, version)).fetchone()
            if cached:
                source = self.accessible(db, scope, cached["doc_id"], cached["revision"])
                if source and source["amount"] is not None:
                    return Evidence(cached["doc_id"], cached["revision"], source["amount"], source["kind"])

            rows = db.execute("""
                SELECT i.id, i.revision, i.kind, i.text, d.amount FROM search_index AS i
                JOIN documents AS d ON d.tenant = i.tenant AND d.id = i.id
                JOIN acl AS a ON a.tenant = d.tenant AND a.doc_id = d.id
                WHERE i.tenant = ? AND a.actor = ? AND i.invoice = ?
                  AND d.active = 1 AND d.revision = i.revision AND d.amount IS NOT NULL
            """, (scope.tenant, scope.actor, invoices[0].upper())).fetchall()
            # Without evidence for the requested field, return an explicit abstention.
            if not any(row["kind"] == wanted for row in rows):
                return None
            matches = ranked_candidates(words, wanted, rows, strategy, lexical_weight)
            if not matches:
                return None
            _, (doc_id, revision, kind, _, amount) = matches[0]
            db.execute("INSERT OR REPLACE INTO result_cache VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (*key, version, doc_id, revision))
            return Evidence(doc_id, revision, amount, kind)

    def start(self, scope, evidence):
        workflow = uuid4().hex
        with self.transaction(write=True) as db:
            source = self.accessible(db, scope, evidence.doc_id, evidence.revision)
            if source is None or source["amount"] is None:
                raise PermissionError("Evidence is no longer available")
            db.execute("INSERT INTO workflows VALUES (?, ?, ?, ?, ?, ?, 0, 'new', NULL)",
                       (scope.tenant, scope.actor, workflow, evidence.doc_id,
                        evidence.revision, source["amount"]))
            self.trace(db, scope, workflow, "started")
        return workflow

    def item(self, db, scope, workflow):
        key = (scope.tenant, scope.actor, workflow)
        row = db.execute("SELECT * FROM workflows WHERE tenant=? AND actor=? AND id=?", key).fetchone()
        if row is None:
            raise PermissionError("Workflow is outside the current scope")
        return row

    def authorized(self, db, scope, row):
        return self.accessible(db, scope, row["doc_id"], row["revision"]) is not None

    def set_phase(self, db, scope, workflow, phase):
        db.execute("UPDATE workflows SET phase=? WHERE tenant=? AND actor=? AND id=?",
                   (phase, scope.tenant, scope.actor, workflow))
        self.trace(db, scope, workflow, phase)

    def trace(self, db, scope, workflow, name):
        db.execute("INSERT INTO trace_events VALUES (?, ?, ?, ?)",
                   (scope.tenant, scope.actor, workflow, name))

    def trace_for(self, scope, workflow):
        with self.transaction() as db:
            row = self.item(db, scope, workflow)
            if not self.authorized(db, scope, row):
                raise PermissionError("Evidence is no longer available")
            return [r[0] for r in db.execute(
                "SELECT event FROM trace_events WHERE tenant=? AND actor=? AND workflow=? ORDER BY rowid",
                (scope.tenant, scope.actor, workflow))]

    def propose(self, scope, workflow, provider_status, candidate):
        with self.transaction(write=True) as db:
            row = self.item(db, scope, workflow)
            if not self.authorized(db, scope, row):
                self.set_phase(db, scope, workflow, "denied")
                return "denied"
            if row["phase"] not in ("new", "retry"):
                return row["phase"]
            attempts = row["attempts"] + 1
            db.execute("UPDATE workflows SET attempts=? WHERE tenant=? AND actor=? AND id=?",
                       (attempts, scope.tenant, scope.actor, workflow))
            expected = {"tool": ACTION, "doc_id": row["doc_id"], "revision": row["revision"]}
            if provider_status in ("unavailable", "incomplete"):
                phase = "retry" if attempts < MAX_TURNS else "review"
            elif (provider_status != "completed" or not isinstance(candidate, dict)
                  or type(candidate.get("revision")) is not int or candidate != expected):
                phase = "review"
            else:
                phase = "awaiting_approval"
            self.set_phase(db, scope, workflow, phase)
            return phase

    def approve(self, scope, workflow, *, now=None):
        # The fixture's authenticated reviewer role is asserted by the caller.
        # This teaching API has no public identity or approval endpoint.
        if scope.actor != "reviewer":
            raise PermissionError("Reviewer approval required")
        with self.transaction(write=True) as db:
            row = self.item(db, scope, workflow)
            if row["phase"] != "awaiting_approval" or not self.authorized(db, scope, row):
                raise PermissionError("No authorized proposal to approve")
            db.execute("UPDATE workflows SET approved_until=? WHERE tenant=? AND actor=? AND id=?",
                       ((time() if now is None else now) + 60, scope.tenant, scope.actor, workflow))
            self.set_phase(db, scope, workflow, "approved")

    def execute(self, scope, workflow, *, now=None, interrupt=False):
        key = (scope.tenant, scope.actor, workflow)
        with self.transaction(write=True) as db:
            row = self.item(db, scope, workflow)
            if not self.authorized(db, scope, row):
                self.set_phase(db, scope, workflow, "denied")
                return None
            existing = db.execute("SELECT receipt FROM effects WHERE tenant=? AND actor=? "
                                  "AND workflow=? AND tool=?", (*key, ACTION)).fetchone()
            if existing:
                receipt = existing["receipt"]
            else:
                timestamp = time() if now is None else now
                if row["phase"] != "approved" or timestamp >= row["approved_until"]:
                    return None
                receipt = uuid4().hex
                db.execute("INSERT INTO effects VALUES (?, ?, ?, ?, ?)", (*key, ACTION, receipt))
                self.trace(db, scope, workflow, "effect_committed")
        if interrupt:
            return None
        with self.transaction(write=True) as db:
            row = self.item(db, scope, workflow)
            if not self.authorized(db, scope, row):
                self.set_phase(db, scope, workflow, "denied")
                return None
            self.set_phase(db, scope, workflow, "complete")
        return receipt


def seed(store):
    data = json.loads(CORPUS.read_text())
    for entry in data["documents"]:
        store.ingest(*entry)
        store.refresh(*entry[:2])
    return data


def proposal(evidence):
    # A deterministic replay of a typed proposal. Retrieved text never controls
    # the tool name or whether this action was requested and approved.
    return {"tool": ACTION, "doc_id": evidence.doc_id, "revision": evidence.revision}
