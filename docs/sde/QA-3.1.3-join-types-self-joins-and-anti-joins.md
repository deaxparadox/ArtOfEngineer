<a id="topic-3-1-3"></a>

# 3.1.3 JOIN types, self-joins, and anti-joins

The dashboard says three documents exist, but its new processing-history view displays four rows. Another version hides the document that has never been processed. A third shows a different customer's successful job. Each query uses real records; the mistakes lie in how it combines them.

A document and a processing attempt are different things. One document may have several attempts, and an attempt may still be waiting for assignment. We need to combine those records without pretending every document has exactly one job. We will follow the same dashboard from a first matching query to a complete job-count report and a list of documents that still lack success.

**Scope:** [3.1.3](README.md#topic-3-1-3), JOIN types, self-joins, and anti-joins: pair matching, INNER/CROSS/LEFT/RIGHT/FULL joins, complete tenant identity, ON versus WHERE, duplicate expansion, counting matched rows, parent-document relationships, and EXISTS/NOT EXISTS. Subqueries appear here only as needed for existence tests; their wider construction belongs to [3.1.4](README.md#topic-3-1-4). This separate study-unit file preserves the roadmap ID and does not mark mastery.

**Prerequisites and setup:** [3.1.1 SELECT and WHERE](QA-3.1.1-select-and-where.md#topic-3-1-1) and [3.1.2 GROUP BY and HAVING](QA-3.1.2-group-by-and-having.md#topic-3-1-2). Runnable code uses CPython 3.13.11, standard-library sqlite3, and SQLite 3.45.1 on Linux. RIGHT and FULL joins require SQLite 3.39.0 or later. PostgreSQL semantics are checked against version 18 documentation; no PostgreSQL server is used. All documents and jobs are hypothetical local fixtures.

## 3.1.3.1 Separate a document from its attempts

This drill uses a smaller, deliberately changed schema. The previous fixture used globally unique document IDs. Here IDs are allocated independently within each tenant: acme's document 1 and other's document 1 are different documents. Their complete identity is the pair `(tenant_id, doc_id)`. A composite key is a key made of more than one column; both values matter when matching this identity.

The documents are:

| tenant_id | doc_id | title | tokens | parent_id |
| --- | --- | --- | --- | --- |
| acme | 1 | Guide | 120 | NULL |
| acme | 2 | Draft | 0 | 1 |
| acme | 5 | Notes | NULL | 1 |
| other | 1 | Private | 900 | NULL |
| other | 9 | Secret | 50 | 1 |

The parent column will let a derived document refer to another document in its own tenant. NULL means it has no parent. This is a new exercise fixture, not a migration applied to the earlier lessons.

Jobs record attempts independently:

| job_id | tenant_id | doc_id | state | note |
| --- | --- | --- | --- | --- |
| 101 | acme | 1 | success | NULL |
| 102 | acme | 1 | failed | timeout |
| 103 | acme | 2 | failed | bad input |
| 104 | acme | NULL | queued | NULL |
| 201 | other | 1 | success | private |

Job IDs are globally unique in this fixture. Job 104 is intentionally unassigned, not a broken reference. A database foreign key, a rule requiring a referenced record to exist, checks each non-NULL document reference against the full tenant/document key. It permits our nullable assignment. The same kind of reference connects each non-root document to its parent.

That rule does not require every document to have a job or limit a document to one job. Nor does it repair a query that matches only half the key. Constraints protect stored relationships; the query must still describe which pairs it wants.

## 3.1.3.2 Start by matching the pairs we actually mean

A join combines rows from two table inputs. `documents AS d` gives the document input the short alias d; `jobs AS j` gives the job input alias j. A qualified column such as `d.doc_id` says which input supplies the value. Both tables have doc_id, so the qualification also prevents ambiguity.

An INNER JOIN emits one result for every pair satisfying its ON condition:

```sql
SELECT d.doc_id, d.title, j.job_id, j.state
FROM documents AS d
INNER JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE d.tenant_id = 'acme'
ORDER BY d.doc_id, j.job_id;
```

Start with acme/1. Jobs 101 and 102 have both the same tenant and document ID, so each produces a result row. Job 201 shares the numeric document ID but not the tenant and therefore fails. Acme/2 matches job 103. Acme/5 matches nothing and contributes no result to this inner join. Unassigned job 104's NULL document ID does not compare equal to any document ID.

The result is `(1, Guide, 101, success)`, `(1, Guide, 102, failed)`, and `(2, Draft, 103, failed)`. Repeated document 1 is a necessary representation of two matching attempts. `JOIN` without the word INNER means an inner join in these examples.

```text
document acme/1 -> job 101 -> one joined row
                -> job 102 -> another joined row

document acme/2 -> job 103 -> one joined row

document acme/5 -> no job  -> no INNER JOIN row
```

This walkthrough defines the result; it does not require the engine to perform literal nested Python loops. The optimizer may choose another physical method that preserves the same matching semantics.

Now try the incomplete condition `ON j.doc_id = d.doc_id`. Filtering d to acme does not automatically filter j to acme. Job 201 matches acme/1 numerically and leaks into the result. The missing tenant comparison is a correctness and authorization-boundary defect, not a harmless extra duplicate. The full-key match is necessary, while an authorized tenant supplied by the application remains a separate requirement.

When matching column names are identical, `USING (tenant_id, doc_id)` is shorthand for those two equality comparisons. It also merges the named key columns in the joined output. An explicit list keeps the identity decision visible. `NATURAL JOIN` instead uses every column name shared by the inputs; adding another shared column later can silently change the matching rule. We keep ON in the runnable report so the relationship and any additional status condition are explicit.

**Try it:** document acme/1 has two jobs. Does a foreign key make an inner join return just one of them?

**Answer:** no. The key ensures a referenced document exists. It imposes no uniqueness on the jobs' document reference, so both matching jobs remain. Enforcing one job per document would require a different data rule and would contradict our retry history.

## 3.1.3.3 See the product before the matching rule

A CROSS JOIN pairs every left row with every right row. Among acme's three documents and four jobs, it yields twelve pairs:

```sql
SELECT d.doc_id, j.job_id
FROM documents AS d
CROSS JOIN jobs AS j
WHERE d.tenant_id = 'acme' AND j.tenant_id = 'acme'
ORDER BY d.doc_id, j.job_id;
```

Document 1 appears with 101, 102, 103, and 104; so do documents 2 and 5. These are candidate combinations, not claims that each job belongs to each document. With N left rows and M right rows, the product has N times M pairs. N and M mean the numbers of input rows, respectively.

Adding the complete relationship condition would retain just the three pairs from our inner join. This is a useful logical model for understanding joins and a warning about a forgotten relationship condition. It does not mean a good database engine must first allocate the entire product for an ordinary equijoin, a join using equality conditions.

An intentional cross product can build a grid of documents and candidate processing choices. Omitting an ON condition accidentally is another matter. Prefer explicit JOIN syntax to comma-separated table inputs so the matching decision is visible.

## 3.1.3.4 Preserve documents that have never been attempted

The customer wants all three documents, including Notes with no processing history. An inner join cannot express that preservation rule. A LEFT JOIN keeps every left-side row: it emits each matching pair, or one row with NULLs for the right side if there are no matches.

```sql
SELECT d.doc_id, d.title, j.job_id, j.state
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE d.tenant_id = 'acme'
ORDER BY d.doc_id, j.job_id;
```

The first three results are the same matches as before. A fourth is `(5, Notes, NULL, NULL)`. This added row is NULL-extended: it carries the real document fields and missing job fields so the document remains represented. The database did not create a job with a NULL identity, and it did not modify the stored data.

```text
left document    matching jobs     LEFT JOIN contribution
acme/1          101, 102           2 rows
acme/2          103                1 row
acme/5          none               1 NULL-extended row
```

Four joined rows and three documents are now perfectly consistent. If a document has m matching jobs, an inner join contributes m rows, while a left join contributes m when m is positive and one when it is zero. This describes each document's contribution, not a guarantee of one output row per document.

A row can contain a real job whose note is NULL: job 101 already does. To detect no match, use a right-side column guaranteed present on every real matching record, such as `j.job_id`. Testing the optional note would confuse “matched job without a note” with “no matched job.”

## 3.1.3.5 Choose which side must survive

Sometimes an operator starts from jobs, including job 104 that has no assigned document. A RIGHT JOIN preserves that right input:

```sql
SELECT d.doc_id, j.job_id
FROM documents AS d
RIGHT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE j.tenant_id = 'acme'
ORDER BY j.job_id;
```

The output pairs are `(1,101)`, `(1,102)`, `(2,103)`, and `(NULL,104)`. The job is real; the document columns are NULL-extended. Filtering the preserved job tenant retains it. Requiring `d.tenant_id = 'acme'` instead would reject that unassigned row because its d fields are NULL.

You can express the same job-preserving result by putting jobs on the left and using LEFT JOIN documents. Choose the orientation that keeps the report's subject clear. INNER and OUTER are optional words in their corresponding join names; LEFT, RIGHT, and FULL specify the preservation behavior.

For a privileged operator's reconciliation report, FULL OUTER JOIN retains unmatched rows from either side:

```sql
SELECT d.tenant_id, d.doc_id, j.tenant_id, j.job_id
FROM documents AS d
FULL OUTER JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
ORDER BY COALESCE(d.tenant_id, j.tenant_id),
         COALESCE(d.doc_id, j.doc_id, -1), COALESCE(j.job_id, -1);
```

There are seven results: four matching pairs across both tenants, unmatched documents acme/5 and other/9, and unmatched job 104. The latter three carry NULLs on their absent side. Job 104 has no assignment, so its presence is not evidence of a broken foreign key. This operator query intentionally spans the fixture's tenants; the customer report below does not expose it.

`COALESCE` returns its first non-NULL argument. Here it supplies ordering values from whichever side exists; -1 orders this fixture's unassigned item before its positive IDs. We keep both tenants in the output to make provenance clear. COALESCE does not repair a missing match, and replacing NULL join keys with arbitrary sentinel values in ON could incorrectly match unrelated unassigned rows.

| Join | Matching pairs | Unmatched left rows | Unmatched right rows |
| --- | --- | --- | --- |
| INNER | keep | discard | discard |
| LEFT | keep | NULL-extend | discard |
| RIGHT | keep | discard | NULL-extend |
| FULL | keep | NULL-extend | NULL-extend |

The table summarizes which inputs survive before any subsequent WHERE filter. It does not say duplicate matches disappear. A FULL join's customer filter also needs care: filtering only d.tenant_id discards job-only rows. Define each input's authorized scope and the report's preservation rule explicitly.

## 3.1.3.6 Keep a right-side condition in the correct stage

The customer next asks: “Show every document and any successful processing jobs.” That means success limits what can match, while every document still survives. Put the success condition in ON:

```sql
SELECT d.doc_id, j.job_id
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
 AND j.state = 'success'
WHERE d.tenant_id = 'acme'
ORDER BY d.doc_id;
```

Acme/1 matches 101, acme/2 has no successful match, and acme/5 has no match. The result is `(1,101)`, `(2,NULL)`, `(5,NULL)`.

Move success into WHERE and the question changes:

```sql
SELECT d.doc_id, j.job_id
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE d.tenant_id = 'acme' AND j.state = 'success'
ORDER BY d.doc_id;
```

Only `(1,101)` survives. WHERE filters the already joined rows. Acme/2 matched failed job 103, so its row fails the success filter. Acme/5's padded NULL state is not true for state = success and also fails. The left join's preservation step does not happen a second time after WHERE removes a row.

A tempting patch is `j.state = 'success' OR j.job_id IS NULL` in WHERE. It keeps acme/5 but still loses acme/2: that document matched a failed job and therefore never received a NULL-extended row. The tested result is `(1,101)`, `(5,NULL)`. Restricting matches in ON is how we preserve a document that has jobs but none of the requested kind.

**Try it:** if acme/1 later has two successful jobs, how many rows does the first query return for it?

**Answer:** two. Moving success into ON fixes preservation, not multiplicity. If the product needs only a yes/no success indicator, an existence test is the more direct question.

## 3.1.3.7 Count jobs without recounting documents

We can now construct one report row per document using the aggregation taught in 3.1.2. Count the non-NULL job identity after a left join, and count successful job identities separately:

```sql
SELECT d.doc_id, d.title,
       COUNT(j.job_id) AS jobs,
       COUNT(j.job_id) FILTER (WHERE j.state = 'success') AS successes
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE d.tenant_id = 'acme'
GROUP BY d.tenant_id, d.doc_id, d.title
ORDER BY d.doc_id;
```

The output is `(1,Guide,2,1)`, `(2,Draft,1,0)`, `(5,Notes,0,0)`. The grouping key is the complete document identity and its displayed title. `COUNT(j.job_id)` ignores the padded NULL for Notes, correctly producing zero. COUNT(*) would count the padded row itself and falsely report one job for Notes.

This report's job counts are valid because each joined row represents at most one job for its document. A document-owned metric behaves differently. SUM(d.tokens) over the same left join returns 240 for acme, although the unjoined known token sum is 120. Guide's 120 appears once with job 101 and again with 102. This row multiplication is often called join fanout.

DISTINCT is not a universal correction. `COUNT(DISTINCT d.doc_id)` happens to recover the document count after restricting to one tenant, but `SUM(DISTINCT d.tokens)` deduplicates numeric values, not document identities. Add another document with 120 tokens and its own job: the correct known total becomes 240, yet SUM(DISTINCT d.tokens) remains 120. Without DISTINCT the joined sum becomes 360 because the original Guide is still repeated.

For document-owned totals, aggregate documents at their own grain. If a combined report needs both job totals and document totals, first reduce job data to one row per document before joining those summaries, or compute the document aggregate separately. We construct reusable subqueries for that repair in 3.1.4. Joining another independent one-to-many table without reducing it could multiply job rows again; GROUP BY after that join would merely aggregate the multiplied input.

## 3.1.3.8 Use two roles for the same document table

The history page also needs a parent title. The parent is another row of documents, so we join that table to itself. This is a self-join: the two aliases identify different roles, not copies of stored records.

```sql
SELECT child.doc_id, child.title, parent.title AS parent_title
FROM documents AS child
LEFT JOIN documents AS parent
  ON parent.tenant_id = child.tenant_id
 AND parent.doc_id = child.parent_id
WHERE child.tenant_id = 'acme'
ORDER BY child.doc_id;
```

For Guide, child.parent_id is NULL, so there is no equality match; the left join keeps Guide with a NULL parent title. For Draft and Notes, child.parent_id is 1, and the full key selects acme/1, whose title is Guide. The result is `(1,Guide,NULL)`, `(2,Draft,Guide)`, `(5,Notes,Guide)`.

```text
child acme/2 -- parent_id 1 --> parent acme/1 Guide
child acme/5 -- parent_id 1 --> parent acme/1 Guide
child acme/1 -- parent_id NULL --> no parent
```

Joining only the numeric parent ID would also match other/1, Private. Aliases make the roles readable; they do not supply tenant isolation automatically. An INNER self-join would omit root documents, which may be correct for a “derived documents only” report but not for this page.

This query follows exactly one parent edge. It does not walk an arbitrary ancestry chain, detect cycles, or enforce an acyclic hierarchy. The reference constraint establishes that a non-NULL parent exists; additional rules would be needed to prohibit self-reference or longer cycles. Recursive queries are a later study in 3.1.4.

## 3.1.3.9 Ask for absence rather than a mismatching job

The operator's next action list asks for documents with no successful job. That includes Draft, which has only a failure, and Notes, which has no jobs at all. Guide must not appear merely because one of its attempts failed.

An anti-join returns left rows for which no right row satisfies a specified relationship. We can express it using the successful-job left join we already understand, then keep its unmatched rows:

```sql
SELECT d.doc_id, d.title
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
 AND j.state = 'success'
WHERE d.tenant_id = 'acme' AND j.job_id IS NULL
ORDER BY d.doc_id;
```

It returns `(2,Draft)` and `(5,Notes)`. The non-NULL job_id makes the absence test reliable. Testing note IS NULL would be wrong because real successful job 101 has no note. Testing state <> success would instead find failures and incorrectly include Guide; “has a failure” is not “has no success.”

An existence predicate states the question directly:

```sql
SELECT d.doc_id, d.title
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND NOT EXISTS (
      SELECT 1 FROM jobs AS j
      WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
        AND j.state = 'success'
  )
ORDER BY d.doc_id;
```

The SELECT inside parentheses is a subquery, a query used inside another statement. It is correlated because it refers to the current outer document alias d. To reason through Draft, substitute tenant acme and document 2 into the inner conditions. No successful matching job exists, so EXISTS is false and NOT EXISTS is true. For Guide, job 101 supplies a match, so NOT EXISTS is false. For Notes, no matching job exists, so it survives.

SELECT 1 simply requests a constant for each qualifying inner row; EXISTS asks whether any row exists, not what that constant contains or how many matches there are. This is a reasoning model, not a requirement to rerun the subquery literally once per document: an optimizer may transform the operation.

Without NOT, EXISTS returns documents that have a match, with each outer document represented once. This is a semi-join. Two jobs for Guide do not duplicate Guide because the outer query selects documents by a truth condition rather than emitting matching pairs. Anti-join and semi-join describe result relationships; these examples do not use literal SEMI JOIN or ANTI JOIN keywords.

There is another plausible absence query whose NULL behavior breaks our fixture:

```sql
SELECT d.doc_id
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND d.doc_id NOT IN (
      SELECT j.doc_id FROM jobs AS j WHERE j.tenant_id = d.tenant_id
  )
ORDER BY d.doc_id;
```

It returns no documents, rather than the expected never-attempted document 5. Acme's returned IDs include 1, 1, 2, and NULL from unassigned job 104. For document 5, “unequal to every returned ID” cannot be established when one comparison is unknown. NOT IN becomes unknown and WHERE excludes it. IDs 1 and 2 have actual matches and are also excluded.

This NOT IN query also asks about any job, not specifically success. For the successful-job absence question, keep the explicit NOT EXISTS relation and status condition. Filtering NULL values out of a NOT IN subquery can repair the particular nullable-right-input problem when the rest of its semantics fit, but it is not a substitute for deciding the correct relationship. [3.1.6](README.md#topic-3-1-6) develops the remaining NULL cases.

## 3.1.3.10 Run the report with enforced fixture relationships

Save `join_lesson.py`. The complete program implements the report and successful-job absence query we just derived. Its fixture includes the same documents and jobs shown above; it requires no earlier Python file and installs no packages.

SQLite needs foreign-key enforcement enabled for each connection, and changing that setting inside an existing transaction has no effect. The setup therefore opens in autocommit mode, enables and reads back the setting, then switches to explicit transaction control before creating/inserting fixture data. This ordering makes the database constraint tests meaningful rather than merely declaring constraints that were not active.

The document primary key contains both tenant and document ID. Nullable parent_id and nullable job doc_id permit roots and unassigned jobs; a non-NULL reference must name a document in the same tenant. The jobs index organizes the tenant/document/state lookup columns, but its existence is not proof of a particular plan or measured speedup. [3.3](README.md#topic-3-3) develops that investigation.

```python file=join_lesson.py
import sqlite3
from contextlib import closing

DOCUMENTS = [
    ("acme", 1, "Guide", 120, None),
    ("acme", 2, "Draft", 0, 1),
    ("acme", 5, "Notes", None, 1),
    ("other", 1, "Private", 900, None),
    ("other", 9, "Secret", 50, 1),
]
JOBS = [
    (101, "acme", 1, "success", None),
    (102, "acme", 1, "failed", "timeout"),
    (103, "acme", 2, "failed", "bad input"),
    (104, "acme", None, "queued", None),
    (201, "other", 1, "success", "private"),
]
REPORT = """
SELECT d.doc_id, d.title,
       COUNT(j.job_id) AS jobs,
       COUNT(j.job_id) FILTER (WHERE j.state = 'success') AS successes
FROM documents AS d
LEFT JOIN jobs AS j
  ON j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
WHERE d.tenant_id = ?
GROUP BY d.tenant_id, d.doc_id, d.title
ORDER BY d.doc_id
"""
NEEDS_SUCCESS = """
SELECT d.doc_id, d.title
FROM documents AS d
WHERE d.tenant_id = ?
  AND NOT EXISTS (
      SELECT 1 FROM jobs AS j
      WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
        AND j.state = 'success'
  )
ORDER BY d.doc_id
"""


def create_fixture():
    connection = sqlite3.connect(":memory:", autocommit=True)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise RuntimeError("foreign-key enforcement unavailable")
        connection.autocommit = False
        connection.execute("""
            CREATE TABLE documents (
                tenant_id TEXT NOT NULL, doc_id INTEGER NOT NULL,
                title TEXT NOT NULL, tokens INTEGER CHECK (tokens >= 0),
                parent_id INTEGER,
                PRIMARY KEY (tenant_id, doc_id),
                FOREIGN KEY (tenant_id, parent_id)
                    REFERENCES documents (tenant_id, doc_id)
            )
        """)
        connection.execute("""
            CREATE TABLE jobs (
                job_id INTEGER NOT NULL PRIMARY KEY,
                tenant_id TEXT NOT NULL, doc_id INTEGER,
                state TEXT NOT NULL CHECK (state IN ('queued', 'success', 'failed')),
                note TEXT,
                FOREIGN KEY (tenant_id, doc_id)
                    REFERENCES documents (tenant_id, doc_id)
            )
        """)
        connection.execute("CREATE INDEX jobs_document_state ON jobs (tenant_id, doc_id, state)")
        connection.executemany("INSERT INTO documents VALUES (?, ?, ?, ?, ?)", DOCUMENTS)
        connection.executemany("INSERT INTO jobs VALUES (?, ?, ?, ?, ?)", JOBS)
        connection.commit()
        return connection
    except BaseException:
        connection.close()
        raise


def document_report(connection, tenant_id):
    if not isinstance(tenant_id, str) or not tenant_id:
        raise ValueError("tenant_id must be a nonempty string")
    return connection.execute(REPORT, (tenant_id,)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        for row in document_report(database, "acme"):
            print(*row, sep=" | ")
        print("needs success:", database.execute(NEEDS_SUCCESS, ("acme",)).fetchall())
```

`document_report` checks the tenant's shape, then binds it as a value to the fixed REPORT statement. A caller still has to authorize that tenant. The `(tenant_id,)` expression is a one-element Python tuple: the comma matters when supplying one parameter. As in 3.1.1, binding prevents caller text from changing SQL instructions; it cannot repair a missing tenant comparison in ON. The demo closes its connection with `closing`; fixture setup has already committed.

Run the complete demo:

```bash
python3.13 join_lesson.py
```

Expected output:

```text
1 | Guide | 2 | 1
2 | Draft | 1 | 0
5 | Notes | 0 | 0
needs success: [(2, 'Draft'), (5, 'Notes')]
```

The query returns all document summaries for the tenant, not a bounded page. A production list needs an explicit paging and response-size policy; limiting raw joined rows would page document/job pairs and could split one document's history. Correct pagination depends on the intended grain, developed further in [3.3.6](README.md#topic-3-3-6).

Reading each document and issuing a separate job query could produce the same logical report, but against a server that introduces repeated database round trips. A join gives the engine one declared relationship to plan. It does not ensure that joining every possible table is cheap: the number of matches can dominate work and response size. We test semantics, not latency, memory, or a specific physical join algorithm. Outer joins also constrain which rewrites preserve unmatched rows; treating all join orders and predicate movements as interchangeable can change the answer.

## 3.1.3.11 Appendix: test both the matches and the missing rows

Save `test_join_lesson.py` beside the program. It runs real SQLite queries against a fresh constrained fixture per test. The small SQL-construction helper only substitutes fixed test-owned join kinds and a constant ON expression; it is not a pattern for incorporating user-provided SQL fragments.

The tests distinguish a matched job with a missing note from a padded row, and a failed attempt from the absence of success. A second equal-token document demonstrates why SUM(DISTINCT value) cannot deduplicate identities. Empty-side tests check the preservation rules directly, and constraint tests verify that enforcement is active. Deleting child documents before roots in an empty-input test respects the parent references; disabling constraints to clear the fixture would weaken that check.

```python file=test_join_lesson.py
import sqlite3
import unittest
from join_lesson import create_fixture, document_report, NEEDS_SUCCESS

ON = "j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id"


class JoinTests(unittest.TestCase):
    def setUp(self):
        self.database = create_fixture()
        self.addCleanup(self.database.close)

    def query(self, sql, values=()):
        return self.database.execute(sql, values).fetchall()

    def pairs(self, kind="LEFT"):
        return self.query(f"""
            SELECT d.doc_id, j.job_id FROM documents AS d
            {kind} JOIN jobs AS j ON {ON}
            WHERE d.tenant_id='acme' ORDER BY d.doc_id, j.job_id
        """)

    def test_cross_pairs_before_match(self):
        rows = self.query("""
            SELECT d.doc_id, j.job_id FROM documents AS d CROSS JOIN jobs AS j
            WHERE d.tenant_id='acme' AND j.tenant_id='acme'
            ORDER BY d.doc_id, j.job_id
        """)
        self.assertEqual(rows, [(d, j) for d in (1, 2, 5) for j in (101, 102, 103, 104)])

    def test_inner_has_one_row_per_match(self):
        self.assertEqual(self.pairs("INNER"), [(1, 101), (1, 102), (2, 103)])

    def test_missing_tenant_match_leaks_job(self):
        rows = self.query("""
            SELECT d.doc_id, j.job_id FROM documents AS d
            JOIN jobs AS j ON j.doc_id=d.doc_id
            WHERE d.tenant_id='acme' ORDER BY d.doc_id, j.job_id
        """)
        self.assertEqual(rows, [(1, 101), (1, 102), (1, 201), (2, 103)])

    def test_left_preserves_unmatched_document(self):
        self.assertEqual(self.pairs(), [(1, 101), (1, 102), (2, 103), (5, None)])

    def test_right_preserves_unassigned_job(self):
        self.assertEqual(self.query(f"""
            SELECT d.doc_id, j.job_id FROM documents AS d
            RIGHT JOIN jobs AS j ON {ON}
            WHERE j.tenant_id='acme' ORDER BY j.job_id
        """), [(1, 101), (1, 102), (2, 103), (None, 104)])

    def test_full_preserves_unmatched_both_sides(self):
        self.assertEqual(self.query(f"""
            SELECT d.tenant_id, d.doc_id, j.tenant_id, j.job_id
            FROM documents AS d FULL OUTER JOIN jobs AS j ON {ON}
            ORDER BY COALESCE(d.tenant_id,j.tenant_id),
                     COALESCE(d.doc_id,j.doc_id,-1), COALESCE(j.job_id,-1)
        """), [(None, None, "acme", 104),
               ("acme", 1, "acme", 101), ("acme", 1, "acme", 102),
               ("acme", 2, "acme", 103), ("acme", 5, None, None),
               ("other", 1, "other", 201), ("other", 9, None, None)])

    def test_on_and_where_have_different_preservation(self):
        self.assertEqual(self.query(f"""
            SELECT d.doc_id, j.job_id FROM documents AS d
            LEFT JOIN jobs AS j ON {ON} AND j.state='success'
            WHERE d.tenant_id='acme' ORDER BY d.doc_id
        """), [(1, 101), (2, None), (5, None)])
        self.assertEqual(self.query(f"""
            SELECT d.doc_id, j.job_id FROM documents AS d
            LEFT JOIN jobs AS j ON {ON}
            WHERE d.tenant_id='acme' AND j.state='success' ORDER BY d.doc_id
        """), [(1, 101)])
        self.assertEqual(self.query(f"""
            SELECT d.doc_id, j.job_id FROM documents AS d
            LEFT JOIN jobs AS j ON {ON}
            WHERE d.tenant_id='acme' AND (j.state='success' OR j.job_id IS NULL)
            ORDER BY d.doc_id
        """), [(1, 101), (5, None)])

    def test_count_matched_key_not_padded_row(self):
        self.assertEqual(document_report(self.database, "acme"),
                         [(1, "Guide", 2, 1), (2, "Draft", 1, 0), (5, "Notes", 0, 0)])
        self.assertEqual(self.query(f"""
            SELECT d.doc_id, COUNT(*) FROM documents AS d
            LEFT JOIN jobs AS j ON {ON} WHERE d.tenant_id='acme'
            GROUP BY d.doc_id ORDER BY d.doc_id
        """), [(1, 2), (2, 1), (5, 1)])

    def test_fanout_doubles_document_sum(self):
        self.assertEqual(self.query(f"""
            SELECT SUM(d.tokens) FROM documents AS d
            LEFT JOIN jobs AS j ON {ON} WHERE d.tenant_id='acme'
        """), [(240,)])
        self.assertEqual(self.query("SELECT SUM(tokens) FROM documents WHERE tenant_id='acme'"),
                         [(120,)])

    def test_distinct_sum_is_not_identity_deduplication(self):
        self.database.execute("INSERT INTO documents VALUES ('acme',6,'Second',120,1)")
        self.database.execute("INSERT INTO jobs VALUES (105,'acme',6,'success',NULL)")
        self.assertEqual(self.query(f"""
            SELECT SUM(d.tokens), SUM(DISTINCT d.tokens) FROM documents AS d
            LEFT JOIN jobs AS j ON {ON} WHERE d.tenant_id='acme'
        """), [(360, 120)])
        self.assertEqual(self.query("SELECT SUM(tokens) FROM documents WHERE tenant_id='acme'"),
                         [(240,)])

    def test_self_join_preserves_roots_and_tenant_identity(self):
        self.assertEqual(self.query("""
            SELECT child.doc_id, parent.title FROM documents AS child
            LEFT JOIN documents AS parent
              ON parent.tenant_id=child.tenant_id AND parent.doc_id=child.parent_id
            WHERE child.tenant_id='acme' ORDER BY child.doc_id
        """), [(1, None), (2, "Guide"), (5, "Guide")])

    def test_anti_join_has_no_success_not_no_failure(self):
        self.assertEqual(self.query(NEEDS_SUCCESS, ("acme",)), [(2, "Draft"), (5, "Notes")])
        self.assertEqual(self.query(f"""
            SELECT d.doc_id FROM documents AS d
            LEFT JOIN jobs AS j ON {ON} AND j.state='success'
            WHERE d.tenant_id='acme' AND j.job_id IS NULL ORDER BY d.doc_id
        """), [(2,), (5,)])
        self.database.execute("INSERT INTO jobs VALUES (105,'acme',2,'success',NULL)")
        self.assertEqual(self.query(NEEDS_SUCCESS, ("acme",)), [(5, "Notes")])

    def test_nullable_note_is_not_a_match_marker(self):
        self.assertEqual(self.query(f"""
            SELECT d.doc_id FROM documents AS d LEFT JOIN jobs AS j ON {ON}
            WHERE d.tenant_id='acme' AND j.note IS NULL ORDER BY d.doc_id
        """), [(1,), (5,)])
        self.assertEqual(self.query(f"""
            SELECT d.doc_id FROM documents AS d LEFT JOIN jobs AS j ON {ON}
            WHERE d.tenant_id='acme' AND j.job_id IS NULL ORDER BY d.doc_id
        """), [(5,)])

    def test_not_in_null_trap(self):
        self.assertEqual(self.query("""
            SELECT d.doc_id FROM documents AS d WHERE d.tenant_id='acme'
            AND d.doc_id NOT IN (SELECT j.doc_id FROM jobs AS j
                                 WHERE j.tenant_id=d.tenant_id)
            ORDER BY d.doc_id
        """), [])

    def test_semi_join_does_not_multiply_documents(self):
        self.assertEqual(self.query("""
            SELECT d.doc_id FROM documents AS d WHERE d.tenant_id='acme'
            AND EXISTS (SELECT 1 FROM jobs AS j
                        WHERE j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id)
            ORDER BY d.doc_id
        """), [(1,), (2,)])

    def test_foreign_keys_enforce_full_identity(self):
        self.assertEqual(self.query("PRAGMA foreign_keys"), [(1,)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute("INSERT INTO jobs VALUES (999,'acme',9,'failed',NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute("INSERT INTO documents VALUES ('acme',1,'Duplicate',1,NULL)")
        self.assertEqual(self.query("PRAGMA foreign_key_check"), [])

    def test_empty_job_side(self):
        self.database.execute("DELETE FROM jobs")
        self.assertEqual(self.pairs("INNER"), [])
        self.assertEqual(self.pairs(), [(1, None), (2, None), (5, None)])
        self.assertEqual(self.query(NEEDS_SUCCESS, ("acme",)),
                         [(1, "Guide"), (2, "Draft"), (5, "Notes")])

    def test_only_unassigned_job_survives_empty_document_side(self):
        self.database.execute("DELETE FROM jobs WHERE doc_id IS NOT NULL")
        self.database.execute("DELETE FROM documents WHERE parent_id IS NOT NULL")
        self.database.execute("DELETE FROM documents")
        for kind, expected in (("INNER", []), ("LEFT", []),
                               ("RIGHT", [(None, 104)]), ("FULL", [(None, 104)])):
            with self.subTest(kind=kind):
                self.assertEqual(self.query(f"""
                    SELECT d.doc_id, j.job_id FROM documents AS d
                    {kind} JOIN jobs AS j ON {ON}
                """), expected)

    def test_bound_tenant_and_invalid_input(self):
        self.assertEqual(document_report(self.database, "acme' OR 1=1 --"), [])
        self.assertEqual(document_report(self.database, "missing"), [])
        for tenant in (None, ""):
            with self.subTest(tenant=tenant):
                with self.assertRaises(ValueError):
                    document_report(self.database, tenant)


if __name__ == "__main__":
    unittest.main()
```

```bash
python3.13 -m unittest -v test_join_lesson
```

Expected result: nineteen passing test methods. Two methods use subTest to report several join kinds or invalid inputs within one discovered method. Tests against SQLite establish the local query behavior, not PostgreSQL execution or database-wide authorization. A schema change that drops a uniqueness guarantee or changes nullable keys requires revisiting both the matching assumptions and these cases.

## 3.1.3.12 Reconstruct the next relationship yourself

First write the query for acme documents that have never had any job, regardless of state. Predict whether Draft belongs in that result.

**Solution:**

```sql
SELECT d.doc_id, d.title
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND NOT EXISTS (
      SELECT 1 FROM jobs AS j
      WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
  )
ORDER BY d.doc_id;
```

Only `(5,Notes)` survives. Draft's failed job still establishes that it has been attempted. Unassigned job 104 does not belong to Notes or any other document, so it does not defeat the absence test. Comparing this with the earlier `(2,Draft), (5,Notes)` result shows why the right-side predicate is part of the business question.

Next ask for acme documents that have at least one job, without duplicating documents that have retried. Return IDs only.

**Solution:**

```sql
SELECT d.doc_id
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND EXISTS (
      SELECT 1 FROM jobs AS j
      WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
  )
ORDER BY d.doc_id;
```

The result is `(1,)`, `(2,)`. Guide's two matches establish the condition but do not produce two outer rows. An inner join followed by a carefully selected DISTINCT can express some such results too, but existence states the intended cardinality directly.

For a deeper variation, suppose a later table records three labels for Guide. A query joins both Guide's two jobs and its three labels on document identity, then computes COUNT(j.job_id). Predict the count. Why would a final GROUP BY document not fix it?

**Solution:** the intermediate result has six job/label combinations for Guide, so COUNT(j.job_id) becomes six. Grouping then counts those six input rows. Reduce each independent child relation to the required document-level summary before combining them, or use an existence predicate when only presence matters. COUNT(DISTINCT job_id) can recover that particular job count, but it does not automatically repair other repeated metrics or response-size costs.

Finally, inspect a parent lookup that returns Private as Draft's parent. Identify the missing information before editing the query.

**Solution:** Draft refers to parent number 1 inside acme. The lookup matched only numeric IDs and also found other/1. Keep the child and parent aliases, add their tenant equality to ON, and retain LEFT JOIN if roots must remain visible. The foreign key already validated the stored reference; the incorrect result arose because the query described a broader relationship.

A join does not attach “the related object” by intuition; it emits the matches your condition permits and preserves unmatched rows only where its type requires. Once you can trace those pairs and count their multiplicity, missing records, tenant leaks, and inflated summaries become consequences you can predict and prevent.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Joined Tables and Table Aliases](https://www.postgresql.org/docs/18/queries-table-expressions.html#QUERIES-JOIN). Supports CROSS/INNER/outer matching, ON/WHERE distinctions, USING/NATURAL, aliases, and self-join reasoning. PostgreSQL semantics were researched against version 18; the runnable experiment uses SQLite.
- PostgreSQL Global Development Group, [PostgreSQL 18: Subquery Expressions](https://www.postgresql.org/docs/18/functions-subquery.html). Supports EXISTS/NOT EXISTS, correlated references, outer-row cardinality of existence tests, and NOT IN's nullable-input behavior. The full subquery lesson follows in 3.1.4.
- SQLite project, [SELECT](https://www.sqlite.org/lang_select.html), [SQLite 3.39.0 release notes, 2022-06-25](https://www.sqlite.org/releaselog/3_39_0.html), and [Foreign Key Support](https://www.sqlite.org/foreignkeys.html). Support tested join behavior, RIGHT/FULL availability, per-connection enforcement, composite references, nullable references, and enabling enforcement outside a transaction. Local engine tested: SQLite 3.45.1.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). Supports connection autocommit control, bound parameters, cursor results, and constraint exceptions used by the experiment. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the three document summaries and successful-job absence list shown. All 19 unittest methods passed. All 14 fenced SQL examples matched their expected rows, including RIGHT and FULL OUTER JOIN. Additional experiments checked USING equivalence, the incomplete parent-key leak, and multiple successful jobs. Checks covered tenant collisions, unmatched rows on both sides, nullable match markers, ON/WHERE differences, count/sum fanout, the NOT IN NULL trap, self-joins, semi/anti-joins, active foreign-key enforcement, and empty inputs. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior was verified through version 18 documentation, not server execution. Production authorization, pagination, concurrent-request consistency, query plans, latency, memory, and response-byte limits were not tested.

Verified on: 2026-12-11
