<a id="topic-3-1-4"></a>

# 3.1.4 Subqueries and CTEs, including recursive CTEs

The dashboard can show every document and count its attempts. Now it needs a combined report: each document's measured tokens, its number of jobs, and the documents derived from a selected original. A direct join repeats Guide's tokens once per attempt, while a single parent lookup stops before reaching a revision's revision.

Both problems require us to build an answer in stages. First compute the right intermediate result; then use it as an input to the next question. We will repair the inflated total, give those stages readable names, and finally let one stage generate the next generation of documents until there is no more work to follow.

**Scope:** [3.1.4](README.md#topic-3-1-4), subqueries and common table expressions, including recursive CTEs: scalar and correlated queries, derived tables, pre-aggregation, statement-local names, materialization qualifications, recursive state, termination, cycle handling, and resource limits. [3.1.5](README.md#topic-3-1-5) introduces window functions; [3.1.7](README.md#topic-3-1-7) develops set operations beyond the UNION syntax needed here. This separate file preserves the study-unit ID and does not establish mastery.

**Prerequisites and setup:** [3.1.2 GROUP BY](QA-3.1.2-group-by-and-having.md#topic-3-1-2) and [3.1.3 Joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), particularly result grain, tenant/document identity, fanout, and parent relationships. Executable examples use CPython 3.13.11 and standard-library sqlite3 with SQLite 3.45.1 on Linux. PostgreSQL version 18 behavior is verified through documentation, not server execution. The final path check uses SQLite's instr function and must be ported explicitly for PostgreSQL.

## 3.1.4.1 Begin with a question inside a question

Keep the tenant-local schema from 3.1.3. Acme has Guide 1, Draft 2, and Notes 5. Add Revision 8, whose parent is Notes 5, and Appendix 11, whose parent is Revision 8. Their token counts are 40 and 20. The other tenant's documents and the five original jobs remain unchanged.

| acme document | tokens | parent | assigned jobs |
| --- | --- | --- | --- |
| 1 Guide | 120 | NULL | 101, 102 |
| 2 Draft | 0 | 1 | 103 |
| 5 Notes | NULL | 1 | none |
| 8 Revision | 40 | 5 | none |
| 11 Appendix | 20 | 8 | none |

Job 104 is still unassigned, and job 201 belongs to other/1. A known total for acme's documents is 120 + 0 + 40 + 20 = 180. Notes remains unmeasured. The complete runnable fixture appears later; these are explicit additions to the previous lesson, not changes to its saved file.

An operator first asks which acme documents exceed acme's average measured token count. We could query the average, bring it into Python, then issue a second query. A subquery lets the database express the dependency inside one statement:

```sql
SELECT doc_id, title
FROM documents
WHERE tenant_id = 'acme'
  AND tokens > (
      SELECT AVG(tokens) FROM documents WHERE tenant_id = 'acme'
  )
ORDER BY doc_id;
```

The inner SELECT computes one value, 45, from four measured counts: 120, 0, 40, and 20. The outer query compares each acme document's count with 45 and returns only `(1, Guide)`. Notes' unknown count does not satisfy the comparison. The inner query's parentheses make its result usable as an expression in the outer predicate.

This is a scalar subquery: a query used where one value is expected. Scalar means a single value, as opposed to a rowset with several rows or columns. In PostgreSQL it must return one column and at most one row; zero rows produce NULL, and multiple rows are an error. An ungrouped AVG returns one aggregate row even when its input is empty, though the aggregate value can itself be NULL.

Do not mistake SQLite's permissiveness for that cardinality check. SQLite uses the first returned row for a scalar subquery that returns several rows. Selecting job_id for Guide without an aggregate or a unique filter would therefore conceal an ambiguous “which job?” question locally while failing on PostgreSQL. Add a real selection rule, not an arbitrary LIMIT that hides the ambiguity.

**Try it:** `SELECT state FROM jobs WHERE job_id = 999` finds no row. What does a surrounding scalar SELECT receive?

**Answer:** NULL. That is different from a scalar COUNT(*) over the same empty input, whose one aggregate row contains zero. Decide whether the expression represents an absent value or a count of observations.

## 3.1.4.2 Let the inner question depend on the current document

The average query's inner SELECT is independent of the outer row. A job count must instead change with the current document. Give the outer table alias d, then refer to its complete identity inside the job query:

```sql
SELECT d.doc_id,
       (SELECT COUNT(*) FROM jobs AS j
        WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id) AS jobs,
       (SELECT MAX(j.job_id) FROM jobs AS j
        WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id) AS highest_job_id
FROM documents AS d
WHERE d.tenant_id = 'acme'
ORDER BY d.doc_id;
```

The result is `(1,2,102)`, `(2,1,103)`, `(5,0,NULL)`, `(8,0,NULL)`, and `(11,0,NULL)`. For Guide, substitute acme and 1 into each inner predicate: jobs 101 and 102 qualify, giving count two and maximum ID 102. For Notes, no assigned job qualifies, so COUNT gives zero and MAX gives NULL. The unassigned job does not compare equal to Notes' ID.

This is correlation: the inner query refers to an outer row's values. Reasoning through one substituted identity explains its meaning; it does not guarantee the engine literally executes a separate query for every row. A planner may transform the query, and its actual plan needs inspection. Missing the tenant comparison would still mix colliding IDs, regardless of where the SELECT is nested.

We call the second value highest_job_id deliberately. A larger ID is not a documented completion-time order in this fixture. Asking for the latest completed attempt would need an explicit timestamp and tie-breaking rule. Different syntax cannot supply missing business information.

EXISTS and NOT EXISTS from 3.1.3 are other ways to consume an inner result: they ask whether a row exists, rather than extract one value. Choose the consumer by the required result shape. We now need multiple columns from one job summary, so a table-shaped intermediate result will be more convenient than repeating several scalar expressions.

## 3.1.4.3 Repair fanout by reducing jobs before joining

From the previous lesson we know the failure: Guide's tokens appear once with job 101 and again with job 102. A raw left join now sums acme's known document tokens to 300, not 180. Neither parentheses around that same raw join nor a new alias changes its grain.

Start with the missing intermediate result itself:

```sql
SELECT tenant_id, doc_id, COUNT(*) AS job_count
FROM jobs
WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
GROUP BY tenant_id, doc_id
ORDER BY tenant_id, doc_id;
```

It returns `(acme,1,2)` and `(acme,2,1)`. Each row represents one complete document identity. Grouping supplies at most one job-summary row per identity; job 104 is excluded because it is unassigned.

Place that SELECT inside FROM's join input and name its result c:

```sql
SELECT d.doc_id, d.tokens, COALESCE(c.job_count, 0) AS jobs
FROM documents AS d
LEFT JOIN (
    SELECT tenant_id, doc_id, COUNT(*) AS job_count
    FROM jobs
    WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
    GROUP BY tenant_id, doc_id
) AS c
  ON c.tenant_id = d.tenant_id AND c.doc_id = d.doc_id
WHERE d.tenant_id = 'acme'
ORDER BY d.doc_id;
```

A FROM subquery is often called a derived table: its rows and named columns become an input to the surrounding query. Unlike the correlated expressions above, this ordinary derived table does not rely on outer alias d; it establishes its input scope internally. Keeping the tenant restriction inside this independent stage makes its population explicit.

Guide now matches the single summary `(acme,1,2)`, so its 120 tokens appear once. Draft matches count one. Notes, Revision, and Appendix have no summary rows, and the left join preserves each. COALESCE, the first-non-NULL function introduced in 3.1.3, converts their absent job count to zero. We do not coalesce document tokens: no jobs establishes a count of zero, but a missing measurement does not establish zero tokens.

The output is `(1,120,2)`, `(2,0,1)`, `(5,NULL,0)`, `(8,40,0)`, `(11,20,0)`. Its known tokens sum to 180 and its assigned jobs sum to three. Pre-aggregation fixes the relationship's multiplicity before the join; GROUP BY added after a raw fanout would aggregate the already repeated tokens.

## 3.1.4.4 Name the stages so their responsibilities remain visible

As the report grows, nested parentheses become difficult to inspect. A common table expression, abbreviated CTE, gives a query result a name that later parts of the same statement can use. WITH introduces the definitions. The names do not create permanent schema objects or survive a later statement.

Our report needs two stages: scoped_docs establishes the chosen tenant's input population, and job_counts reduces jobs that match that population. The latter can refer to the former:

```sql
WITH scoped_docs AS (
    SELECT tenant_id, doc_id, title, tokens
    FROM documents WHERE tenant_id = 'acme'
), job_counts AS (
    SELECT j.tenant_id, j.doc_id, COUNT(*) AS job_count
    FROM jobs AS j
    JOIN scoped_docs AS s
      ON s.tenant_id = j.tenant_id AND s.doc_id = j.doc_id
    GROUP BY j.tenant_id, j.doc_id
)
SELECT d.doc_id, d.title, d.tokens, COALESCE(c.job_count, 0) AS jobs
FROM scoped_docs AS d
LEFT JOIN job_counts AS c
  ON c.tenant_id = d.tenant_id AND c.doc_id = d.doc_id
ORDER BY d.doc_id;
```

Read the comma after scoped_docs as “another named stage,” not another outer query. scoped_docs contains five unique document identities. Joining jobs to that input excludes both job 201 from another tenant and unassigned job 104. job_counts therefore contains only the two grouped identities we traced. The final left join still returns all five scoped documents, including those that contributed no job.

```text
documents -> scoped_docs: five document rows
                    |
                    +--> matching jobs -> job_counts: two rows
                    |                         |
                    +------ LEFT JOIN --------+
                               |
                               v
                   five document-summary rows
```

A CTE is useful here because the stage names express the reader's reasoning. Moving a defective condition into WITH would merely name the defect. The identity uniqueness of scoped_docs and the grouping key of job_counts are what keep the final join at one row per document.

**Try it:** replace job_counts' grouped SELECT with raw job rows. Would the final CTE structure still protect the known-token total?

**Answer:** no. Guide would match twice again. The name and number of stages do not establish the required grain; the grouping operation does.

## 3.1.4.5 Separate readable staging from physical materialization

The named-stage picture is a logical dependency diagram. It does not promise a separate temporary file or an independently executed query for each CTE. Materialization means storing an intermediate result so another operation can read it. Inlining or folding means combining its work into the surrounding query's plan instead.

In PostgreSQL 18, a nonrecursive, side-effect-free SELECT CTE referenced once can be folded into its parent; multiply referenced ones are normally materialized. MATERIALIZED and NOT MATERIALIZED let eligible cases request a different choice, with restrictions described in the documentation. Folding can expose filters to the wider plan; materialization can avoid repeating some work but can also prevent useful filter pushdown, applying a filtering condition earlier in the plan. Neither choice is an unconditional speed improvement.

SQLite has its own planner behavior and materialization hints. Its NOT MATERIALIZED hint does not prohibit the planner from materializing. Do not infer PostgreSQL performance from running the same readable WITH syntax against SQLite. We use no hints in the runnable solution and make no plan or latency claim.

A CTE also is not an application cache: its name belongs to one statement. Another request computes its own result under the database's transaction rules. Data-modifying CTEs have additional semantics and are not interchangeable with these read-only examples. Inspect the production plan and measure before using a hint as a proposed performance repair; [3.3.4](README.md#topic-3-3-4) develops that work.

## 3.1.4.6 Extend one parent edge into several generations

The report is now correct, but the lineage button still uses a single self-join. Guide's direct children are Draft and Notes. Notes has Revision, and Revision has Appendix. Writing another self-join for each level hard-codes the maximum generation into the query text.

A recursive CTE describes a starting result and a rule for generating more rows from rows already reached. The anchor is the nonrecursive starting query; our anchor selects the requested tenant/document. The recursive member finds children of the current rows. A frontier is the newly reached rows whose children remain to be considered.

We need one new operator before the query. UNION ALL combines rowsets and preserves every generated row. UNION combines them while removing duplicate complete rows. We start with UNION ALL to make the generation mechanism visible; termination and repeated identities need separate attention.

On this fixture, whose child edges never return to an earlier document, the basic query is:

```sql
WITH RECURSIVE walk(tenant_id, doc_id, depth) AS (
    SELECT tenant_id, doc_id, 0
    FROM documents WHERE tenant_id = 'acme' AND doc_id = 1
    UNION ALL
    SELECT child.tenant_id, child.doc_id, w.depth + 1
    FROM documents AS child
    JOIN walk AS w
      ON child.tenant_id = w.tenant_id AND child.parent_id = w.doc_id
)
SELECT doc_id, depth FROM walk ORDER BY depth, doc_id;
```

The column list after walk names each state field. tenant_id keeps the scope, doc_id identifies the reached node, and depth records the number of parent-to-child edges from the selected root. The anchor emits `(acme,1,0)`. In the recursive member, w supplies reached documents; child.parent_id = w.doc_id follows an edge downward. Incrementing depth by one records that step.

Trace the changing frontier and accumulated answer:

| Logical round | New doc_id/depth rows | Accumulated IDs |
| --- | --- | --- |
| anchor | 1/0 | 1 |
| first expansion | 2/1, 5/1 | 1, 2, 5 |
| second expansion | 8/2 | 1, 2, 5, 8 |
| third expansion | 11/3 | 1, 2, 5, 8, 11 |
| next expansion | none | unchanged; stop |

Appendix has no child, so no new rows remain to expand. The final result is `(1,0)`, `(2,1)`, `(5,1)`, `(8,2)`, `(11,3)`. PostgreSQL describes working-table iterations; SQLite describes a queue-based evaluation. The frontier rounds are a teaching model for this result, not a claim of identical physical scheduling. The final ORDER BY specifies presentation and does not establish the engine's traversal order.

**Try it:** anchor the same query at Notes 5 instead. What depths should Revision and Appendix receive?

**Answer:** Notes starts at zero, Revision is one edge away, and Appendix is two. Depth belongs to this chosen traversal, not a permanent property stored on each document.

## 3.1.4.7 Expose the cycle that a foreign key cannot prohibit

A valid foreign key proves a referenced parent exists, not that following parents eventually reaches a root. Change Guide's parent to Appendix 11. Every reference still names an existing acme document, but the downward edges now contain 1 -> 5 -> 8 -> 11 -> 1. The unguarded recursive query can keep generating rows.

Replacing UNION ALL with UNION is a tempting fix. It works for some reachability queries whose entire returned state is a stable identity: encountering the same row again adds nothing new. It does not fix our depth-bearing state. `(acme,1,0)` and `(acme,1,4)` are different complete rows, so UNION retains both. Adding an ever-growing path would likewise make a returning node's state different.

We test that observation with a deliberately bounded variant: allow expansion only while the current depth is below five. Root 1 then appears at depths zero and four; its next children reappear at depth five. The depth bound makes the experiment finite while proving that UNION did not deduplicate node identity. We do not run the unguarded query against a cycle.

Our final traversal needs an explicit cycle policy. For a lineage tree, we will refuse to revisit a document already present on the current path. We will also require a caller-selected maximum depth. The path rule handles repeated ancestors; the depth rule limits how far this request intends to follow valid edges.

Those rules have different meanings. Hitting a depth boundary can omit legitimate descendants. Skipping a repeated ancestor avoids looping but does not report a cycle as a data-validation error. The returned list is a bounded neighborhood, not a proof that the database is acyclic or the whole subtree was returned.

## 3.1.4.8 Make the recursive state remember its path

For integer document IDs, encode the visited path using slash-delimited IDs. The anchor's path is `/1/`; appending Notes produces `/1/5/`; appending Revision produces `/1/5/8/`. The double bars `||` concatenate SQL strings, and CAST(doc_id AS TEXT) explicitly produces the decimal text representation.

Before adding Appendix, search for `/11/` inside `/1/5/8/`. It is absent, so we may append it. Before revisiting Guide from Appendix, search for `/1/` inside `/1/5/8/11/`. It is present, so that candidate is rejected. Delimiters matter: searching for the bare character 1 would confuse ID 1 with ID 11.

SQLite's instr(text, fragment) returns the fragment's starting position or zero when absent. Therefore `instr(w.path, '/' || CAST(child.doc_id AS TEXT) || '/') = 0` is our no-revisit test. The ID format contains no slash. The tenant remains fixed at every recursive join, so this path can use the numeric ID within that tenant; a traversal allowed to cross tenants would need complete identities in its visited state.

Here is the guarded query with a depth limit of eight:

```sql
WITH RECURSIVE walk(tenant_id, doc_id, depth, path) AS (
    SELECT tenant_id, doc_id, 0, '/' || CAST(doc_id AS TEXT) || '/'
    FROM documents WHERE tenant_id = 'acme' AND doc_id = 1
    UNION ALL
    SELECT child.tenant_id, child.doc_id, w.depth + 1,
           w.path || CAST(child.doc_id AS TEXT) || '/'
    FROM documents AS child
    JOIN walk AS w
      ON child.tenant_id = w.tenant_id AND child.parent_id = w.doc_id
    WHERE w.depth < 8
      AND instr(w.path, '/' || CAST(child.doc_id AS TEXT) || '/') = 0
)
SELECT doc_id, depth, path FROM walk ORDER BY depth, doc_id;
```

The depth test inspects the current row before adding a child. A row at depth seven can produce depth-eight children; a row already at eight cannot expand. The anchor is included even at a requested maximum depth of zero. A missing anchor produces no traversal rows at all.

For this fixture the returned paths end at `/1/5/8/11/`. Closing the cycle by changing Guide's parent does not add Guide a second time. A self-parent edge is rejected for the same reason. Our tests exercise both mutations with enforced foreign keys.

This path representation is a SQLite teaching implementation, not portable SQL merely because WITH RECURSIVE looks similar. PostgreSQL offers its own path operations and a documented CYCLE clause that can track and mark cycles. Port and test the cycle policy explicitly, including whether repeated nodes should be skipped or reported.

A graph is a collection of records connected by relationships. A general graph can reach the same document along several different noncyclic paths. A per-path guard allows those separate arrivals; it is not a global visited set. Our schema gives each document at most one parent, so the same issue does not arise on an ordinary rooted tree here. Changing the relationship to many parents would require deciding whether the answer represents nodes, paths, or both before choosing deduplication.

## 3.1.4.9 Run the staged report and bounded traversal

Save `cte_lesson.py`. The module repeats the constrained tenant-local fixture from 3.1.3 and adds the two descendants described above. It enables and checks foreign-key enforcement outside a transaction before entering explicit transaction control. The job lookup index is retained, and a parent lookup index covers tenant_id/parent_id for finding children. These indexes are access structures, not evidence of a particular plan or benchmark.

REPORT is the named-stage query we derived, with one bound tenant value. WALK binds tenant, root ID, and maximum depth. The small validate_tenant helper keeps both call paths' input-shape check consistent; authorization still belongs to the caller. The traversal validates a positive signed-64-bit root ID suitable for this SQLite binding and an integer depth from zero through 100, excluding booleans.

```python file=cte_lesson.py
import sqlite3
from contextlib import closing

DOCUMENTS = [
    ("acme", 1, "Guide", 120, None),
    ("acme", 2, "Draft", 0, 1),
    ("acme", 5, "Notes", None, 1),
    ("acme", 8, "Revision", 40, 5),
    ("acme", 11, "Appendix", 20, 8),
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
WITH scoped_docs AS (
    SELECT tenant_id, doc_id, title, tokens
    FROM documents WHERE tenant_id = ?
), job_counts AS (
    SELECT j.tenant_id, j.doc_id, COUNT(*) AS job_count
    FROM jobs AS j
    JOIN scoped_docs AS s
      ON s.tenant_id = j.tenant_id AND s.doc_id = j.doc_id
    GROUP BY j.tenant_id, j.doc_id
)
SELECT d.doc_id, d.title, d.tokens, COALESCE(c.job_count, 0) AS jobs
FROM scoped_docs AS d
LEFT JOIN job_counts AS c
  ON c.tenant_id = d.tenant_id AND c.doc_id = d.doc_id
ORDER BY d.doc_id
"""
WALK = """
WITH RECURSIVE walk(tenant_id, doc_id, depth, path) AS (
    SELECT tenant_id, doc_id, 0, '/' || CAST(doc_id AS TEXT) || '/'
    FROM documents WHERE tenant_id = ? AND doc_id = ?
    UNION ALL
    SELECT child.tenant_id, child.doc_id, w.depth + 1,
           w.path || CAST(child.doc_id AS TEXT) || '/'
    FROM documents AS child
    JOIN walk AS w
      ON child.tenant_id = w.tenant_id AND child.parent_id = w.doc_id
    WHERE w.depth < ?
      AND instr(w.path, '/' || CAST(child.doc_id AS TEXT) || '/') = 0
)
SELECT doc_id, depth, path FROM walk ORDER BY depth, doc_id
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
        connection.execute("CREATE INDEX documents_parent ON documents (tenant_id, parent_id)")
        connection.executemany("INSERT INTO documents VALUES (?, ?, ?, ?, ?)", DOCUMENTS)
        connection.executemany("INSERT INTO jobs VALUES (?, ?, ?, ?, ?)", JOBS)
        connection.commit()
        return connection
    except BaseException:
        connection.close()
        raise


def validate_tenant(tenant_id):
    if not isinstance(tenant_id, str) or not tenant_id:
        raise ValueError("tenant_id must be a nonempty string")


def document_report(connection, tenant_id):
    validate_tenant(tenant_id)
    return connection.execute(REPORT, (tenant_id,)).fetchall()


def descendants(connection, tenant_id, root_id, *, max_depth=8):
    validate_tenant(tenant_id)
    if type(root_id) is not int or not 1 <= root_id <= 2**63 - 1:
        raise ValueError("root_id must be a positive signed-64-bit integer")
    if type(max_depth) is not int or not 0 <= max_depth <= 100:
        raise ValueError("max_depth must be an integer from 0 through 100")
    return connection.execute(WALK, (tenant_id, root_id, max_depth)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        print("report:", document_report(database, "acme"))
        print("walk:", descendants(database, "acme", 1))
```

The helper validates shape and numeric range, not access rights. The caller must authorize the tenant and requested root. In the recursive member, matching tenant_id at every edge keeps the initial scope through all generations; checking only the anchor would not prevent a poorly specified recursive join from crossing tenant boundaries.

Run the self-contained module:

```bash
python3.13 cte_lesson.py
```

The demo prints the report and walk. Broken across lines here for readability, its two result lists are:

```text
report:
(1, Guide, 120, 2)
(2, Draft, 0, 1)
(5, Notes, NULL, 0)
(8, Revision, 40, 0)
(11, Appendix, 20, 0)

walk:
(1, 0, /1/)
(2, 1, /1/2/)
(5, 1, /1/5/)
(8, 2, /1/5/8/)
(11, 3, /1/5/8/11/)
```

The actual Python output uses quoted strings and None for SQL NULL. The formatted lists above describe its values, not literal stdout. `fetchall()` gathers all returned rows and `closing` releases the connection when the demo ends; setup has already committed.

A maximum depth does not bound the number of descendants, response bytes, or elapsed time. A shallow hierarchy can have millions of children. Path text also grows with depth, and membership checks scan that text. This is an explanatory local implementation, not a hard resource budget. Production traversal needs a tested row/work policy, response policy, database cancellation/deadline mechanism, and appropriate lookup access paths for its workload. These mechanisms can involve trade-offs about partial versus complete answers.

Do not rely on an outer LIMIT to make an accidentally nonterminating recursive query safe. An outer sort or join may need the recursive result before it can return any row. Keep termination in the recursive logic. Our tests never run the unguarded query after introducing a cycle, and they do not claim a hard execution-time bound.

## 3.1.4.10 Appendix: verify each intermediate result and traversal boundary

Save `test_cte_lesson.py` beside the program. The report tests verify both document uniqueness and the total recovered from its rows. The recursive tests verify exact depths and paths, tenant isolation, missing/interior/leaf roots, depth-zero behavior, and two cycle shapes. Mutations keep foreign keys enabled, demonstrating that a valid reference graph can still contain a cycle.

One bounded test substitutes UNION into a depth-bearing recursive query, closes a cycle, and proves the root survives as two distinct rows at depths zero and four. The delimiter test also distinguishes 1 from 11, so a guard that merely searched for decimal substrings would fail. No sleep, remote dependency, or benchmark threshold supplies the correctness evidence.

```python file=test_cte_lesson.py
import unittest
from cte_lesson import create_fixture, document_report, descendants, WALK

EXPECTED_WALK = [(1, 0, '/1/'), (2, 1, '/1/2/'), (5, 1, '/1/5/'),
                 (8, 2, '/1/5/8/'), (11, 3, '/1/5/8/11/')]


class CTETests(unittest.TestCase):
    def setUp(self):
        self.database = create_fixture()
        self.addCleanup(self.database.close)

    def query(self, sql, values=()):
        return self.database.execute(sql, values).fetchall()

    def test_preaggregation_restores_document_grain(self):
        report = document_report(self.database, 'acme')
        self.assertEqual(report, [(1,'Guide',120,2), (2,'Draft',0,1),
                                  (5,'Notes',None,0), (8,'Revision',40,0),
                                  (11,'Appendix',20,0)])
        self.assertEqual(sum(r[2] for r in report if r[2] is not None), 180)
        self.assertEqual(sum(r[3] for r in report), 3)
        self.assertEqual(self.query('''
            SELECT SUM(d.tokens) FROM documents AS d LEFT JOIN jobs AS j
              ON j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id
            WHERE d.tenant_id='acme'
        '''), [(300,)])

    def test_scoped_cte_separates_colliding_ids(self):
        self.assertEqual(document_report(self.database, 'other'),
                         [(1,'Private',900,1), (9,'Secret',50,0)])

    def test_missing_tenant_and_bound_input(self):
        for tenant in ('missing', "acme' OR 1=1 --"):
            with self.subTest(tenant=tenant):
                self.assertEqual(document_report(self.database, tenant), [])
                self.assertEqual(descendants(self.database, tenant, 1), [])

    def test_scalar_count_and_max_have_different_empty_results(self):
        self.assertEqual(self.query('''
            SELECT d.doc_id,
                   (SELECT COUNT(*) FROM jobs AS j WHERE j.tenant_id=d.tenant_id
                    AND j.doc_id=d.doc_id),
                   (SELECT MAX(job_id) FROM jobs AS j WHERE j.tenant_id=d.tenant_id
                    AND j.doc_id=d.doc_id)
            FROM documents AS d WHERE d.tenant_id='acme' ORDER BY d.doc_id
        '''), [(1,2,102), (2,1,103), (5,0,None), (8,0,None), (11,0,None)])

    def test_scalar_absent_row_yields_null(self):
        self.assertEqual(self.query('SELECT (SELECT state FROM jobs WHERE job_id=999)'),
                         [(None,)])

    def test_above_tenant_mean_subquery(self):
        self.assertEqual(self.query('''
            SELECT doc_id FROM documents WHERE tenant_id='acme' AND tokens >
              (SELECT AVG(tokens) FROM documents WHERE tenant_id='acme')
            ORDER BY doc_id
        '''), [(1,)])

    def test_full_depth_and_paths(self):
        self.assertEqual(descendants(self.database, 'acme', 1), EXPECTED_WALK)

    def test_depth_is_a_semantic_cutoff(self):
        self.assertEqual(descendants(self.database, 'acme', 1, max_depth=0), EXPECTED_WALK[:1])
        self.assertEqual(descendants(self.database, 'acme', 1, max_depth=1), EXPECTED_WALK[:3])
        self.assertEqual(descendants(self.database, 'acme', 1, max_depth=2), EXPECTED_WALK[:4])

    def test_leaf_missing_and_interior_roots(self):
        self.assertEqual(descendants(self.database, 'acme', 11), [(11,0,'/11/')])
        self.assertEqual(descendants(self.database, 'acme', 999), [])
        self.assertEqual(descendants(self.database, 'acme', 5),
                         [(5,0,'/5/'), (8,1,'/5/8/'), (11,2,'/5/8/11/')])

    def test_recursive_tenant_boundary(self):
        self.assertEqual(descendants(self.database, 'other', 1),
                         [(1,0,'/1/'), (9,1,'/1/9/')])

    def test_path_guard_stops_return_to_ancestor(self):
        self.database.execute("UPDATE documents SET parent_id=11 WHERE tenant_id='acme' AND doc_id=1")
        self.assertEqual(descendants(self.database, 'acme', 1, max_depth=20), EXPECTED_WALK)
        self.assertEqual(self.query('PRAGMA foreign_key_check'), [])

    def test_path_guard_stops_self_loop(self):
        self.database.execute("UPDATE documents SET parent_id=5 WHERE tenant_id='acme' AND doc_id=5")
        self.assertEqual(descendants(self.database, 'acme', 5),
                         [(5,0,'/5/'), (8,1,'/5/8/'), (11,2,'/5/8/11/')])

    def test_union_does_not_remove_changed_depth_rows(self):
        self.database.execute("UPDATE documents SET parent_id=11 WHERE tenant_id='acme' AND doc_id=1")
        rows = self.query('''
            WITH RECURSIVE walk(tenant_id,doc_id,depth) AS (
                SELECT tenant_id,doc_id,0 FROM documents WHERE tenant_id='acme' AND doc_id=1
                UNION
                SELECT child.tenant_id,child.doc_id,w.depth+1 FROM documents AS child
                JOIN walk AS w ON child.tenant_id=w.tenant_id AND child.parent_id=w.doc_id
                WHERE w.depth < 5
            ) SELECT doc_id,depth FROM walk ORDER BY depth,doc_id
        ''')
        self.assertIn((1,0), rows)
        self.assertIn((1,4), rows)
        self.assertEqual(len(rows), 8)

    def test_delimiters_distinguish_one_and_eleven(self):
        self.assertIn((11,3,'/1/5/8/11/'), descendants(self.database, 'acme', 1))
        self.assertEqual(self.query("SELECT instr('/11/', '/1/'), instr('/1/', '/11/')"), [(0,0)])

    def test_empty_jobs_leave_documents_once(self):
        self.database.execute('DELETE FROM jobs')
        report = document_report(self.database, 'acme')
        self.assertEqual([r[0] for r in report], [1,2,5,8,11])
        self.assertEqual([r[3] for r in report], [0,0,0,0,0])

    def test_empty_database(self):
        self.database.execute('DELETE FROM jobs')
        self.database.execute('UPDATE documents SET parent_id=NULL')
        self.database.execute('DELETE FROM documents')
        self.assertEqual(document_report(self.database, 'acme'), [])
        self.assertEqual(descendants(self.database, 'acme', 1), [])

    def test_invalid_traversal_inputs(self):
        for options in ({'root_id':True}, {'root_id':0}, {'root_id':2**63},
                        {'max_depth':True}, {'max_depth':-1}, {'max_depth':101},
                        {'tenant_id':''}, {'tenant_id':None}):
            with self.subTest(options=options):
                arguments = {'tenant_id':'acme', 'root_id':1, **options}
                with self.assertRaises(ValueError):
                    descendants(self.database, **arguments)


if __name__ == '__main__':
    unittest.main()
```

```bash
python3.13 -m unittest -v test_cte_lesson
```

Expected result: seventeen passing test methods. Two methods use subTest: missing/bound tenant inputs, and eight invalid traversal variations. The suite proves these concrete SQLite behaviors; PostgreSQL's scalar-cardinality error, planner choices, and CYCLE syntax remain documented rather than server-tested here.

## 3.1.4.11 Reconstruct the next staged query yourself

First ask for documents with at least two assigned jobs, while keeping each document once. Use the job-count CTE rather than returning matching attempts directly.

**Solution:**

```sql
WITH job_counts AS (
    SELECT tenant_id, doc_id, COUNT(*) AS jobs
    FROM jobs
    WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
    GROUP BY tenant_id, doc_id
)
SELECT d.doc_id, d.title, c.jobs
FROM documents AS d
JOIN job_counts AS c
  ON c.tenant_id = d.tenant_id AND c.doc_id = d.doc_id
WHERE d.tenant_id = 'acme' AND c.jobs >= 2
ORDER BY d.doc_id;
```

Only `(1,Guide,2)` qualifies. The inner query makes job count a named input column for the outer query, so the outer WHERE can filter it. That is why this WHERE is valid although COUNT(*) in the same query level's WHERE was invalid in 3.1.2. An inner join is appropriate here because documents without a count cannot meet the threshold.

Next predict `descendants(database, 'acme', 1, max_depth=1)`. Should Appendix appear? Does its absence prove there is no deeper descendant?

**Solution:** the result is Guide at depth zero and Draft/Notes at depth one. Revision and Appendix are deeper and are omitted. The result cannot establish that no deeper documents exist. Return or compute an explicit completeness indicator if a product needs that distinction; our bounded-neighborhood function does not provide one.

For a third exercise, remove the delimiter slashes from the path check, then start at a root whose ID is 11 and whose child's ID is 1. What breaks before any actual cycle exists?

**Solution:** the string 11 contains the string 1. A substring-only guard can falsely classify the child as already visited and drop a legitimate edge. Retain an unambiguous encoding or use an engine-supported structured visited representation. A string guard is only as correct as its identity encoding.

Finally, replace the final report's left join with an inner join. Predict the output and explain whether the change repairs or breaks the dashboard.

**Solution:** only Guide and Draft remain because only they have job_counts rows. Notes, Revision, and Appendix vanish. The inner join does not inflate their tokens, but it violates the requirement to include every document. Fixing grain and preserving absence are independent decisions; a CTE does not choose either on the reader's behalf.

A nested or named query is useful when its intermediate result has a clear meaning and the next stage depends on that meaning. Recursion extends the same discipline to evolving state: know what each generated row represents, what it remembers, and which condition lets the process stop.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: WITH Queries](https://www.postgresql.org/docs/18/queries-with.html). Supports statement-local CTEs, recursive working-table evaluation, full-row UNION deduplication, cycle tracking, CYCLE, materialization qualifications, and the outer-LIMIT caveat. PostgreSQL behavior was researched against version 18, not server-executed.
- PostgreSQL Global Development Group, [PostgreSQL 18: Scalar Subqueries](https://www.postgresql.org/docs/18/sql-expressions.html#SQL-SYNTAX-SCALAR-SUBQUERIES). Supports scalar shape, zero-row NULL, multiple-row errors, and outer references in scalar expressions. SQLite's differing first-row behavior is not treated as PostgreSQL evidence.
- SQLite project, [WITH](https://www.sqlite.org/lang_with.html), [Subquery Expressions](https://www.sqlite.org/lang_expr.html#subq), and [instr](https://www.sqlite.org/lang_corefunc.html#instr). Support SQLite's recursive queue model, CTE hints, scalar/correlated query behavior, string concatenation/casting, and the final path guard. Local engine tested: SQLite 3.45.1; no newer optional function is required.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html), and SQLite project, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html). Support connection/parameter handling and the enforced composite-reference fixture, including enabling foreign keys outside a transaction. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the report and traversal values described above. All 17 unittest methods passed, including eight invalid traversal subcases within one method. All 8 fenced SQL examples matched their expected rows. Additional experiments checked empty scalar versus COUNT results, SQLite's first-row scalar behavior, and the valid 11-to-1 delimiter counterexample. Tests covered pre-aggregation totals, tenant-colliding identities, bound inputs, missing/leaf/interior roots, depth boundaries, a longer cycle, a self-loop, depth-bearing UNION revisits, and empty inputs with enforced foreign keys. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL scalar errors, plans/materialization, and CYCLE syntax were verified through version 18 documentation, not server execution. The SQLite traversal is not a tested PostgreSQL port. Production authorization, complete-subtree reporting, large/wide graphs, hard work/time/byte limits, query plans, and concurrent-request consistency were not tested.

Verified on: 2026-12-11
