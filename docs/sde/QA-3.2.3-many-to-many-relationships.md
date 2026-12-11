<a id="topic-3-2-3"></a>

# 3.2.3 Many-to-many relationships

The support team wants Guide in its troubleshooting collection. Guide already belongs to Onboarding, and moving it would break the onboarding list. Copying the document seems harmless until someone corrects a paragraph in one copy and leaves the other behind. Now two collections disagree about the same document.

The missing fact is not another document. It is another membership. We will give that relationship its own row, then follow what happens when a request is retried, a collection is removed, or a report counts documents that appear in several collections.

**Scope:** [3.2.3 Many-to-many relationships](README.md#topic-3-2-3): cardinality, junction tables, relationship identity and attributes, tenant-safe references, insertion and deletion semantics, traversal, duplicate amplification, and identity-aware aggregation. The scenario and records are hypothetical. [3.2.4](README.md#topic-3-2-4) covers deployment and access-isolation models for multiple tenants; this lesson only builds the shared-table relationship correctly.

**Prerequisites:** [3.2.1 Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1), [3.2.2 Normalization](QA-3.2.2-normalization-1nf-3nf-and-denormalization.md#topic-3-2-2), [3.1.3 Joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), and [3.1.2 Aggregation](QA-3.1.2-group-by-and-having.md#topic-3-1-2). Examples use CPython 3.13.11 and SQLite 3.45.1 through standard-library sqlite3. PostgreSQL 18 documentation supports the general constraint comparison; no PostgreSQL server execution is claimed.

## 3.2.3.1 Let the second membership expose the missing object

Start with a natural design: each document stores a collection_id. It works while Guide belongs only to Onboarding. Several documents can point to Onboarding, but each document row has only one place for its collection. This is a one-to-many relationship from collection to document: one collection can have many documents, while this representation assigns at most one collection to each document.

Cardinality describes how many instances on one side can relate to one instance on the other. Our changed requirement permits many collections per document as well as many documents per collection. That is many-to-many. The word "many" describes permitted multiplicity, not a requirement that every document have several memberships. Loose can belong to none, and Empty can contain no documents.

A second collection column would postpone the failure until the third membership. A comma-separated list of collection IDs hides individual references and makes membership constraints awkward. A copied Guide row confuses identity with placement. Instead, retain one Guide row and record each placement separately.

```text
Onboarding -> membership -> Guide
           -> membership -> Draft

Support    -> membership -> Guide
           -> membership -> Notes
           -> membership -> Sibling
```

Both arrows ending at Guide mean the same document, not two synchronized copies. Reading the diagram in either direction answers a real question: which documents are in Support, or which collections contain Guide?

The table recording those links is called a junction table, also known as a join table or associative table. Each of its rows represents one association between two endpoint rows. A collection has many membership rows, and a document has many membership rows. Each membership points to exactly one collection and exactly one document.

## 3.2.3.2 Decide what makes one membership the same as another

Use the tenant-local identities from the earlier lessons. A tenant is a customer boundary; document 1 in acme is Guide, while document 1 in other is Private. Collection 10 is also tenant-local. The membership identity is therefore:

```text
(tenant_id, collection_id, doc_id)

('acme', 10, 1)  Guide belongs to Onboarding
('acme', 20, 1)  Guide also belongs to Support
('other',10, 1)  Private belongs to Private set
```

The first two rows differ because their collections differ. Repeating the first row would assert the same current relationship twice, so the triple becomes the primary key. A unique constraint on doc_id would incorrectly prevent Guide from joining two collections; uniqueness on collection_id would prevent a collection from holding several documents. Uniqueness belongs to the whole tenant-scoped pair of endpoints.

A generated membership_id can be useful if other records must reference a membership by a compact identifier. It does not remove the need for UNIQUE(tenant_id,collection_id,doc_id) when the business rule still permits one current membership per pair. Otherwise two distinct generated IDs can represent the same association.

For this lesson each membership also has a positive position used to order the collection's display. Guide can be first in Onboarding and seventh in Support. Position belongs to the relationship because neither the document alone nor the collection alone determines it. In dependency notation from 3.2.2:

```text
(tenant_id, collection_id, doc_id) -> position
```

Document title stays in documents; collection name stays in collections. Copying either into every membership would recreate the update problem from normalization. Position is different: changing Guide's position in Support should leave its Onboarding placement alone.

We permit tied positions and break ties by doc_id. This avoids claiming that a positive integer check enforces unique slots, contiguous numbering, or safe concurrent reordering. If the product needs unique slots, it needs an additional uniqueness rule and an explicit reordering protocol. The ordering field here is a display hint, not an exclusive reservation.

## 3.2.3.3 Make both references agree on the tenant

Two endpoint IDs without their tenant do not identify the intended rows. The junction table needs these two composite foreign keys; this is a partial declaration, completed in the runnable schema below:

```sql
FOREIGN KEY (tenant_id, collection_id)
    REFERENCES collections (tenant_id, collection_id)
    ON DELETE CASCADE,
FOREIGN KEY (tenant_id, doc_id)
    REFERENCES documents (tenant_id, doc_id)
    ON DELETE CASCADE
```

The same tenant_id participates in both references. A row declaring acme must find both an acme collection and an acme document. It cannot combine acme's collection with an endpoint that exists only under other. All three identifying fields are NOT NULL, so a NULL component cannot bypass reference checking.

Suppose document 77 exists only under other. An insert of `(acme,10,77,1)` fails even though acme collection 10 and some document 77 both exist. Checking that tenant_id exists somewhere, collection_id exists somewhere, and doc_id exists somewhere would not establish that these facts belong together. The composite references establish the required pairings.

This is data integrity, not complete authorization. An application still has to derive the allowed tenant from trusted request context, authorize the operation, and scope reads. A query can join Private into an acme result if it omits the tenant comparison even when every stored membership is valid. The later multi-tenancy unit develops access isolation; a correct junction table is one supporting boundary.

The primary key supplies an index beginning with tenant_id and collection_id. We also create an index on `(tenant_id,doc_id,collection_id)` to support finding a document's memberships and locating referencing rows during document deletion. Indexes organize lookup paths; they do not change which memberships are legal. Detailed plan analysis belongs to [3.3](README.md#topic-3-3), and this small fixture makes no performance claim.

## 3.2.3.4 Follow a collection through the junction

Our complete fixture contains these acme documents:

| doc_id | title | tokens |
| --- | --- | --- |
| 1 | Guide | 120 |
| 2 | Draft | 80 |
| 5 | Notes | 40 |
| 6 | Sibling | 120 |
| 9 | Loose | 20 |

Here tokens is a stored nonnegative count supplied by the fixture, not a measured tokenizer result. Onboarding, collection 10, contains Guide and Draft. Support, collection 20, contains Guide, Notes, and Sibling. Collection 30 is Empty. The other tenant has its own document 1, Private, with 900 tokens, and its own collection 10, Private set.

To list Onboarding, first select its membership rows and then resolve each document identity. The executable query uses `?` placeholders, supplied as `('acme',10)` through sqlite3 rather than interpolated into SQL:

```sql
SELECT d.doc_id, d.title, m.position
FROM collection_documents AS m
JOIN documents AS d
  ON d.tenant_id=m.tenant_id AND d.doc_id=m.doc_id
WHERE m.tenant_id=? AND m.collection_id=?
ORDER BY m.position, m.doc_id;
```

The filter retains `(acme,10,1,1)` and `(acme,10,2,2)`. Their complete document keys find Guide and Draft. The result is `(1,Guide,1)`, then `(2,Draft,2)`. The ORDER BY gives position priority and doc_id a deterministic tie-breaker. Without ORDER BY, a favorable observed row order is not a contract.

Omit `d.tenant_id=m.tenant_id` and Guide's membership also matches other's document 1. The fixture then returns three rows, one containing Private, instead of the intended two. A filter on the membership tenant does not automatically filter a differently joined table.

For the reverse question, filter memberships by `(acme,1)` and join collections on both tenant and collection ID. Guide returns `(10,Onboarding)` and `(20,Support)`. Nothing needs to be copied or maintained in a second list on the document: the same relationship rows support both directions.

Empty has no membership row, so an inner join cannot list it. Start at collections and use a left join when the report needs all collections:

```sql
SELECT c.collection_id, c.name, COUNT(m.doc_id) AS document_count
FROM collections AS c
LEFT JOIN collection_documents AS m
  ON m.tenant_id=c.tenant_id AND m.collection_id=c.collection_id
WHERE c.tenant_id=?
GROUP BY c.tenant_id, c.collection_id, c.name
ORDER BY c.collection_id;
```

Bind `('acme',)`. The results are Onboarding 2, Support 3, and Empty 0. COUNT(m.doc_id) counts actual membership matches; COUNT(*) would count Empty's retained placeholder row as one. Ordinary foreign keys permit an endpoint with no memberships. A requirement that every collection contain at least one document would need additional design; it does not follow from these declarations.

## 3.2.3.5 Ask whether the report counts links or documents

Now select both Onboarding and Support for a processing run. The request is to process each selected document once. A join through their memberships returns five rows:

```text
collection 10 -> Guide    120
collection 10 -> Draft     80
collection 20 -> Guide    120
collection 20 -> Notes     40
collection 20 -> Sibling  120
```

Summing those rows produces 480. That is a valid total of token counts per membership, but it is the wrong answer to a question about distinct documents. Guide appears twice because two different relationships are true, not because the junction table has a duplicate key.

`SUM(DISTINCT tokens)` is not a repair. DISTINCT on that expression collapses equal token values, so it retains 120 only once even though Guide and Sibling are different documents. The result is 240, still wrong. Deduplication must use the identity of the thing being counted, not merely an attribute that happens to have repeated values.

Start with each document row and ask whether at least one selected membership exists. EXISTS, introduced with subqueries in [3.1.4](QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4), is true when its subquery finds any matching row. Finding two matches does not emit two outer rows:

```sql
SELECT d.doc_id, d.title, d.tokens
FROM documents AS d
WHERE d.tenant_id=? AND EXISTS (
    SELECT 1 FROM collection_documents AS m
    WHERE m.tenant_id=d.tenant_id AND m.doc_id=d.doc_id
      AND m.collection_id IN (?, ?)
)
ORDER BY d.doc_id;
```

Bind `('acme',10,20)`. Guide, Draft, Notes, and Sibling appear once each, totaling 360. Loose is excluded because it has no matching membership. Private is excluded by the tenant condition. This is a document-grain result: one output row per selected document. If SQL performs the final SUM instead of Python, aggregate this identity-preserving result; an empty selection also requires choosing whether a NULL sum should be presented as zero.

Selecting documents present in *both* collections is a different question. Require one EXISTS for collection 10 and another for collection 20; only Guide qualifies. The full module includes that query and a NOT EXISTS query for documents with no memberships, which returns Loose. IN expresses either selected collection here, not both. Generalizing to an arbitrary requested set also requires deciding what an empty set means; do not hide that API decision inside an accidental count comparison.

The same multiplication matters in a retrieval pipeline. Memberships might identify candidate documents, but sending one copy of Guide per collection to later processing can repeat work or inflate its contribution. Establish the intended identity before combining the results. This fixture demonstrates row behavior only; it makes no claim about a particular retrieval system's ranking policy.

## 3.2.3.6 Let the database settle duplicate membership requests

An operator adds Loose to Empty. The operation should create `(acme,30,9,1)`. If a successful response is lost and the client retries, a second row should not appear. A pre-insert SELECT cannot enforce that requirement: another writer can insert after the check. The unique key must remain the authority.

SQLite's ON CONFLICT clause can target exactly that identity. This complete statement is used by the Python helper:

```sql
INSERT INTO collection_documents
    (tenant_id, collection_id, doc_id, position) VALUES (?, ?, ?, ?)
ON CONFLICT (tenant_id, collection_id, doc_id) DO NOTHING;
```

For a new valid membership, the insert modifies one row. Repeating it modifies zero rows. Our helper names its policy `ensure_membership`: ensure that the pair exists while preserving existing relationship attributes. Retrying with position 8 does not move an existing position-1 membership. If the API needs to reject mismatched attributes or perform reordering, it needs a different explicit policy.

The partial function body below shows where the decision comes from; the complete function follows in the reference module:

```python
# Partial body of ensure_membership; INSERT_MEMBERSHIP is below.
with connection:
    cursor = connection.execute(
        INSERT_MEMBERSHIP, (tenant_id, collection_id, doc_id, position))
    created = cursor.rowcount == 1
return created
```

The parameter tuple binds values to the four placeholders. execute returns a cursor, whose rowcount reports modified rows for this completed INSERT. `created` remembers whether this invocation inserted the relationship. Exiting `with connection` commits on success or rolls back after an exception; returning afterward avoids claiming creation before commit succeeds.

Trace the first request: membership absent, foreign keys find both endpoints, position 1 passes its check, primary key is free, rowcount is 1, commit succeeds, and the function returns True. The retry encounters the specified key conflict, takes DO NOTHING, commits without inserting, and returns False. False does not mean that the document was moved or that the caller owns the existing membership.

The target is deliberately narrow. A missing document, missing collection, or invalid position must remain an error. SQLite UPSERT does not turn foreign-key, NOT NULL, or CHECK failures into this uniqueness no-op. Avoid swallowing every IntegrityError as "already present." The tests exercise invalid endpoints and position as failures on a new pair; no general validation of arbitrary request payloads is claimed.

Both write helpers own their transaction and require a connection without unrelated pending writes. They are not composable nested transaction helpers: calling ensure_membership repeatedly inside an outer transaction would allow its inner context to commit more than intended. For an all-or-nothing batch, execute all bound inserts in one transaction at the caller, as the rollback test demonstrates. Concurrent lock handling, request authorization, durable HTTP responses, and event publication are outside this in-memory demonstration. Its conflict test is a sequential retry test, not a concurrent load experiment.

## 3.2.3.7 Remove a placement without destroying its endpoints

Removing Guide from Onboarding deletes the membership identified by all three key fields. Guide remains a document, Onboarding remains a collection, and Guide's Support membership remains. The operation returns whether a row was removed, so repeating the same unlink has no additional effect.

Deleting an endpoint is different. Our chosen policy gives both junction foreign keys ON DELETE CASCADE: removing a collection deletes its memberships; removing a document deletes its memberships. The cascade runs from the deleted parent to referencing membership rows. It does not continue through those rows to delete the *other* endpoint.

```text
DELETE Onboarding
       |
       v
remove its membership rows
       |
       v
Guide and Draft remain; Support remains
```

This policy suits disposable placements, not every association. If membership is evidence of contractual access or a historical decision, preserving or restricting deletion may be more appropriate. A single current-membership row also cannot record every remove/re-add event: that requires an event or history model with its own identity and retention decisions. [3.2.5](README.md#topic-3-2-5) develops soft deletion and audit concerns.

Take similar care in an object-relational mapper, a library that maps database rows to language objects. Its cascade configuration may have different scope from a database foreign-key action. Configure and test the behavior actually intended: "delete membership" must not accidentally mean "delete a document shared by other collections."

## 3.2.3.8 Run the complete relationship model

Save the two files below beside one another. The module reads relationships.sql relative to its own path. Use CPython 3.13; SQLite must be at least 3.37 for STRICT tables. There are no third-party dependencies. This focused schema is a fresh teaching fixture, not a migration of the preceding processing-attempt schema. IDs are supplied by the fixture, and token counts are required known values to keep the relationship question visible.

The SQL declares independent endpoints before the junction. The reverse index changes lookup options, while the two foreign keys and primary key define legal relationships.

```sql file=relationships.sql
CREATE TABLE tenants (
    tenant_id TEXT PRIMARY KEY NOT NULL
) STRICT;
CREATE TABLE documents (
    tenant_id TEXT NOT NULL,
    doc_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    tokens INTEGER NOT NULL CHECK (tokens >= 0),
    PRIMARY KEY (tenant_id, doc_id),
    FOREIGN KEY (tenant_id) REFERENCES tenants (tenant_id)
        ON DELETE RESTRICT
) STRICT;
CREATE TABLE collections (
    tenant_id TEXT NOT NULL,
    collection_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    PRIMARY KEY (tenant_id, collection_id),
    FOREIGN KEY (tenant_id) REFERENCES tenants (tenant_id)
        ON DELETE RESTRICT
) STRICT;
CREATE TABLE collection_documents (
    tenant_id TEXT NOT NULL,
    collection_id INTEGER NOT NULL,
    doc_id INTEGER NOT NULL,
    position INTEGER NOT NULL CHECK (position > 0),
    PRIMARY KEY (tenant_id, collection_id, doc_id),
    FOREIGN KEY (tenant_id, collection_id)
        REFERENCES collections (tenant_id, collection_id)
        ON DELETE CASCADE,
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents (tenant_id, doc_id)
        ON DELETE CASCADE
) STRICT;
CREATE INDEX collection_documents_by_document
    ON collection_documents (tenant_id, doc_id, collection_id);
```

The setup opens the connection in autocommit mode so foreign keys can be enabled before a transaction starts. It verifies the setting, creates the schema, then sets autocommit to False for explicit transaction contexts. executemany applies the parameterized insert to each fixture tuple. If setup fails, the exception handler closes the connection and re-raises the error.

The query constants preserve both tenant comparisons; the helper functions bind all request values. LIST_COLLECTIONS traverses in the reverse direction, BOTH_COLLECTIONS requires two separate existence tests, and UNASSIGNED checks for no membership at all. The demo uses closing because a connection transaction context commits or rolls back but does not itself close the connection.

```python file=relationships.py
from contextlib import closing
from pathlib import Path
import sqlite3

LIST_DOCUMENTS = '''SELECT d.doc_id, d.title, m.position
FROM collection_documents AS m
JOIN documents AS d
  ON d.tenant_id=m.tenant_id AND d.doc_id=m.doc_id
WHERE m.tenant_id=? AND m.collection_id=?
ORDER BY m.position, m.doc_id'''

LIST_COLLECTIONS = '''SELECT c.collection_id, c.name
FROM collection_documents AS m
JOIN collections AS c
  ON c.tenant_id=m.tenant_id AND c.collection_id=m.collection_id
WHERE m.tenant_id=? AND m.doc_id=?
ORDER BY c.collection_id'''

COLLECTION_COUNTS = '''SELECT c.collection_id, c.name,
       COUNT(m.doc_id) AS document_count
FROM collections AS c
LEFT JOIN collection_documents AS m
  ON m.tenant_id=c.tenant_id AND m.collection_id=c.collection_id
WHERE c.tenant_id=?
GROUP BY c.tenant_id, c.collection_id, c.name
ORDER BY c.collection_id'''

SELECTED_DOCUMENTS = '''SELECT d.doc_id, d.title, d.tokens
FROM documents AS d
WHERE d.tenant_id=? AND EXISTS (
    SELECT 1 FROM collection_documents AS m
    WHERE m.tenant_id=d.tenant_id AND m.doc_id=d.doc_id
      AND m.collection_id IN (?, ?)
)
ORDER BY d.doc_id'''

UNASSIGNED = '''SELECT d.doc_id, d.title FROM documents AS d
WHERE d.tenant_id=? AND NOT EXISTS (
    SELECT 1 FROM collection_documents AS m
    WHERE m.tenant_id=d.tenant_id AND m.doc_id=d.doc_id
)
ORDER BY d.doc_id'''

BOTH_COLLECTIONS = '''SELECT d.doc_id, d.title FROM documents AS d
WHERE d.tenant_id=? AND EXISTS (
    SELECT 1 FROM collection_documents AS m
    WHERE m.tenant_id=d.tenant_id AND m.doc_id=d.doc_id
      AND m.collection_id=?
) AND EXISTS (
    SELECT 1 FROM collection_documents AS m
    WHERE m.tenant_id=d.tenant_id AND m.doc_id=d.doc_id
      AND m.collection_id=?
)
ORDER BY d.doc_id'''

INSERT_MEMBERSHIP = '''INSERT INTO collection_documents
    (tenant_id, collection_id, doc_id, position) VALUES (?, ?, ?, ?)
ON CONFLICT (tenant_id, collection_id, doc_id) DO NOTHING'''


def create_fixture():
    connection = sqlite3.connect(':memory:', autocommit=True)
    try:
        connection.execute('PRAGMA foreign_keys=ON')
        if connection.execute('PRAGMA foreign_keys').fetchone() != (1,):
            raise RuntimeError('foreign keys must be enabled')
        connection.executescript(
            Path(__file__).with_name('relationships.sql').read_text())
        connection.autocommit = False
        with connection:
            connection.executemany('INSERT INTO tenants VALUES (?)',
                                   [('acme',), ('other',)])
            connection.executemany('INSERT INTO documents VALUES (?, ?, ?, ?)', [
                ('acme', 1, 'Guide', 120), ('acme', 2, 'Draft', 80),
                ('acme', 5, 'Notes', 40), ('acme', 6, 'Sibling', 120),
                ('acme', 9, 'Loose', 20), ('other', 1, 'Private', 900)])
            connection.executemany('INSERT INTO collections VALUES (?, ?, ?)', [
                ('acme', 10, 'Onboarding'), ('acme', 20, 'Support'),
                ('acme', 30, 'Empty'), ('other', 10, 'Private set')])
            connection.executemany('INSERT INTO collection_documents VALUES (?, ?, ?, ?)', [
                ('acme', 10, 1, 1), ('acme', 10, 2, 2),
                ('acme', 20, 1, 1), ('acme', 20, 5, 2),
                ('acme', 20, 6, 3), ('other', 10, 1, 1)])
        return connection
    except BaseException:
        connection.close()
        raise


def ensure_membership(connection, tenant_id, collection_id, doc_id, position):
    # Owns the transaction; use a connection with no unrelated pending writes.
    with connection:
        cursor = connection.execute(
            INSERT_MEMBERSHIP, (tenant_id, collection_id, doc_id, position))
        created = cursor.rowcount == 1
    return created


def remove_membership(connection, tenant_id, collection_id, doc_id):
    with connection:
        cursor = connection.execute('''DELETE FROM collection_documents
            WHERE tenant_id=? AND collection_id=? AND doc_id=?''',
            (tenant_id, collection_id, doc_id))
        removed = cursor.rowcount == 1
    return removed


if __name__ == '__main__':
    with closing(create_fixture()) as database:
        print('Onboarding:', database.execute(LIST_DOCUMENTS, ('acme', 10)).fetchall())
        print('Guide collections:', database.execute(LIST_COLLECTIONS, ('acme', 1)).fetchall())
        print('selected tokens:', sum(row[2] for row in database.execute(
            SELECTED_DOCUMENTS, ('acme', 10, 20))))
        print('new membership:', ensure_membership(database, 'acme', 30, 9, 1))
        print('retry membership:', ensure_membership(database, 'acme', 30, 9, 1))
```

Run the demo:

```bash
python3.13 relationships.py
```

Its observed output was:

```text
Onboarding: [(1, 'Guide', 1), (2, 'Draft', 2)]
Guide collections: [(10, 'Onboarding'), (20, 'Support')]
selected tokens: 360
new membership: True
retry membership: False
```

The 360 total comes from the four selected document rows, not five links. The last two lines change Empty by adding Loose only once. A fresh fixture is created for each run, so these operations do not alter the repository or persist data between invocations.

There is no general rule that a many-to-many relationship requires quadratic storage. This fixture stores six actual memberships, not every possible endpoint combination. If E is the number of actual associations, the junction has E rows; permitting every collection/document pair does make the maximum grow as their product within each tenant. Storage and write costs therefore depend on actual relationship density, payload, and indexes. Do not construct a Cartesian product merely to represent missing links.

## 3.2.3.9 Try changing the membership requirements

**Exercise 1.** Guide must appear twice in Support, once as an introduction and once as a troubleshooting reference. Would adding a generated membership ID while leaving the existing unique triple solve the requirement? What now identifies a relationship?

**Solution.** The unique triple still permits only one Guide/Support association. First clarify whether the request is two display occurrences or two semantically different roles. For occurrences, give each occurrence its own identity, with an appropriate collection-local occurrence key; for roles, a defined role can participate in the relationship key if only one occurrence per role is allowed. A generated row ID alone permits duplicates without explaining their meaning. The original pair uniqueness should change only after the new business identity is understood. Document identity remains independent of occurrence identity.

**Exercise 2.** Add Sibling to Onboarding at position 1. Predict its display order and the total tokens for documents in either collection. Does the junction need another Guide row?

**Solution.** Onboarding becomes Guide at position 1, Sibling at position 1, then Draft at position 2. The doc_id tie-breaker puts Guide before Sibling. The selected document total remains 360 because Sibling was already in Support. Only one new membership is needed, for Sibling/Onboarding; Guide's two existing memberships already express its placements. Membership counts change while distinct-document identity does not.

**Exercise 3.** Delete Onboarding, then list Guide's remaining collections. Predict what happens to Draft and to other's collection 10. What extra rule would be needed to delete documents only when they become unreferenced?

**Solution.** Guide still belongs to Support. Draft remains an unassigned document, and other's collection 10 is unchanged because the deleted collection is scoped to acme. Cascading deletes the referencing membership rows; it does not implement garbage collection of documents. Automatic removal of unreferenced documents would be a separate lifecycle policy, which must consider concurrent memberships, retained history, and other references before deleting anything.

**Exercise 4.** A batch adds Loose to Empty and then adds nonexistent document 999 to Empty. The API promises that either both associations succeed or neither does. Explain why two calls to ensure_membership do not provide that promise, and how to structure the write instead.

**Solution.** The first helper call owns and commits its transaction before the second call can fail. Use one caller-owned transaction and execute both bound insert statements within it, allowing the second error to escape so the first insert rolls back. Do not catch and suppress the failure inside the transaction block if the batch must fail as a whole. A batch API also needs to choose its duplicate policy; the test below uses ordinary INSERT, treating a duplicate as a failure rather than silently accepting it.

## 3.2.3.10 Appendix: reproduce the failure checks

Save the following as `test_relationships.py` beside the implementation files. The suite checks both traversal directions, duplicate identity, independent positions, missing and foreign-only endpoints, empty collections, identity-aware totals, retry behavior, unlinking, endpoint deletion, and transaction rollback. Each test uses a fresh in-memory database, so one mutation cannot contaminate another test's fixture.

```bash
python3.13 -m unittest -q test_relationships.py
```

```python file=test_relationships.py
import sqlite3
import unittest
from relationships import (
    create_fixture, ensure_membership, remove_membership, LIST_DOCUMENTS,
    LIST_COLLECTIONS, COLLECTION_COUNTS, SELECTED_DOCUMENTS,
    UNASSIGNED, BOTH_COLLECTIONS)


class RelationshipTests(unittest.TestCase):
    def setUp(self):
        self.db = create_fixture()
        self.addCleanup(self.db.close)

    def query(self, sql, parameters=()):
        return self.db.execute(sql, parameters).fetchall()

    def test_one_document_in_two_collections(self):
        self.assertEqual(self.query(LIST_COLLECTIONS, ('acme', 1)),
                         [(10, 'Onboarding'), (20, 'Support')])

    def test_collection_has_several_documents(self):
        self.assertEqual(self.query(LIST_DOCUMENTS, ('acme', 20)),
                         [(1, 'Guide', 1), (5, 'Notes', 2), (6, 'Sibling', 3)])

    def test_pair_unique_even_if_position_changes(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db:
                self.db.execute("INSERT INTO collection_documents VALUES ('acme',10,1,99)")

    def test_membership_positions_are_independent(self):
        with self.db:
            self.db.execute("UPDATE collection_documents SET position=7 WHERE tenant_id='acme' AND collection_id=20 AND doc_id=1")
        self.assertEqual(self.query("SELECT collection_id,position FROM collection_documents WHERE tenant_id='acme' AND doc_id=1 ORDER BY collection_id"),
                         [(10,1),(20,7)])

    def test_retry_preserves_existing_relationship_attributes(self):
        self.assertTrue(ensure_membership(self.db,'acme',30,9,1))
        self.assertFalse(ensure_membership(self.db,'acme',30,9,8))
        self.assertEqual(self.query("SELECT position FROM collection_documents WHERE tenant_id='acme' AND collection_id=30 AND doc_id=9"),[(1,)])

    def test_missing_endpoints_not_silently_ignored(self):
        for collection,document in ((999,1),(10,999),(30,999)):
            with self.subTest(collection=collection,document=document):
                with self.assertRaises(sqlite3.IntegrityError):
                    ensure_membership(self.db,'acme',collection,document,1)

    def test_foreign_only_endpoint_cannot_be_used(self):
        with self.db:
            self.db.execute("INSERT INTO documents VALUES ('other',77,'Hidden',10)")
        with self.assertRaises(sqlite3.IntegrityError):
            ensure_membership(self.db,'acme',10,77,1)

    def test_invalid_position_not_silently_ignored(self):
        with self.assertRaises(sqlite3.IntegrityError):
            ensure_membership(self.db,'acme',30,9,0)

    def test_empty_collection_retained_with_zero(self):
        self.assertEqual(self.query(COLLECTION_COUNTS,('acme',)),
                         [(10,'Onboarding',2),(20,'Support',3),(30,'Empty',0)])

    def test_any_both_and_no_memberships(self):
        self.assertEqual(self.query(SELECTED_DOCUMENTS,('acme',10,20)),
                         [(1,'Guide',120),(2,'Draft',80),(5,'Notes',40),(6,'Sibling',120)])
        self.assertEqual(self.query(BOTH_COLLECTIONS,('acme',10,20)),[(1,'Guide')])
        self.assertEqual(self.query(UNASSIGNED,('acme',)),[(9,'Loose')])

    def test_join_grain_and_distinct_amount_trap(self):
        rows=self.query('''SELECT d.doc_id,d.tokens FROM collection_documents AS m
            JOIN documents AS d ON d.tenant_id=m.tenant_id AND d.doc_id=m.doc_id
            WHERE m.tenant_id='acme' AND m.collection_id IN (10,20)''')
        self.assertEqual(len(rows),5)
        self.assertEqual(sum(r[1] for r in rows),480)
        self.assertEqual(sum(set(r[1] for r in rows)),240)
        self.assertEqual(sum(r[2] for r in self.query(SELECTED_DOCUMENTS,('acme',10,20))),360)

    def test_missing_tenant_join_leaks_private_title(self):
        rows=self.query('''SELECT d.title FROM collection_documents AS m
            JOIN documents AS d ON d.doc_id=m.doc_id
            WHERE m.tenant_id='acme' AND m.collection_id=10''')
        self.assertCountEqual(rows,[('Guide',),('Private',),('Draft',)])

    def test_unlink_does_not_delete_endpoints_or_other_link(self):
        self.assertTrue(remove_membership(self.db,'acme',10,1))
        self.assertFalse(remove_membership(self.db,'acme',10,1))
        self.assertEqual(self.query(LIST_COLLECTIONS,('acme',1)),[(20,'Support')])
        self.assertEqual(self.query("SELECT title FROM documents WHERE tenant_id='acme' AND doc_id=1"),[('Guide',)])
        self.assertEqual(self.query("SELECT name FROM collections WHERE tenant_id='acme' AND collection_id=10"),[('Onboarding',)])

    def test_collection_delete_cascades_edges_only(self):
        with self.db:
            self.db.execute("DELETE FROM collections WHERE tenant_id='acme' AND collection_id=10")
        self.assertEqual(self.query(LIST_COLLECTIONS,('acme',1)),[(20,'Support')])
        self.assertEqual(self.query("SELECT COUNT(*) FROM documents WHERE tenant_id='acme'"),[(5,)])
        self.assertEqual(self.query(LIST_DOCUMENTS,('other',10)),[(1,'Private',1)])

    def test_document_delete_preserves_collections(self):
        with self.db:
            self.db.execute("DELETE FROM documents WHERE tenant_id='acme' AND doc_id=1")
        self.assertEqual(self.query(COLLECTION_COUNTS,('acme',)),
                         [(10,'Onboarding',1),(20,'Support',2),(30,'Empty',0)])
        self.assertEqual(self.query('PRAGMA foreign_key_check'),[])

    def test_batch_failure_rolls_back_first_edge(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db:
                self.db.executemany('INSERT INTO collection_documents VALUES (?, ?, ?, ?)',
                                    [('acme',30,9,1),('acme',30,999,2)])
        self.assertEqual(self.query(LIST_DOCUMENTS,('acme',30)),[])

    def test_tied_positions_have_deterministic_secondary_order(self):
        ensure_membership(self.db,'acme',10,6,1)
        self.assertEqual(self.query(LIST_DOCUMENTS,('acme',10)),
                         [(1,'Guide',1),(6,'Sibling',1),(2,'Draft',2)])


if __name__ == '__main__':
    unittest.main()
```

All 17 tests passed with CPython 3.13.11 and SQLite 3.45.1. The standalone parameterized SQL examples were executed against the same fixture, including the first-insert/retry result. The partial foreign-key declaration and function body are guided fragments, not standalone programs; their completed versions are in the tested reference files. The tests establish these small-fixture outcomes, not production throughput, concurrent scheduling behavior, or a complete authorization boundary.

## 3.2.3.11 Closing thought

A shared document does not need another identity every time someone places it in a new collection. Give the placement its own identity, and both writes and reports become easier to reason about: one row says one relationship is true, while the question decides whether to count relationships or documents.

## Sources

- PostgreSQL 18 documentation, [Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html). Its many-to-many order_items example supports a junction with overlapping foreign keys and a composite primary key; the surrounding sections distinguish uniqueness, required values, and deletion actions. The lesson's tenant-scoped collection example and totals are its own worked derivation.
- SQLite documentation, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html) and [STRICT Tables](https://www.sqlite.org/stricttables.html). Support composite references, connection-level enforcement, child-key indexing considerations, cascading actions, and STRICT tables available from SQLite 3.37.0. The executable checks used SQLite 3.45.1.
- SQLite documentation, [UPSERT](https://www.sqlite.org/lang_upsert.html). Supports the targeted ON CONFLICT uniqueness no-op and explains that UPSERT does not intervene in NOT NULL, CHECK, or foreign-key failures. This is SQLite syntax and behavior, not a claim of universal SQL portability.
- Python 3.13 documentation, [sqlite3 — DB-API 2.0 interface for SQLite databases](https://docs.python.org/3.13/library/sqlite3.html). Supports parameter binding, rowcount, autocommit control, transaction context behavior, and the need to close a connection separately. The runnable reference was executed with CPython 3.13.11.

Verified on: 2026-12-11
