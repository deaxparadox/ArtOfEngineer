<a id="topic-3-2-1"></a>

# 3.2.1 Keys and constraints

An import checks that guide-v1 does not exist, then inserts it. Another request made the same check just before the first insert. The next dashboard refresh shows two records for what the customer considers one document. Elsewhere, a repair script creates a job pointing at a document that does not exist. The application had validation functions; the stored data still became contradictory.

We need to decide what identifies a document and which states the database must refuse to store. Those decisions belong together. A key expresses identity, while constraints make selected rules hold across the write paths that participate in enforcement. We will develop the document service's schema from those failures, then inspect committed state after accepted and rejected writes.

**Scope:** [3.2.1 Keys and constraints](README.md#topic-3-2-1): candidate/primary/alternate/composite keys, natural and surrogate identity, NOT NULL/UNIQUE/CHECK/foreign keys, nullable references, deletion actions, deferred checks, transaction failure handling, and enforcement boundaries. [3.2.2](README.md#topic-3-2-2) develops normalization; [3.2.4](README.md#topic-3-2-4) develops tenant isolation beyond consistent references. This separate file preserves the study-unit ID and does not establish mastery.

**Prerequisites and setup:** [3.1.3 Joins and composite identity](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), [3.1.6 NULL and constraints](QA-3.1.6-null-semantics.md#topic-3-1-6), and the transaction evidence in [2.4.5](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5). Runnable code uses CPython 3.13.11 and standard-library sqlite3 with SQLite 3.45.1 on Linux. SQLite STRICT table syntax requires version 3.37.0 or later and is not PostgreSQL syntax. PostgreSQL version 18 semantics are researched, not server-executed. All records are hypothetical local fixtures.

## 3.2.1.1 Discover the two identities the import needs

Keep the familiar tenant-local documents: acme/1 is Guide, acme/2 Draft, acme/5 Notes, with later derived documents 8, 11, and 12. Other also has its own document 1. A numeric ID alone cannot identify one record across the service.

The new import supplies an external key such as guide-v1. In this drill its domain rule is exact: one external key identifies at most one document within a tenant. Another tenant may use the same external key. Titles are display labels and may repeat. The new write schema deliberately adds external_key, tenants, and document state alongside the earlier query fixtures; it does not modify their saved lessons.

Consider these proposed rows:

| tenant_id | doc_id | external_key | title |
| --- | --- | --- | --- |
| acme | 1 | guide-v1 | Guide |
| other | 1 | guide-v1 | Private |
| acme | 13 | second-guide | Guide |

All three are valid. The first two have different tenants; the first and third have different document identities and different external keys even though their titles match. In contrast, acme/14 with external key guide-v1 would conflict with the first row's business identity.

A candidate key is a minimal set of attributes that uniquely identifies a row and is required to be present under the model. Minimal means no attribute can be removed while retaining that guarantee. Here `(tenant_id, doc_id)` and `(tenant_id, external_key)` are candidate keys once enforced. Neither doc_id nor external_key alone is globally unique.

We choose the first as the primary key, the schema's designated row identity. The other remains an alternate key, an additional candidate identity. Both are composite keys because each contains two columns. A superkey is any identifying attribute set; `(tenant_id,doc_id,title)` would identify the same row, but title is unnecessary, so that larger set is not a candidate key.

The internal doc_id is a surrogate identifier: it exists to identify the record, rather than describe the upstream document. external_key is a natural or business key under this import contract. A surrogate gives references a stable internal target, but adding one does not eliminate the need to enforce business uniqueness. Our fixture supplies numeric IDs explicitly; it does not implement an ID allocator or claim that generating a number establishes uniqueness by itself.

**Try it:** make doc_id globally unique instead. Is that always incorrect?

**Answer:** no. It is another valid identity design if the service actually allocates global IDs and references use that guarantee. It would change our tenant-local contract, and a surrogate key would still need the tenant/external-key uniqueness rule. Key choice follows domain and allocation assumptions, not a universal preference for one column.

## 3.2.1.2 Turn identity rules into rejected writes

A PRIMARY KEY declares the chosen identity; UNIQUE declares an additional uniqueness rule. In the document table we need these declarations together:

```sql
-- Partial table declarations; the complete schema follows.
CONSTRAINT documents_pk PRIMARY KEY (tenant_id, doc_id),
CONSTRAINT documents_external_uq UNIQUE (tenant_id, external_key)
```

The columns themselves are NOT NULL. One primary key can contain several columns, and a table can have several unique constraints. Constraint names make the schema's intent visible and can help backend-specific diagnostics, but we do not assume every driver reports the names identically.

Trace a conflicting import. Acme/1 with guide-v1 already exists. Inserting acme/14 with guide-v1 has a different primary identity, so the primary key alone would allow it. The alternate-key constraint rejects the tenant/external-key pair. Inserting acme/1 with another external key instead violates the primary key. Inserting other/13 with guide-v1 would conflict with other's existing document, independently of acme.

A SELECT-before-INSERT check cannot enforce either invariant across writers: two callers can both observe absence before one writes. The constraint arbitrates when writes reach the database. Our reproducible experiment makes two connections observe the same absent business key, then submits two inserts; only the first succeeds. This demonstrates the stale-check window, not simultaneous writer scheduling or a production concurrency stress test. [3.4.6](README.md#topic-3-4-6) develops uniqueness and races further.

Application validation still matters for helpful messages and request shape. It cannot replace database uniqueness when other requests, maintenance scripts, or repair paths can write. Nor does a primary key promise display order, make an identifier immutable, or authorize a caller to read the row. A permitted key update without dependent references can still change it unless another policy prevents that operation.

Our external-key comparison uses SQLite's BINARY collation, the fixture's exact text-comparison rule. We also reject empty keys and keys with leading/trailing ordinary spaces. We do not lowercase identifiers or perform Unicode normalization implicitly. If the domain considers more spellings equivalent, choose a canonical representation and enforce uniqueness on that representation deliberately.

## 3.2.1.3 Make required values and valid values separate decisions

NOT NULL requires presence. It does not mean a title is useful: an empty string or a string of spaces can still be present. Our title rule additionally requires at least one character after trimming ordinary spaces. That is a small explicit fixture policy, not a complete Unicode-whitespace or content-quality validator.

Token counts are different. Notes may be unmeasured, so tokens is nullable. A present count must be nonnegative. As 3.1.6 established, CHECK(tokens >= 0) rejects a known negative count but permits NULL. We add another rule: ready documents must have a measurement, including a legitimate zero.

```sql
-- Partial document-table declarations, not standalone SQL.
tokens INTEGER CHECK (tokens >= 0),
state TEXT NOT NULL DEFAULT 'pending'
    CHECK (state IN ('pending', 'ready', 'failed')),
CONSTRAINT ready_has_measurement
    CHECK (state <> 'ready' OR tokens IS NOT NULL)
```

For Notes, pending plus NULL is valid. For a new ready document with NULL, state <> ready is false and tokens IS NOT NULL is false, so the combined OR is false and the write fails. A ready document with zero passes because the measurement exists and is nonnegative. A missing state fails its independent NOT NULL rule rather than slipping through an unknown CHECK result.

DEFAULT pending supplies a value when the state column is omitted. Explicitly inserting NULL is not omission and still fails NOT NULL. The final helper supplies its state argument explicitly; a separate test exercises the SQL default itself.

The allowed-state check restricts stored labels, not transitions over time. It does not prove a worker completed successfully, prohibit every ready-to-pending update, or reconcile a remote operation. Constraints that compare fields within the current row are different from a workflow state machine with history and external evidence.

We use SQLite STRICT tables so an incompatible value such as 'not a number' cannot remain in an integer token column. STRICT still permits supported lossless conversions, such as a numeric string that can become an integer. It is not a no-coercion mode, a request validator, or a portable spelling for PostgreSQL's type system. The demonstrated helper assumes binding-supported Python inputs; a production request boundary needs its own shape and format validation.

## 3.2.1.4 Make a job reference the complete document

A foreign key constrains a child reference to an existing parent identity. Jobs store tenant_id and doc_id, and the document identity contains both. The relationship must therefore include both:

```sql
-- Partial job-table constraint; enclosing table appears below.
FOREIGN KEY (tenant_id, doc_id)
    REFERENCES documents (tenant_id, doc_id) ON DELETE RESTRICT
```

Attempt to create an acme job for document 9. Only other/9 exists, so the complete reference must fail. Matching doc_id alone would allow the wrong conceptual relationship or fail to name a unique parent key in this schema. A referenced column set must meet the backend's key/uniqueness requirements; an arbitrary label is not a valid replacement for the parent identity.

Job 104 is queued and unassigned, so its doc_id is NULL. Under the reference semantics used here, that nullable component permits an absent document reference. Our tenant_id is still NOT NULL. We add a separate foreign key from jobs.tenant_id to tenants so an unassigned job cannot claim a nonexistent tenant merely because the composite reference is absent.

For a success or failure record, assignment must already exist. A row-level CHECK therefore allows a NULL doc_id only while state is queued. The fixture's queued unassigned job passes; an unassigned success is rejected. Once assignment is present, the composite foreign key validates it.

```text
tenants: acme
    |
    +--> documents: (acme, 1) <-- jobs: (acme, 101)
    |                 ^            doc_id = 1
    |                 |
    |             parent reference
    |                 |
    +--> documents: (acme, 2)
```

The diagram separates the job's own identity from its document reference. A document may have many jobs. We choose a tenant-local job primary key in this new schema, plus UNIQUE(tenant_id,doc_id,attempt_no) so a document cannot have two records claiming the same attempt number. Different attempts remain valid. Since an unassigned doc_id is NULL, multiple queued unassigned records may coexist under this nullable uniqueness policy; they are not a single assigned attempt.

Reference consistency is not request authorization. A row can have valid keys while a caller lacks permission to access it. Nor does a foreign key repair a query that forgets the tenant comparison in JOIN. Those are the separate boundaries taught in 3.1.3 and developed further in 3.2.4.

## 3.2.1.5 Give deletion a business meaning

The operator deletes Draft, expecting its failed attempt to remain as history. An unrestricted delete would leave the attempt pointing nowhere. With ON DELETE RESTRICT, the document deletion fails while that job exists. The existing document and job remain. A parent-document reference similarly prevents deleting Notes while Revision or Sibling still points to it.

For a rebuildable preparation cache, we choose a different policy. Its row belongs to a document and is disposable when that document is removed. ON DELETE CASCADE deletes the dependent cache row as part of the document deletion. Deleting leaf Sibling 12, which has no jobs or children, therefore removes its cache entry too.

| Child relationship | Chosen action | Reason in this drill |
| --- | --- | --- |
| job -> document | RESTRICT | preserve referenced attempt history |
| child document -> parent document | RESTRICT | prevent a dangling lineage link |
| preparation cache -> document | CASCADE | remove derived data with its owner |

CASCADE follows declared relationships; it is not a general cleanup command for remote files, model-provider state, or another database. RESTRICT also does not archive records or decide a retention policy. The chosen database action implements one local part of the domain decision.

Other actions include SET NULL, SET DEFAULT, and NO ACTION, with timing and details that depend on the backend. Clearing a composite reference can conflict with required columns: blindly setting both tenant_id and parent_id to NULL would violate our required tenant. Do not add an action without checking which columns the actual engine changes and whether the resulting row meets the remaining rules.

## 3.2.1.6 State what the constraints cannot prove

We prohibit a document from being its own immediate parent using a CHECK on parent_id versus doc_id. That still permits a longer cycle such as Guide -> Notes -> Revision -> Appendix -> Guide when each reference names an existing document. The test updates Guide's parent to Appendix, and foreign_key_check still reports no broken references. Acyclic lineage needs a stronger application/database policy; the guarded reader in [3.1.4](QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4) prevents repeated-path traversal but does not establish an acyclic write model.

A CHECK also is not a general query over other rows. In PostgreSQL, ordinary CHECK constraints are not a supported way to assert that another table's current contents satisfy a changing cross-row condition. SQLite disallows subqueries in CHECK expressions. Use the appropriate uniqueness/reference mechanism or design a transaction-aware alternative for rules beyond one row; triggers and locking policies require their own reasoning.

Keys constrain allowed identity values, not allocation. doc_id and job_id are supplied by callers in this fixture, and composite integer keys do not auto-number them. Choosing a sequence, identity column, UUID, or allocation service would be another mechanism with its own scope and failure behavior. Even with generated identifiers, the external-key uniqueness rule would remain necessary.

Physical access paths are another distinction. An index is a database-maintained lookup structure. PostgreSQL primary/unique declarations create unique indexes; a foreign key does not automatically create every useful referencing-side index. Our job uniqueness index's leading columns can serve tenant/document lookups, and we explicitly add a tenant/parent lookup index for lineage references. A logical constraint and a measured query-performance improvement are not the same evidence. Index structure and plan investigation belong to [3.3](README.md#topic-3-3).

## 3.2.1.7 Decide when a violation must be resolved

Our main schema uses immediate constraints, so an invalid reference is rejected during the statement. Some import orders need a child inserted before a parent that will appear later in the same transaction. A deferred foreign key postpones its final check until transaction commit; it does not waive the requirement.

The independent experiment in the tests defines a small deferred_nodes table with a parent reference declared DEFERRABLE INITIALLY DEFERRED. In one transaction, insert node 1 pointing at missing node 2, then insert node 2. The final state is valid and commit succeeds. In another fresh experiment, insert node 1 pointing at 999 and never add 999. The INSERT returns, but commit fails; the transaction context rolls the operation back.

This timing distinction changes where error handling must live. Returning success immediately after execute would be premature. Await or complete the transaction's commit before treating the write as durable success. SQLite's RESTRICT referential action is immediate even when attached to a deferred foreign key, so it is not interchangeable with deferrable NO ACTION behavior. Our application schema does not use deferred references; the separate experiment teaches the alternative without changing its retention policy.

A simpler import can sometimes insert roots before children or insert permitted NULL references and fill them later inside the operation. Choose the procedure that preserves the actual domain rules. Deferring a constraint is not a blanket cure for invalid ordering or an authorization bypass.

## 3.2.1.8 Provide the complete schema and own the write transaction

Save the following as `schema.sql`. This is the complete SQLite STRICT schema developed above. It is a fresh exercise database, not a migration to apply over the earlier query fixtures or an existing production database.

```sql file=schema.sql
CREATE TABLE tenants (
    tenant_id TEXT NOT NULL PRIMARY KEY
) STRICT;

CREATE TABLE documents (
    tenant_id TEXT NOT NULL,
    doc_id INTEGER NOT NULL CHECK (doc_id > 0),
    external_key TEXT NOT NULL COLLATE BINARY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    tokens INTEGER CHECK (tokens >= 0),
    state TEXT NOT NULL DEFAULT 'pending'
        CHECK (state IN ('pending', 'ready', 'failed')),
    parent_id INTEGER,
    CONSTRAINT documents_pk PRIMARY KEY (tenant_id, doc_id),
    CONSTRAINT documents_external_uq UNIQUE (tenant_id, external_key),
    CONSTRAINT external_key_format CHECK (
        length(external_key) > 0 AND external_key = trim(external_key)),
    CONSTRAINT ready_has_measurement CHECK (state <> 'ready' OR tokens IS NOT NULL),
    CONSTRAINT no_direct_self_parent CHECK (parent_id IS NULL OR parent_id <> doc_id),
    FOREIGN KEY (tenant_id) REFERENCES tenants (tenant_id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, parent_id)
        REFERENCES documents (tenant_id, doc_id) ON DELETE RESTRICT
) STRICT;

CREATE TABLE jobs (
    tenant_id TEXT NOT NULL,
    job_id INTEGER NOT NULL CHECK (job_id > 0),
    doc_id INTEGER,
    attempt_no INTEGER NOT NULL DEFAULT 1 CHECK (attempt_no >= 1),
    state TEXT NOT NULL CHECK (state IN ('queued', 'success', 'failed')),
    PRIMARY KEY (tenant_id, job_id),
    UNIQUE (tenant_id, doc_id, attempt_no),
    CHECK (state = 'queued' OR doc_id IS NOT NULL),
    FOREIGN KEY (tenant_id) REFERENCES tenants (tenant_id) ON DELETE RESTRICT,
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents (tenant_id, doc_id) ON DELETE RESTRICT
) STRICT;

CREATE TABLE preparation_cache (
    tenant_id TEXT NOT NULL,
    doc_id INTEGER NOT NULL,
    prepared_text TEXT NOT NULL,
    PRIMARY KEY (tenant_id, doc_id),
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents (tenant_id, doc_id) ON DELETE CASCADE
) STRICT;

CREATE INDEX documents_parent ON documents (tenant_id, parent_id);
```

Next own the transaction boundary for one registration. The function opens a fresh connection so rollback cannot accidentally undo unrelated caller work. The structure has two different responsibilities:

```python
# Partial structure; complete executable definitions follow.
with closing(connect(database)) as connection:
    with connection:
        connection.execute(insert_statement, bound_values)
```

The inner context commits on normal completion and rolls back if the statement or commit raises. The database supplies transactional commit/rollback; the Python context chooses when to request it for this operation. The outer closing context releases the connection in either outcome. A sqlite3 transaction context alone does not close its connection.

Do not catch every IntegrityError as “document already exists.” A missing tenant, missing title, bad state, negative count, invalid reference, and duplicate key can all be integrity failures. A production adapter should classify the actual backend diagnostic and preserve unexpected failures. If multiple rules fail, do not depend on which one is reported first. The demo below deliberately submits one known alternate-key conflict; its printed message is not a general exception classifier.

SQLite's default constraint failure can undo the failing statement while leaving earlier successful statements pending in the transaction. The batch test therefore lets the exception escape the transaction context: both the earlier valid insert and the later conflicting insert remain absent in a new connection. It would be wrong to catch and suppress the error inside that context, then assume the earlier statements were automatically rolled back. PostgreSQL transaction-error recovery has its own rules; a SQLite test is not evidence for continuing a failed PostgreSQL transaction.

Save `key_lesson.py` beside `schema.sql`. That relative file dependency is exact: the loader uses the module's own directory, not the shell's current directory. Use a new file-backed database for this experiment, because each helper call owns a new connection and an ordinary private in-memory database would not survive across those connections. The demo creates only a temporary database.

The disposable fixture creates its schema in autocommit mode before the data transaction, then seeds tenants, documents, jobs, and cache rows in one transaction. This setup is not an atomic migration runner. register_document binds every supplied value and returns its key only after its transaction context has completed successfully.

```python file=key_lesson.py
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

DOCUMENTS = [
    ('acme',1,'guide-v1','Guide',120,'ready',None),
    ('acme',2,'draft-v1','Draft',0,'pending',1),
    ('acme',5,'notes-v1','Notes',None,'pending',1),
    ('acme',8,'revision-v1','Revision',40,'ready',5),
    ('acme',11,'appendix-v1','Appendix',20,'ready',8),
    ('acme',12,'sibling-v1','Sibling',40,'ready',5),
    ('other',1,'guide-v1','Private',900,'ready',None),
    ('other',9,'secret-v1','Secret',50,'ready',1),
]
JOBS = [('acme',101,1,1,'success'), ('acme',102,1,2,'failed'),
        ('acme',103,2,1,'failed'), ('acme',104,None,1,'queued'),
        ('other',201,1,1,'success')]


def connect(database):
    connection = sqlite3.connect(database, autocommit=True)
    try:
        connection.execute('PRAGMA foreign_keys = ON')
        if connection.execute('PRAGMA foreign_keys').fetchone() != (1,):
            raise RuntimeError('foreign-key enforcement unavailable')
        connection.autocommit = False
        return connection
    except BaseException:
        connection.close()
        raise


def create_fixture(database):
    with closing(connect(database)) as connection:
        # Disposable fixture setup: DDL runs before the data transaction.
        connection.autocommit = True
        connection.executescript(Path(__file__).with_name('schema.sql').read_text())
        connection.autocommit = False
        with connection:
            connection.executemany('INSERT INTO tenants VALUES (?)', [('acme',),('other',)])
            connection.executemany('INSERT INTO documents VALUES (?,?,?,?,?,?,?)', DOCUMENTS)
            connection.executemany('INSERT INTO jobs VALUES (?,?,?,?,?)', JOBS)
            connection.execute("INSERT INTO preparation_cache VALUES ('acme',12,'cached text')")


def register_document(database, tenant_id, doc_id, external_key, title, *,
                      tokens=None, state='pending', parent_id=None):
    with closing(connect(database)) as connection:
        with connection:
            connection.execute('''
                INSERT INTO documents
                    (tenant_id,doc_id,external_key,title,tokens,state,parent_id)
                VALUES (?,?,?,?,?,?,?)
            ''', (tenant_id,doc_id,external_key,title,tokens,state,parent_id))
    return tenant_id, doc_id


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        database = Path(directory) / 'documents.db'
        create_fixture(database)
        print('created:', register_document(database,'acme',13,'new-v1','New'))
        try:
            register_document(database,'acme',14,'new-v1','Duplicate identity')
        except sqlite3.IntegrityError:
            print('duplicate external key rejected')
        with closing(connect(database)) as connection:
            print('saved:', connection.execute('''SELECT doc_id,external_key,state
                FROM documents WHERE tenant_id='acme' AND doc_id>=13 ORDER BY doc_id''').fetchall())
```

Run with Python 3.13; no packages need installing:

```bash
python3.13 key_lesson.py
```

Expected output:

```text
created: ('acme', 13)
duplicate external key rejected
saved: [(13, 'new-v1', 'pending')]
```

The final read uses another connection. It sees the first committed registration and no acme/14 duplicate. That is stronger evidence than merely observing that an exception was raised: we have checked the stored outcome after the failed operation's connection closed.

Constraint enforcement also has operational cost. Unique and reference checks perform database work, indexes need maintenance, and a wide composite identity can be repeated in many child rows. Deletion cascades can affect many records, while restrictive actions can turn a requested deletion into an application-visible failure. Choose the identity and retention policy first, then measure the real workload before optimizing access paths. No throughput, locking, or memory benchmark is inferred from these fixtures.

SQLite foreign-key enforcement must be enabled and verified on every relevant connection. Our connect helper does so; a separate connection that bypasses that setup would not inherit its setting. More generally, database guarantees depend on enabled constraints and the actual backend/configuration. The exercise verifies normal enforced writes, not corrupted files or arbitrary privileged changes to the schema.

## 3.2.1.9 Appendix: inspect committed state after accepted and rejected writes

Save `test_key_lesson.py` beside the module and schema. Each test creates a fresh file-backed fixture. Raw writes bypass the registration helper but still use an enforcement-enabled connection, demonstrating that uniqueness and references are database rules rather than helper conventions. Queries inspect state from fresh connections.

The stale-precheck case has both connections read absence before either insert. It intentionally does not run parallel writes; it proves that those earlier reads cannot authorize a later conflicting insertion. The deferred-reference cases distinguish a successful INSERT from a successful commit. The schema audit checks both foreign_key_check and integrity_check because they inspect different consistency properties in SQLite.

```python file=test_key_lesson.py
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from key_lesson import create_fixture, connect, register_document


class KeyTests(unittest.TestCase):
    def setUp(self):
        self.directory=TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database=Path(self.directory.name)/'documents.db'
        create_fixture(self.database)

    def query(self,sql,values=()):
        with closing(connect(self.database)) as connection:
            return connection.execute(sql,values).fetchall()

    def write(self,sql,values=()):
        with closing(connect(self.database)) as connection:
            with connection:
                connection.execute(sql,values)

    def test_primary_and_alternate_keys_are_scoped(self):
        self.assertEqual(self.query("SELECT tenant_id,doc_id FROM documents WHERE external_key='guide-v1' ORDER BY tenant_id"),
                         [('acme',1),('other',1)])
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',1,'another-key','Duplicate primary')
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',13,'guide-v1','Duplicate alternate')

    def test_repeated_title_is_not_identity_collision(self):
        register_document(self.database,'acme',13,'second-guide','Guide')
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE tenant_id='acme' AND title='Guide' ORDER BY doc_id"),[(1,),(13,)])

    def test_required_and_format_values(self):
        for values in ((None,'New'),('','New'),(' space','New'),('new',None),('new','   ')):
            with self.subTest(values=values):
                with self.assertRaises(sqlite3.IntegrityError):
                    register_document(self.database,'acme',13,*values)
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE doc_id=13"),[])

    def test_optional_measurement_is_not_required_ready_measurement(self):
        register_document(self.database,'acme',13,'unknown','Unknown')
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',14,'bad-ready','No measurement',state='ready')
        register_document(self.database,'acme',15,'zero-ready','Measured empty',tokens=0,state='ready')
        self.assertEqual(self.query('SELECT doc_id,tokens,state FROM documents WHERE doc_id>=13 ORDER BY doc_id'),
                         [(13,None,'pending'),(15,0,'ready')])

    def test_check_and_strict_type_failures(self):
        for options in ({'tokens':-1},{'tokens':'not a number'},{'state':'mystery'}):
            with self.subTest(options=options):
                with self.assertRaises(sqlite3.IntegrityError):
                    register_document(self.database,'acme',13,'invalid','Invalid',**options)

    def test_missing_tenant_rejected_even_for_optional_reference(self):
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'absent',1,'key','Wrong tenant')
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("INSERT INTO jobs VALUES ('absent',1,NULL,1,'queued')")

    def test_full_parent_reference_prevents_cross_tenant_match(self):
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',13,'bad-parent','Wrong parent',parent_id=9)
        register_document(self.database,'other',13,'valid-parent','Valid parent',parent_id=9)

    def test_direct_self_parent_rejected_but_longer_cycle_possible(self):
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',13,'self','Self',parent_id=13)
        self.write("UPDATE documents SET parent_id=11 WHERE tenant_id='acme' AND doc_id=1")
        self.assertEqual(self.query('PRAGMA foreign_key_check'),[])

    def test_job_attempt_uniqueness_and_assignment_policy(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("INSERT INTO jobs VALUES ('acme',105,1,1,'queued')")
        self.write("INSERT INTO jobs VALUES ('acme',105,1,3,'queued')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("INSERT INTO jobs VALUES ('acme',106,NULL,1,'success')")
        self.write("INSERT INTO jobs VALUES ('acme',106,NULL,1,'queued')")
        self.assertEqual(self.query("SELECT job_id FROM jobs WHERE tenant_id='acme' AND doc_id IS NULL ORDER BY job_id"),[(104,),(106,)])

    def test_restrict_keeps_job_history(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("DELETE FROM documents WHERE tenant_id='acme' AND doc_id=2")
        self.assertEqual(self.query("SELECT job_id FROM jobs WHERE tenant_id='acme' AND doc_id=2"),[(103,)])

    def test_restrict_keeps_parent_references(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("DELETE FROM documents WHERE tenant_id='acme' AND doc_id=5")

    def test_cascade_removes_rebuildable_cache(self):
        self.write("DELETE FROM documents WHERE tenant_id='acme' AND doc_id=12")
        self.assertEqual(self.query("SELECT doc_id FROM preparation_cache WHERE tenant_id='acme'"),[])
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE tenant_id='other' AND doc_id=1"),[(1,)])

    def test_raw_write_on_enabled_connection_also_hits_constraint(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.write("INSERT INTO documents VALUES ('acme',13,'guide-v1','Bypass',1,'ready',NULL)")
        self.assertEqual(self.query('PRAGMA foreign_keys'),[(1,)])

    def test_batch_failure_rolls_back_earlier_valid_row(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with closing(connect(self.database)) as connection:
                with connection:
                    connection.execute("INSERT INTO documents VALUES ('acme',20,'batch-first','First',1,'ready',NULL)")
                    connection.execute("INSERT INTO documents VALUES ('acme',21,'guide-v1','Conflict',1,'ready',NULL)")
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE tenant_id='acme' AND doc_id IN (20,21)"),[])

    def test_stale_application_checks_do_not_authorize_duplicate(self):
        with closing(connect(self.database)) as left, closing(connect(self.database)) as right:
            for connection in (left,right):
                connection.autocommit=True
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM documents WHERE tenant_id='acme' AND external_key='race-key'").fetchone(),(0,))
            register_document(self.database,'acme',20,'race-key','First')
            with self.assertRaises(sqlite3.IntegrityError):
                register_document(self.database,'acme',21,'race-key','Second')
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE external_key='race-key'"),[(20,)])

    def test_default_applies_to_omission_not_explicit_null(self):
        self.write("INSERT INTO documents (tenant_id,doc_id,external_key,title) VALUES ('acme',13,'defaulted','New')")
        self.assertEqual(self.query("SELECT state,tokens FROM documents WHERE tenant_id='acme' AND doc_id=13"),[('pending',None)])
        with self.assertRaises(sqlite3.IntegrityError):
            register_document(self.database,'acme',14,'null-state','Bad',state=None)

    def test_deferred_reference_can_be_repaired_before_commit(self):
        self.write("""CREATE TABLE deferred_nodes (
            id INTEGER NOT NULL PRIMARY KEY,
            parent_id INTEGER REFERENCES deferred_nodes(id)
                DEFERRABLE INITIALLY DEFERRED
        ) STRICT""")
        with closing(connect(self.database)) as connection:
            with connection:
                connection.execute('INSERT INTO deferred_nodes VALUES (1,2)')
                connection.execute('INSERT INTO deferred_nodes VALUES (2,NULL)')
        self.assertEqual(self.query('SELECT id,parent_id FROM deferred_nodes ORDER BY id'),[(1,2),(2,None)])

    def test_unrepaired_deferred_reference_fails_at_commit(self):
        self.write("""CREATE TABLE deferred_nodes (
            id INTEGER NOT NULL PRIMARY KEY,
            parent_id INTEGER REFERENCES deferred_nodes(id)
                DEFERRABLE INITIALLY DEFERRED
        ) STRICT""")
        inserted=False
        with self.assertRaises(sqlite3.IntegrityError):
            with closing(connect(self.database)) as connection:
                with connection:
                    connection.execute('INSERT INTO deferred_nodes VALUES (1,999)')
                    inserted=True
        self.assertTrue(inserted)
        self.assertEqual(self.query('SELECT id FROM deferred_nodes'),[])

    def test_foreign_key_and_database_integrity_checks(self):
        self.assertEqual(self.query('PRAGMA foreign_key_check'),[])
        self.assertEqual(self.query('PRAGMA integrity_check'),[('ok',)])


if __name__=='__main__':
    unittest.main()
```

```bash
python3.13 -m unittest -v test_key_lesson
```

Expected result: nineteen passing test methods, with subTest variations within the required-value and bad-count/state cases. Accepted same-tenant retries with a new attempt number, rejected duplicate attempt numbers, nullable queued jobs, retention/cascade behavior, rollback, and deferred commit failure are all exercised against SQLite. PostgreSQL behavior remains documented rather than server-tested.

## 3.2.1.10 Reconstruct the next identity rule yourself

The preparation cache must now retain output for several processor/model versions of one document. The current key allows only one cache row per document. Propose a new key and explain which parent reference changes.

**Solution:** require a present processor_version and make the cache primary key `(tenant_id,doc_id,processor_version)`. Its document foreign key remains `(tenant_id,doc_id)` because the parent identity has not changed. Include the actual version/configuration distinctions that determine reusable output; a key can only distinguish the fields the model records. This is a schema variation to design and test, not a claim that the current fixture supports multiple versions.

Next assume a tenant wants two Guide titles but never two documents with the same external key. Which existing rule should be weakened?

**Solution:** none. title is not unique in this schema, so the two records are already allowed if their primary and external identities differ. Removing external-key uniqueness to accommodate display labels would weaken the wrong invariant.

For a third exercise, a queued unassigned job with tenant absent passes a composite-reference-only schema because its doc_id is NULL. Which rule is missing, and why would making only doc_id NOT NULL be the wrong fix for this workflow?

**Solution:** require the tenant itself to exist through the separate tenant foreign key, as our schema does. Making doc_id required would forbid legitimate unassigned queued jobs rather than validate their tenant. Presence, reference consistency, and workflow stage are independent requirements.

Finally, an import catches a duplicate-key error after its first row was inserted and then exits its transaction context normally. Can the earlier row remain? What should change for an all-or-nothing batch?

**Solution:** in the tested SQLite transaction behavior, the earlier insert can remain pending and then commit on normal exit. Let the failure reach the transaction owner so it requests rollback of the whole batch, or explicitly implement a different per-item policy with properly scoped recovery. Inspect the committed outcome; an error message alone does not prove the batch was undone. Error recovery must also be implemented for the production backend's transaction semantics.

An identity rule becomes dependable when the database can reject a concrete contradiction, not merely when application code can describe it. Keep each constraint's scope and timing visible, and you can explain both the valid states it protects and the business decisions it still leaves to the application.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html). Supports primary/unique/foreign keys, CHECK/NOT NULL, nullable references, deletion rules, supported CHECK scope, and referencing-side index qualifications. PostgreSQL was researched against version 18, not server-executed.
- SQLite project, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html) and [CREATE TABLE](https://www.sqlite.org/lang_createtable.html). Support composite and nullable references, per-connection enforcement, immediate/deferred timing, RESTRICT/CASCADE, and the tested schema declarations. Local engine tested: SQLite 3.45.1.
- SQLite project, [STRICT Tables](https://www.sqlite.org/stricttables.html) and [ON CONFLICT](https://www.sqlite.org/lang_conflict.html). Support STRICT availability/type conversion and the distinction between default statement failure and whole-transaction rollback. No SQLite-specific DDL is presented as a PostgreSQL migration.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). Supports bound values, autocommit control, connection-context commit/rollback, commit-failure rollback, explicit closure, and integrity exceptions. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The complete schema.sql and Python demo were executed; the demo produced the committed creation, rejected alternate-key duplicate, and saved row shown above. All 19 unittest methods passed. Three labelled partial SQL declaration blocks were checked against their complete-schema counterparts; they are intentionally not standalone statements. Additional experiments checked STRICT lossless integer conversion and the explicit case-sensitive external-key policy. Tests covered primary/alternate identity, required/format/type/state rules, known-zero versus absent counts, full tenant references, nullable queued jobs, attempt uniqueness, direct self-reference versus longer cycles, RESTRICT/CASCADE, raw enforced writes, batch rollback, stale prechecks, defaults, deferred success/failure at commit, and foreign-key/database integrity audits. Primary source URLs, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior was verified through version 18 documentation, not server execution. Simultaneous-writer stress, production authorization/ID allocation, live schema migration, workflow/cycle enforcement, crash durability, query plans, and workload performance were not tested.

Verified on: 2026-12-11
