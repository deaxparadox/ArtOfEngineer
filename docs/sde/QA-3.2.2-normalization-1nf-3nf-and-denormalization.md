<a id="topic-3-2-2"></a>

# 3.2.2 Normalization from 1NF-3NF and when to denormalize

An import spreadsheet repeats the tenant name, document title, and processor label on every processing attempt. Someone renames Careful to Careful Plus in one row. The next report shows both names for the same processor code. Deleting the last attempt for Draft also deletes the only place the spreadsheet remembered Draft's title.

The primary key can still be unique in every row. The failure is not duplicate row identity; it is storing one current fact in several places that can disagree. We will separate those facts one dependency at a time, prove that the original attempt report can be reconstructed, then deliberately store a derived count and examine the freshness obligation it creates.

**Scope:** [3.2.2 Normalization from 1NF-3NF and when to denormalize](README.md#topic-3-2-2): functional dependencies, candidate-key reasoning, repeating groups, partial/transitive dependencies, 1NF/2NF/3NF, lossless reconstruction, dependency preservation, historical facts, and deliberately derived read summaries. [3.2.3](README.md#topic-3-2-3) develops many-to-many relationships. This separate file preserves the study-unit ID and does not establish mastery.

**Prerequisites and setup:** [3.2.1 Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1), [3.1.3 Joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), and [3.1.2 Aggregation](QA-3.1.2-group-by-and-having.md#topic-3-1-2). Executable examples use CPython 3.13.11 and SQLite 3.45.1 through standard-library sqlite3. The focused SQLite STRICT schema is an independent teaching projection, not a migration of the previous schema; it covers assigned completed attempts only. PostgreSQL constraints and materialized-view behavior are researched against version 18 documentation, not server-executed. All records are hypothetical local fixtures.

## 3.2.2.1 Start with the export a person would naturally write

The first export gives each document one cell containing all its attempts:

```text
acme / Guide
attempts: [1, fast-v1, failed], [2, careful-v1, success]
```

That is convenient for reading one document. It is awkward when the operator must constrain attempt numbers, reference a processor, or query all failures independently. Fixed columns such as attempt_1 and attempt_2 also hard-code a capacity into the schema. We need an independently addressable row for each attempt.

For this lesson, first normal form, abbreviated 1NF, means a relational representation with one value from the chosen domain at each attribute position and no embedded relation of attempt records. An attribute is a named field or column; its domain is the kind of values it is intended to hold. Atomicity is relative to that chosen domain: a title can contain words without requiring one word per table row.

This is not a blanket ban on every JSON or array column in a SQL system. A database can store a document-valued SQL value. The modeling question here is whether independently constrained and queried attempts should be hidden inside that value. Our requirements create a reason to expose attempts as rows rather than merely rename their enclosing column.

Flatten the four assigned attempts into this 1NF export. external_key is guide-v1 for each tenant's document 1 and draft-v1 for acme/2; it is omitted from this display only to keep the table readable.

| tenant_id | tenant_name | doc_id | title | attempt_no | processor_code | processor_label | job_state |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acme | Acme Co | 1 | Guide | 1 | fast-v1 | Quick | failed |
| acme | Acme Co | 1 | Guide | 2 | careful-v1 | Careful | success |
| acme | Acme Co | 2 | Draft | 1 | careful-v1 | Careful | success |
| other | Other Co | 1 | Private | 1 | careful-v1 | Careful | failed |

Each row now represents one attempt. Repetition remains: tenant names, document titles, and processor labels appear more than once. 1NF gives us addressable records; it does not decide which repeated facts belong in separate relations.

## 3.2.2.2 Identify the rules before looking for a smaller table

A functional dependency says that agreeing on one set of attributes requires agreement on another in every valid state of the model. We write `X -> Y` for “X determines Y.” X is the determinant, the attributes that identify the corresponding Y value. This is a rule of meaning, not a claim that one field was calculated numerically from another.

Our import contract supplies these rules:

| Determinant | Determined current fact |
| --- | --- |
| tenant_id | tenant_name |
| tenant_id, doc_id | external_key, title |
| tenant_id, external_key | doc_id, title |
| processor_code | processor_label |
| tenant_id, doc_id, attempt_no | processor_code, job_state |

A tenant has one current display name. A complete document identity has one external key and title. Its tenant/external key is an alternate identity, as in 3.2.1. A processor code identifies one configured processor and its current display label; processors may be selected differently for different attempts. A particular attempt records one selected processor and one state in this simplified export.

These are not all facts that happen to be unique in four rows. Titles currently differ across the three documents, but that does not establish title -> document identity. Two processors could also share a display label. A finite sample can expose a violated dependency; it cannot prove a proposed dependency must hold for every future valid state. We choose dependencies from the domain and enforce the chosen identities.

Trace the attempt key `(tenant_id,doc_id,attempt_no)`. It determines the attempt's processor and state. The document part determines title/external key; the tenant part determines the name; the processor code determines the label. We can therefore recover every attribute in the export. Removing attempt_no would merge Guide's two attempts; removing tenant would merge customers' document numbers; removing doc_id would merge attempts on different documents.

There is also the alternate candidate key `(tenant_id,external_key,attempt_no)`: tenant/external key determines doc_id, after which the same derivation applies. As 3.2.1 taught, a candidate key is minimal and identifying. Normal-form reasoning must consider all candidate keys, not just the one labeled PRIMARY KEY in SQL.

The repeated current facts create three kinds of anomaly. An update anomaly appears when a processor rename changes one row but not another. An insertion anomaly appears when a processor cannot be recorded before any attempt uses it without inventing an attempt. A deletion anomaly appears when deleting Draft's only attempt also loses its document facts. Those failures tell us what the next decomposition must separate.

## 3.2.2.3 Remove dependencies on only part of an attempt key

Second normal form, 2NF, requires 1NF and full dependence of every non-prime attribute on every candidate key. A prime attribute participates in at least one candidate key; a non-prime attribute participates in none. Full dependence means the determined value cannot be obtained from a proper subset of that candidate key.

In our export, tenant_name and title are non-prime. tenant_name depends on tenant_id alone, not on the document and attempt. title depends on the document pair, not on attempt_no. These are partial dependencies on the composite attempt keys. The current tenant name should not have to be rewritten once per attempt or even once per document.

Separate those facts:

```text
tenants(tenant_id, tenant_name)
documents(tenant_id, doc_id, external_key, title)
jobs(tenant_id, doc_id, attempt_no,
     processor_code, processor_label, job_state)
```

For Guide's two attempt rows, store one acme tenant row and one acme/1 document row. Keep two job rows because they represent distinct events. Other/1 remains a different document. The job's full document reference reconnects the records without copying their current descriptive fields.

Do not put tenant_name into documents merely because that is fewer copies than before. It would still depend on only tenant_id within that table's composite keys. Extract tenants too. Likewise, placing each field in its own one-column table would not preserve the identifying relationships; normalization is not a competition to minimize table width.

external_key needs special care in the formal explanation. It participates in the export's alternate candidate key and is therefore prime there. Its partial dependence alone is not our proof of a 2NF violation; the non-prime title and tenant_name establish that violation. We still move external_key into documents because it is a document identity fact. This is one reason the slogan “depends on the whole primary key” is too imprecise as a definition.

The remaining job table's non-prime processor_code, processor_label, and job_state depend on the full attempt identity under our rules. Neither tenant/document without the attempt, nor another proper subset of that key, identifies the selected processor for all valid future data. We have removed the partial dependencies, but careful-v1's label can still be repeated across jobs. That unresolved update anomaly motivates 3NF.

**Try it:** add a generated job_row_id to the original flat table. Has that moved the tenant name or processor label to one authoritative place?

**Answer:** no. It adds another identifier while leaving the original business identities and repeated facts. Analyze the dependencies and candidate keys that still exist rather than treating a single-column PRIMARY KEY as proof that the model is normalized.

## 3.2.2.4 Remove the current processor label from individual attempts

In the 2NF job table, the full attempt key determines processor_code, and processor_code determines processor_label. The attempt therefore determines the label through that intermediate attribute. This is a transitive dependency. The processor code is not a key of jobs: careful-v1 appears on three different attempts.

```text
(tenant_id, doc_id, attempt_no)
                |
                v
          processor_code
                |
                v
          processor_label
```

Updating only one job's label now permits disagreement about the same processor. Move the current descriptive fact into its own keyed relation:

```text
processors(processor_code, processor_label)
jobs(tenant_id, doc_id, attempt_no, processor_code, job_state)
```

Only one careful-v1 row owns its current label. Three jobs reference its code. Renaming that one processor row changes all joined current-label reports, while every attempt's own code and state remain intact. We can also register an unused processor without fabricating a job, and deleting a job no longer erases the processor definition.

Third normal form, 3NF, rules out the problematic transitive dependencies on non-prime facts. More precisely, for each nontrivial dependency `X -> a`, either X is a superkey or a is prime. Here a is one attribute; nontrivial means it is not already part of X. A superkey identifies the whole row, and prime retains its “part of any candidate key” meaning. This criterion is useful after the concrete trace because it explains exactly why processor_code -> processor_label is wrong inside jobs: the code is not a jobs superkey, and the label is non-prime.

Inside processors the same dependency is appropriate because processor_code is that table's key. In tenants, tenant_id identifies its name. In documents, both tenant/document ID and tenant/external key identify its current facts. In jobs, the complete attempt key identifies its selected code and state. Under the declared dependencies, these four operational tables satisfy 3NF.

The prime-attribute exception matters in more complicated schemas with overlapping candidate keys. Requiring every determinant of every nontrivial dependency to be a superkey would be a stronger condition than 3NF. Our example does not need that exception to keep processor_label inside jobs; it is plainly non-prime. Do not replace the formal rule with “every field except the primary key must be independent of every other field” in a general model.

## 3.2.2.5 Show that the original report survives the decomposition

Splitting a table is only useful if the needed information remains recoverable. A lossless decomposition lets us reconstruct the original valid relation without inventing combinations or dropping its original rows. The word concerns information preservation, not execution speed.

Rebuild the attempt-grain export explicitly:

```sql
SELECT j.tenant_id, t.tenant_name, j.doc_id, d.external_key, d.title,
       j.attempt_no, j.processor_code, p.processor_label, j.job_state
FROM jobs AS j
JOIN tenants AS t ON t.tenant_id = j.tenant_id
JOIN documents AS d
  ON d.tenant_id = j.tenant_id AND d.doc_id = j.doc_id
JOIN processors AS p ON p.processor_code = j.processor_code
ORDER BY j.tenant_id, j.doc_id, j.attempt_no;
```

The four original attempt rows return, including both Guide attempts and other's document 1. Each job has exactly one required matching document because of its full foreign key and the parent key's uniqueness. Each processor code matches one processor row, and the tenant key matches one name. Those facts prevent both missing matches and multiplication for the admitted attempts.

The key conditions are part of the reasoning, not optional decorations. Omit the tenant comparison when joining documents and the fixture yields seven combinations instead of four, including acme jobs labeled Private. These invented combinations are often called spurious rows. The decomposition did not demand that mistake; the incomplete reconstruction described a broader relationship.

We also preserve the declared functional dependencies in enforceable places. The tenant key owns one name, document keys own their mapping and title, the processor key owns one current label, and the attempt key owns code/state. The local key rules enforce these dependencies without reconstructing the full export merely to check them. Foreign keys enforce the connections between those local facts. This is dependency preservation for the dependencies used in this example, not a proof that an arbitrary table split preserves every possible rule.

A normalized schema can store facts the old export could not express independently. A document with no jobs remains a valid document but appears in no row of this attempt-grain inner-join export. That is intentional: a report of attempts cannot invent an attempt for it. Use a document-preserving query when the request is for all documents. Preserving the original export and representing independent entity lifetimes are compatible goals.

## 3.2.2.6 Validate the input before calling it a decomposition

A raw export may already disagree with the declared dependencies. If two rows give acme different current names, choosing whichever one happens to be read first would conceal the conflict. SELECT DISTINCT is not an authority policy either: two different names remain two distinct rows, while a later unique-key failure does not explain which value should win.

Our loader first remembers each determinant and its agreed value. A repeated determinant with another value raises a dependency error before any operational insert begins:

```python
# Partial guided helper; included in the complete module below.
def remember(mapping, key, value):
    if key in mapping and mapping[key] != value:
        raise ValueError('export contradicts a declared functional dependency')
    mapping[key] = value
```

For the first acme/1 row, documents remembers `(acme,1) -> (guide-v1,Guide)`. Its second attempt repeats that same value, so the entry stays consistent. If the second row says another title, remember raises rather than arbitrarily choosing a current fact. Processor labels and tenant names use the same mechanism with their own determinants.

The complete loader collects four structures: tenants maps IDs to names, documents maps tenant/document pairs to external key and title, processors maps codes to labels, and jobs retains one tuple per attempt. After validation, it inserts the parent facts and then the jobs within one transaction. The document alternate-key constraint catches a second document ID claiming the same tenant/external key; duplicate attempt keys also remain database errors. The transaction rolls back all operational inserts on such a failure.

This is a one-shot load into empty normalized tables. It is not a concurrent merge policy, a conflict-resolution migration runner, or a validator for arbitrary JSON shapes. It materializes the supplied rows in memory, so a large import needs its own staging/size strategy. The retained flat_import table is an input snapshot for the experiment, not a second current authority that must be updated alongside the operational tables.

## 3.2.2.7 Distinguish repeated current facts from historical facts

The processor rename updates every current-label report by design. Suppose an audit instead asks which human-readable label was shown when each attempt ran. That is a different fact. A processor_label_at_run on the job can legitimately preserve an old label even after the processor's current label changes.

In that historical model, processor_code no longer determines processor_label_at_run across attempts at different times. The attribute depends on the recorded event, not just the current processor definition. Similar-looking strings in two tables do not by themselves prove a normal-form violation. Versioned processor definitions are another possible model when configuration history needs a stable identity; its key must include the version distinctions the workflow relies on.

Likewise, a rendered document payload, a contractual snapshot, and a cached current title can contain identical text while representing different claims. Ask whether it is an independently meaningful historical value, an authoritative current fact, or a derived copy maintained from something else. Normalization follows the dependencies of those meanings.

The same caution applies to domains. Our processor codes are globally defined. If every tenant can define its own fast-v1 with a different current label, the determinant becomes `(tenant_id,processor_code)`, and both its key and references must change. Merely adding a tenant filter to one report would not repair a globally keyed model that expresses the wrong identity.

## 3.2.2.8 Introduce denormalization only after naming its owner

The dashboard repeatedly asks for job counts per document. We can compute them from the normalized source:

```sql
SELECT d.tenant_id, d.doc_id, COUNT(j.attempt_no) AS job_count
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
GROUP BY d.tenant_id, d.doc_id
ORDER BY d.tenant_id, d.doc_id;
```

Initially acme/1 has two jobs, acme/2 one, and other/1 one. The non-NULL attempt number counts real matches; if we add Notes without jobs, the left join retains it with count zero. This query remains the authoritative derivation of the count.

A denormalized read model deliberately stores a result derivable from other maintained facts. Our job_count_snapshot table stores these counts for a later read. It has a valid document key and a nonnegative-count check, but those constraints cannot prove the stored count agrees with jobs.

Trace one additional Guide attempt:

```text
before new job:   live count 2; stored snapshot 2
insert attempt 3
before refresh:   live count 3; stored snapshot 2
refresh snapshot
                 live count 3; stored snapshot 3
```

We reproduce this exact stale interval in the demo and tests. jobs owns the operational attempt facts; the snapshot is a disposable derived copy. refresh_counts rebuilds it in a transaction from a live-count SELECT, and callers must supply a connection without unrelated pending writes. Refreshing is explicit and manual in this exercise.

A stale-but-nonnegative value can even pass the database's structural integrity checks. Setting the snapshot to 999 violates the intended derivation but neither its local CHECK nor its document foreign key. This is the maintenance obligation introduced by the extra copy, not an argument against those constraints.

Decide the allowed staleness and how readers will distinguish a missing snapshot row from a genuine zero before exposing this as a product API. Periodic rebuild, updates in the same transaction as each source change, triggers, and event-driven maintenance have different failure and operational costs. An exact increment-on-insert scheme also has to handle deletion, reassignment, replay, and every relevant writer. Our manually refreshed table does not claim those guarantees.

PostgreSQL materialized views similarly store query results and can require refresh to reflect source changes. They are not ordinary views, which provide a query definition without the same persisted result semantics. Our SQLite snapshot table illustrates the freshness question; it is not an execution or benchmark of PostgreSQL materialized-view features.

## 3.2.2.9 Run the model and its deliberate stale summary

Save `normalization.sql` and `normalization_lesson.py` beside one another. The module locates the SQL file relative to itself. This fresh, focused schema omits unrelated fields such as token counts and lineage so each declared dependency is visible; it does not propose removing them from a production service.

All attributes involved in the theoretical dependencies are required scalar values in this experiment. The 3NF classification assumes the stated dependencies and valid source states, not merely the syntax of a CREATE TABLE. SQL does not infer or certify a normal form from one data sample.

```sql file=normalization.sql
CREATE TABLE flat_import (
    tenant_id TEXT NOT NULL, tenant_name TEXT NOT NULL,
    doc_id INTEGER NOT NULL, external_key TEXT NOT NULL, title TEXT NOT NULL,
    attempt_no INTEGER NOT NULL, processor_code TEXT NOT NULL,
    processor_label TEXT NOT NULL, job_state TEXT NOT NULL,
    PRIMARY KEY (tenant_id, doc_id, attempt_no),
    UNIQUE (tenant_id, external_key, attempt_no)
) STRICT;

CREATE TABLE tenants (
    tenant_id TEXT NOT NULL PRIMARY KEY, tenant_name TEXT NOT NULL
) STRICT;
CREATE TABLE documents (
    tenant_id TEXT NOT NULL, doc_id INTEGER NOT NULL,
    external_key TEXT NOT NULL, title TEXT NOT NULL,
    PRIMARY KEY (tenant_id, doc_id), UNIQUE (tenant_id, external_key),
    FOREIGN KEY (tenant_id) REFERENCES tenants (tenant_id) ON DELETE RESTRICT
) STRICT;
CREATE TABLE processors (
    processor_code TEXT NOT NULL PRIMARY KEY, processor_label TEXT NOT NULL
) STRICT;
CREATE TABLE jobs (
    tenant_id TEXT NOT NULL, doc_id INTEGER NOT NULL,
    attempt_no INTEGER NOT NULL CHECK (attempt_no > 0),
    processor_code TEXT NOT NULL, job_state TEXT NOT NULL
        CHECK (job_state IN ('success','failed')),
    PRIMARY KEY (tenant_id, doc_id, attempt_no),
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents (tenant_id, doc_id) ON DELETE RESTRICT,
    FOREIGN KEY (processor_code)
        REFERENCES processors (processor_code) ON DELETE RESTRICT
) STRICT;
CREATE TABLE job_count_snapshot (
    tenant_id TEXT NOT NULL, doc_id INTEGER NOT NULL,
    job_count INTEGER NOT NULL CHECK (job_count >= 0),
    PRIMARY KEY (tenant_id, doc_id),
    FOREIGN KEY (tenant_id, doc_id)
        REFERENCES documents (tenant_id, doc_id) ON DELETE CASCADE
) STRICT;
```

The flat snapshot keeps the original attempt grain for comparison. Operational parent keys and foreign keys implement the decomposed identities. The loader's `(*key, *value)` expression expands a document's two identity fields and two descriptive fields into the four insert positions; it does not merge identities across tenants. The snapshot refresh counts from documents through a left join, retaining real zero-job documents.

```python file=normalization_lesson.py
from contextlib import closing
from pathlib import Path
import sqlite3

FLAT = [
    ('acme','Acme Co',1,'guide-v1','Guide',1,'fast-v1','Quick','failed'),
    ('acme','Acme Co',1,'guide-v1','Guide',2,'careful-v1','Careful','success'),
    ('acme','Acme Co',2,'draft-v1','Draft',1,'careful-v1','Careful','success'),
    ('other','Other Co',1,'guide-v1','Private',1,'careful-v1','Careful','failed'),
]
EXPORT = '''
SELECT j.tenant_id,t.tenant_name,j.doc_id,d.external_key,d.title,
       j.attempt_no,j.processor_code,p.processor_label,j.job_state
FROM jobs AS j
JOIN tenants AS t ON t.tenant_id=j.tenant_id
JOIN documents AS d ON d.tenant_id=j.tenant_id AND d.doc_id=j.doc_id
JOIN processors AS p ON p.processor_code=j.processor_code
ORDER BY j.tenant_id,j.doc_id,j.attempt_no
'''
LIVE_COUNTS = '''
SELECT d.tenant_id,d.doc_id,COUNT(j.attempt_no) AS job_count
FROM documents AS d
LEFT JOIN jobs AS j ON j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id
GROUP BY d.tenant_id,d.doc_id
'''


def create_empty():
    connection=sqlite3.connect(':memory:',autocommit=True)
    try:
        connection.execute('PRAGMA foreign_keys=ON')
        if connection.execute('PRAGMA foreign_keys').fetchone()!=(1,):
            raise RuntimeError('foreign-key enforcement unavailable')
        connection.executescript(Path(__file__).with_name('normalization.sql').read_text())
        connection.autocommit=False
        return connection
    except BaseException:
        connection.close()
        raise


def remember(mapping,key,value):
    if key in mapping and mapping[key]!=value:
        raise ValueError('export contradicts a declared functional dependency')
    mapping[key]=value


def load_export(connection,rows):
    # A one-shot load into empty normalized tables; not an upsert/migration.
    tenants,documents,processors,jobs={},{},{},[]
    for tenant,name,doc,external,title,attempt,code,label,state in rows:
        remember(tenants,tenant,name)
        remember(documents,(tenant,doc),(external,title))
        remember(processors,code,label)
        jobs.append((tenant,doc,attempt,code,state))
    with connection:
        connection.executemany('INSERT INTO tenants VALUES (?,?)',tenants.items())
        connection.executemany('INSERT INTO processors VALUES (?,?)',processors.items())
        connection.executemany('INSERT INTO documents VALUES (?,?,?,?)',
                               [(*key,*value) for key,value in documents.items()])
        connection.executemany('INSERT INTO jobs VALUES (?,?,?,?,?)',jobs)


def create_fixture():
    connection=create_empty()
    try:
        # Retained input snapshot for comparison, not an operational authority.
        with connection:
            connection.executemany('INSERT INTO flat_import VALUES (?,?,?,?,?,?,?,?,?)',FLAT)
        load_export(connection,FLAT)
        return connection
    except BaseException:
        connection.close()
        raise


def refresh_counts(connection):
    # Caller supplies a connection with no unrelated pending writes.
    with connection:
        connection.execute('DELETE FROM job_count_snapshot')
        connection.execute('INSERT INTO job_count_snapshot '+LIVE_COUNTS)


if __name__=='__main__':
    with closing(create_fixture()) as database:
        print('reconstructed rows:',len(database.execute(EXPORT).fetchall()))
        refresh_counts(database)
        with database:
            database.execute("INSERT INTO jobs VALUES ('acme',1,3,'fast-v1','success')")
        print('snapshot:',database.execute("SELECT job_count FROM job_count_snapshot WHERE tenant_id='acme' AND doc_id=1").fetchone()[0])
        print('live:',database.execute("SELECT COUNT(*) FROM jobs WHERE tenant_id='acme' AND doc_id=1").fetchone()[0])
        refresh_counts(database)
        print('refreshed:',database.execute("SELECT job_count FROM job_count_snapshot WHERE tenant_id='acme' AND doc_id=1").fetchone()[0])
```

Run the module with CPython 3.13 and SQLite 3.37 or later for STRICT tables. The examples were executed with CPython 3.13.11 and SQLite 3.45.1; no third-party packages are required. `closing` closes the connection when its block exits, while `with connection` commits a successful transaction or rolls it back after an exception. Enabling foreign keys before switching off autocommit ensures that the setting takes effect outside a transaction.

```bash
python3.13 normalization_lesson.py
```

The observed output was:

```text
reconstructed rows: 4
snapshot: 2
live: 3
refreshed: 3
```

The first line checks reconstruction at the original attempt grain. The next three expose the additional maintenance obligation: inserting a legitimate job changes the source without automatically maintaining the snapshot. Refresh restores agreement for this experiment; it does not promise a permanently current value after later writes.

Nothing in this four-row fixture establishes that storing counts makes a real dashboard faster. Before accepting the additional copy, measure the actual query and its plan, consider suitable indexes, and establish whether the read cost matters under the required workload. Rebuilding all counts adds work and storage; a realistic decision must include refresh cost, freshness requirements, and recovery from failed maintenance.

## 3.2.2.10 Try changing the rules before changing the tables

**Exercise 1.** A colleague removes only processor_label from the flat export and calls the remaining table 2NF. Which dependency still contradicts that claim? Does replacing the primary key with a generated row ID repair it?

**Solution.** The non-prime title still depends on `(tenant_id,doc_id)`, a proper subset of the original candidate key `(tenant_id,doc_id,attempt_no)`. Tenant name also depends on only tenant_id. Adding a generated ID does not erase the original business candidate keys or their partial dependencies. Normalization examines all candidate keys and the facts they determine, rather than rewarding whichever key is declared PRIMARY KEY.

**Exercise 2.** Start from the initial fixture, refresh the summary, and delete acme/2's only job. Predict the document row, the live count, and the stored count. Would COUNT(*) in the left-join query give the right live count?

**Solution.** Draft remains a document because the job references it, rather than owning its existence. Its live count becomes zero, while its stored count stays one until refresh. The left join produces a retained document row with NULL job fields; COUNT(*) would count that row as one. COUNT(j.attempt_no) ignores the NULL placeholder and counts zero real attempts. A refreshed snapshot therefore contains an explicit zero rather than dropping the document.

**Exercise 3.** A customer requires the label displayed at execution time, and another customer wants to rename its own processor independently of other tenants. Explain the two separate modeling changes.

**Solution.** A recorded label_at_run is an event fact: later renaming the current processor must not rewrite that history. It can be stored with the attempt, or obtained from an immutable version referenced by the attempt. Tenant-specific current definitions require `(tenant_id,processor_code)` as the processor key and the corresponding composite foreign key on jobs. Recording history does not repair a missing tenant boundary, and adding tenant identity does not by itself preserve past labels.

**Exercise 4.** The dashboard now promises an exact current count after every successful job write. Propose what must change, and explain why a nonnegative CHECK plus a nightly refresh is insufficient.

**Solution.** Reading the live aggregate avoids maintaining a separate count and should be evaluated first. If a stored count is justified, every source mutation must maintain it under an appropriate transaction and concurrency design, including deletions and any movement between documents. Retries must not count an already-recorded attempt twice. A nonnegative check constrains a value's range, not its derivation, and a nightly refresh deliberately permits an interval of disagreement. The manual snapshot here does not meet the changed requirement.

## 3.2.2.11 Appendix: reproduce the correctness checks

Save the following as `test_normalization_lesson.py` beside the two implementation files. Its thirteen tests check the information-preserving reconstruction, update and deletion behavior, rejected conflicting dependencies, transaction rollback, tenant-aware joins, and the deliberately stale derived count. The structural-integrity test is especially useful: it demonstrates that a valid database structure can still contain an incorrect derived value.

```bash
python3.13 -m unittest -q test_normalization_lesson.py
```

```python file=test_normalization_lesson.py
from contextlib import closing
import sqlite3
import unittest
from normalization_lesson import create_empty,create_fixture,load_export,refresh_counts,EXPORT,FLAT,LIVE_COUNTS


class NormalizationTests(unittest.TestCase):
    def setUp(self):
        self.database=create_fixture()
        self.addCleanup(self.database.close)

    def query(self,sql,values=()):
        return self.database.execute(sql,values).fetchall()

    def test_reconstruction_preserves_all_original_attempts(self):
        self.assertEqual(self.query(EXPORT),FLAT)
        self.assertEqual(self.query('SELECT COUNT(*) FROM jobs'),[(4,)])

    def test_single_metadata_update_reaches_all_current_labels(self):
        with self.database:
            self.database.execute("UPDATE processors SET processor_label='Careful Plus' WHERE processor_code='careful-v1'")
        rows=self.query(EXPORT)
        self.assertEqual([r[7] for r in rows if r[6]=='careful-v1'],['Careful Plus']*3)
        self.assertEqual(self.query("SELECT COUNT(*) FROM processors WHERE processor_code='careful-v1'"),[(1,)])

    def test_flat_update_anomaly_survives_its_key_constraints(self):
        with self.database:
            self.database.execute("UPDATE flat_import SET processor_label='Careful Plus' WHERE tenant_id='acme' AND doc_id=1 AND attempt_no=2")
        self.assertEqual(self.query("SELECT DISTINCT processor_label FROM flat_import WHERE processor_code='careful-v1' ORDER BY processor_label"),
                         [('Careful',),('Careful Plus',)])

    def test_metadata_can_exist_before_any_job(self):
        with self.database:
            self.database.execute("INSERT INTO processors VALUES ('new-v1','New processor')")
            self.database.execute("INSERT INTO documents VALUES ('acme',5,'notes-v1','Notes')")
        self.assertEqual(self.query("SELECT COUNT(*) FROM jobs WHERE processor_code='new-v1'"),[(0,)])
        self.assertEqual(self.query("SELECT title FROM documents WHERE tenant_id='acme' AND doc_id=5"),[('Notes',)])

    def test_deleting_last_job_preserves_document(self):
        with self.database:
            self.database.execute("DELETE FROM jobs WHERE tenant_id='acme' AND doc_id=2")
        self.assertEqual(self.query("SELECT title FROM documents WHERE tenant_id='acme' AND doc_id=2"),[('Draft',)])

    def test_missing_tenant_join_creates_spurious_combinations(self):
        rows=self.query('''SELECT j.tenant_id,j.doc_id,d.title FROM jobs AS j
            JOIN documents AS d ON d.doc_id=j.doc_id''')
        self.assertEqual(len(rows),7)
        self.assertIn(('acme',1,'Private'),rows)

    def test_contradictory_dependencies_rejected_before_load(self):
        for index,value in ((1,'Another name'),(4,'Another title'),(7,'Different label')):
            with self.subTest(index=index):
                changed=list(FLAT[1]);changed[index]=value
                with closing(create_empty()) as connection:
                    with self.assertRaises(ValueError):
                        load_export(connection,[FLAT[0],tuple(changed),FLAT[2]])
                    self.assertEqual(connection.execute('SELECT COUNT(*) FROM tenants').fetchone(),(0,))

    def test_alternate_key_collision_rolls_back_load(self):
        changed=list(FLAT[2]);changed[3]='guide-v1'
        with closing(create_empty()) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                load_export(connection,[FLAT[0],tuple(changed)])
            for table in ('tenants','documents','processors','jobs'):
                self.assertEqual(connection.execute(f'SELECT COUNT(*) FROM {table}').fetchone(),(0,))

    def test_document_attempt_identity_is_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.database:
                self.database.execute("INSERT INTO jobs VALUES ('acme',1,1,'fast-v1','success')")

    def test_processor_reference_is_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.database:
                self.database.execute("INSERT INTO jobs VALUES ('acme',1,3,'absent','success')")

    def test_snapshot_is_stale_until_refresh(self):
        refresh_counts(self.database)
        with self.database:
            self.database.execute("INSERT INTO jobs VALUES ('acme',1,3,'fast-v1','success')")
        self.assertEqual(self.query("SELECT job_count FROM job_count_snapshot WHERE tenant_id='acme' AND doc_id=1"),[(2,)])
        self.assertEqual(self.query("SELECT COUNT(*) FROM jobs WHERE tenant_id='acme' AND doc_id=1"),[(3,)])
        refresh_counts(self.database)
        self.assertEqual(self.query("SELECT job_count FROM job_count_snapshot WHERE tenant_id='acme' AND doc_id=1"),[(3,)])

    def test_refresh_includes_real_zero_and_retains_tenant_scope(self):
        with self.database:
            self.database.execute("INSERT INTO documents VALUES ('acme',5,'notes-v1','Notes')")
        refresh_counts(self.database)
        self.assertEqual(self.query('SELECT * FROM job_count_snapshot ORDER BY tenant_id,doc_id'),
                         [('acme',1,2),('acme',2,1),('acme',5,0),('other',1,1)])
        self.assertEqual(self.query(LIVE_COUNTS+' ORDER BY d.tenant_id,d.doc_id'),self.query('SELECT * FROM job_count_snapshot ORDER BY tenant_id,doc_id'))

    def test_denormalized_count_check_cannot_prove_freshness(self):
        refresh_counts(self.database)
        with self.database:
            self.database.execute("UPDATE job_count_snapshot SET job_count=999 WHERE tenant_id='acme' AND doc_id=1")
        self.assertEqual(self.query("SELECT job_count FROM job_count_snapshot WHERE tenant_id='acme' AND doc_id=1"),[(999,)])
        self.assertEqual(self.query('PRAGMA foreign_key_check'),[])
        self.assertEqual(self.query('PRAGMA integrity_check'),[('ok',)])


if __name__=='__main__':
    unittest.main()
```

All thirteen tests passed in the stated runtime. Both standalone SELECT examples were also executed against the fixture. The exercises' deletion and zero-count prediction was reproduced; these are correctness checks, not load tests or performance measurements. PostgreSQL-specific materialized-view behavior was checked in its version 18 documentation, not executed on a PostgreSQL server.

## 3.2.2.12 Closing thought

A good decomposition gives each current fact a clear home while preserving the relationships needed to recover the original question. Every deliberate copy then carries a new question of its own: who keeps it true, and how will a reader know when it is no longer current?

## Sources

- E. F. Codd, [A Relational Model of Data for Large Shared Data Banks](https://www.engineering.upenn.edu/~zives/03f/cis550/codd.pdf), June 1970, and [Further Normalization of the Data Base Relational Model](https://forum.thethirdmanifesto.com/wp-content/uploads/asgarosforum/987737/00-efc-further-normalization.pdf), IBM Research Report RJ909, August 31, 1971. Original papers supporting relational normalization, functional dependencies, prime attributes, partial and transitive dependencies, and reconstruction. The latter is an archived copy of the original report.
- PostgreSQL 18 documentation, [Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html). Supports the distinction between primary/unique keys, foreign keys, and local checks; these mechanisms enforce different parts of the model.
- PostgreSQL 18 documentation, [Materialized Views](https://www.postgresql.org/docs/18/rules-materializedviews.html). Supports persisted query results, explicit refresh, and the possibility that stored results are not current. Its performance examples are not measurements of this lesson.
- SQLite documentation, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html) and [STRICT Tables](https://www.sqlite.org/stricttables.html), together with Python 3.13 documentation, [sqlite3 — DB-API 2.0 interface for SQLite databases](https://docs.python.org/3.13/library/sqlite3.html). Support connection-level foreign-key activation, strict-table behavior, bound parameters, transaction contexts, and the autocommit API used by the executable example.

Verified on: 2026-12-11
