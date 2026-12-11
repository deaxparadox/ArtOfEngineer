<a id="topic-3-1-7"></a>

# 3.1.7 Set operations

The document service has two ways to find candidates for a request: a word-based search and a meaning-based search. Guide appears twice in the first list and once in the second. Should the merged result contain Guide once, twice, or three times? The right answer depends on whether the next stage needs documents, source evidence, or individual hit occurrences.

A join would associate matching records, but this request begins with two already shaped result lists. We need to combine, compare, or subtract their rows. The SQL operators are short; deciding what a row means is the real design work.

**Scope:** [3.1.7 Set operations](README.md#topic-3-1-7): UNION/UNION ALL, INTERSECT, EXCEPT, duplicate multiplicity, compatible projections, complete-row identity, NULL behavior, ordering/limits, dialect precedence, and safe staged composition. This separate file preserves the study-unit ID and does not mark mastery. Keys and constraints begin in [3.2.1](README.md#topic-3-2-1).

**Prerequisites and setup:** [3.1.3 Joins and anti-joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), [3.1.4 CTEs](QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4), and [3.1.6 NULL semantics](QA-3.1.6-null-semantics.md#topic-3-1-6). Runnable examples use CPython 3.13.11, standard-library sqlite3, and SQLite 3.45.1 on Linux. PostgreSQL behavior is researched against version 18 documentation, not server-executed. No search engine, model, or external service is called; the hits below are supplied hypothetical fixtures.

## 3.1.7.1 Decide whether the input records are documents or hits

Keep the constrained tenant-local document/job schema from 3.1.6. Add lexical_hits for word-based matches and semantic_hits for meaning-based matches. A hit is one source's returned occurrence of a candidate document; a document may have several hits. The source names describe the scenario, not an implemented retrieval algorithm.

For acme the new inputs are:

| source | hit_id | doc_id | source-local score |
| --- | --- | --- | --- |
| lexical | 101 | 1 | 90.0 |
| lexical | 102 | 1 | 80.0 |
| lexical | 103 | 2 | 50.0 |
| lexical | 104 | 5 | NULL |
| semantic | 201 | 1 | 0.95 |
| semantic | 202 | 5 | 0.8 |
| semantic | 203 | 8 | 0.7 |
| semantic | 204 | 8 | 0.65 |
| semantic | 205 | 11 | NULL |

Each source also has an other-tenant hit: lexical finds other/1, and semantic finds other/9. Full identities remain `(tenant_id, doc_id)`. Scores belong to each source's illustrative scale and are not assumed comparable across sources. A NULL score is an absent score, not an absent hit.

After projecting just acme's document IDs, the left list is `[1,1,2,5]` and the right list is `[1,5,8,8,11]`. These are row occurrences, so repeated numbers are still present. In SQL, a result can be a multiset, also called a bag: the number of copies matters. A mathematical set retains only membership, not repeated copies.

A join matches pairs and can attach values from each side to the result. A set operation instead combines two compatible result rowsets. Their output columns must align before deciding which rows are the same.

## 3.1.7.2 Preserve all hits before choosing what to deduplicate

Start with the simplest combination: keep every occurrence from both sources.

```sql
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
UNION ALL
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

The output is `[1,1,1,2,5,5,8,8,11]`: four left occurrences plus five right occurrences. Guide contributes two plus one, Notes contributes one plus one, and Revision contributes zero plus two. ALL tells the compound query not to remove copies.

The final ORDER BY requests the displayed numeric order. UNION ALL itself does not promise to return the left branch first or preserve a branch's order. If an audit trail needs a source identifier and a local ordering field, project those fields and request a final order deliberately.

Now remove ALL:

```sql
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
UNION
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

UNION removes duplicate complete output rows, including repeats that occurred entirely within one branch. Guide survives once despite appearing three times, and Revision survives once despite both occurrences coming from the right branch. The result is `[1,2,5,8,11]`.

```text
left IDs:   1 1 2 5
right IDs:  1 5 8 8 11
              |
              +--> UNION ALL -> nine row occurrences
              |
              +--> UNION     -> five distinct ID rows
```

If the next stage fetches one document per ID, the distinct result may be appropriate. If it counts evidence occurrences, replacing UNION ALL with UNION would destroy meaningful multiplicity. Conversely, preserving occurrences can cause downstream processing to repeat work if that stage assumes unique document identities.

**Try it:** the right source returns no hits. Does UNION still remove Guide's duplicate from the left source?

**Answer:** yes. UNION's result contains distinct complete rows across its inputs, even when one input is empty. UNION ALL instead preserves `[1,1,2,5]`.

## 3.1.7.3 Compare membership and subtract in the intended direction

The operator asks which documents both sources found. INTERSECT keeps distinct rows present in both inputs:

```sql
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
INTERSECT
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

The result is `[1,5]`. Guide's two lexical occurrences do not produce two intersection rows; the default operator reports membership. Revision is absent from lexical, so its two semantic occurrences contribute nothing.

For a coverage investigation, the next question is which lexical candidates the semantic source missed:

```sql
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
EXCEPT
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

Only `[2]` remains. EXCEPT is directional: it keeps distinct left rows absent from the right. Reverse the two SELECT statements and the result becomes `[8,11]`. UNION and INTERSECT have symmetric membership, while subtraction depends on which list represents the population being inspected.

| Operation | Retains | Acme result |
| --- | --- | --- |
| UNION ALL | every row occurrence from both | 1,1,1,2,5,5,8,8,11 |
| UNION | distinct membership in either | 1,2,5,8,11 |
| INTERSECT | distinct membership in both | 1,5 |
| left EXCEPT right | distinct left-only membership | 2 |

This is a comparison of output rows, not an assessment of retrieval quality. A shared ID is agreement in these fixture lists; it does not prove the document is relevant. A left-only result is a coverage difference, not automatically a defect.

## 3.1.7.4 Keep multiplicity separate from membership

PostgreSQL also supports INTERSECT ALL and EXCEPT ALL. SQLite 3.45.1 does not; its compound syntax supports UNION ALL but not those two ALL variants. The executable suite checks SQLite's rejection rather than pretending it implements PostgreSQL's operations.

To understand the PostgreSQL variants, let m be the number of copies of one complete row on the left and n its number on the right. UNION ALL returns m+n copies. INTERSECT ALL pairs available copies and returns the smaller of m and n. EXCEPT ALL removes n left copies if available and returns the positive remainder, or zero if nothing remains.

| doc_id | left m | right n | UNION ALL | INTERSECT ALL | left EXCEPT ALL right |
| --- | --- | --- | --- | --- | --- |
| 1 | 2 | 1 | 3 | 1 | 1 |
| 2 | 1 | 0 | 1 | 0 | 1 |
| 5 | 1 | 1 | 2 | 1 | 0 |
| 8 | 0 | 2 | 2 | 0 | 0 |
| 11 | 0 | 1 | 1 | 0 | 0 |

The ordinary lexical EXCEPT semantic result omitted Guide completely because it existed on the right. EXCEPT ALL would retain one Guide occurrence because only one of its two left copies was subtracted. A NOT EXISTS anti-join also removes all occurrences of a matching left row; it does not perform this occurrence-by-occurrence subtraction.

These multiplicity formulas are documented PostgreSQL behavior, not PostgreSQL execution evidence from our local suite. If a workflow needs reconciliation of repeated events rather than distinct identities, choose a backend-supported implementation and test that exact count policy. Do not silently substitute a set difference.

## 3.1.7.5 Choose the complete row that defines identity

Our UNION projected only doc_id, after restricting every branch to one tenant. That made one output row mean one document identity within the chosen tenant. Add a source column and the deduplication question changes:

```sql
SELECT doc_id, 'lexical' AS source
FROM lexical_hits WHERE tenant_id = 'acme'
UNION
SELECT doc_id, 'semantic' AS source
FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY doc_id, source;
```

Guide now survives twice: `(1,lexical)` and `(1,semantic)` are different complete rows. Its two lexical occurrences still collapse because both project the same tuple. The result has seven rows representing document/source pairs. An all-hit audit needs UNION ALL with the appropriate hit identity as well, because this query has already discarded within-source multiplicity.

Adding score changes identity again. Projecting `(doc_id,score)` retains three Guide rows, with scores 90.0, 80.0, and 0.95; all nine acme rows in this fixture are now distinct tuples. UNION does not understand that those different tuples refer to one document. A source tag, rank, timestamp, or diagnostic field can prevent the duplicate removal a developer expected.

For an authorized cross-tenant report, include tenant_id alongside doc_id. Projecting numeric ID alone would merge acme/1 with other/1. For the customer function, every source branch must be scoped to the authorized tenant: scoping lexical only would let semantic's other/9 enter the result. A set operator supplies no access boundary of its own.

**Try it:** the product needs unique documents plus all source evidence. Can one UNION of all evidence columns provide both without another stage?

**Answer:** not by deduplicating on document identity. Keep occurrences with UNION ALL, then deliberately group, rank, or collect evidence by complete document key. The grouping or ranking rule must state what happens to scores and repeated source hits. Source-local scores cannot be fused merely by stacking their numeric values.

## 3.1.7.6 Align the columns before combining them

Both branches must return the same number of columns. Corresponding positions represent the same logical fields, and PostgreSQL requires compatible types in those positions. Aliases do not match columns by name: SELECT tenant_id,doc_id on one side and SELECT doc_id,tenant_id on the other swaps their meanings even if a permissive engine accepts the values.

Name the output from the leftmost SELECT clearly, then keep later projections in that same order. The runnable function returns one integer column in both branches. A fixture that mixes integers and text in SQLite is not proof that PostgreSQL will accept or compare those values the same way. PostgreSQL resolves a result type for each corresponding column according to its documented rules.

When an absent value needs a specific type, cast it explicitly:

```sql
SELECT CAST(NULL AS INTEGER) AS doc_id
UNION
SELECT 1
ORDER BY doc_id NULLS LAST;
```

The result is 1 followed by NULL. CAST supplies the intended column type for PostgreSQL's resolution and documents its role for the reader. It does not convert NULL into a known number. Longer chains of untyped NULLs and later typed values can have type-resolution consequences; test the actual query shape rather than relying on a small SQLite example.

UNION ALL also requires compatible output shape. It avoids duplicate elimination, not schema alignment. SELECT * is particularly fragile here because a column added to one input can change either its column count or positional meaning. Prefer explicit projections at a merge boundary.

## 3.1.7.7 Compare NULLs under set semantics

From 3.1.6, ordinary `NULL = NULL` is unknown. Set-operation duplicate comparison treats repeated NULL output values as not distinct for the operations shown here. Use a small independent rowset to make that difference visible:

```sql
WITH a(value) AS (VALUES (NULL), (NULL), (1)),
     b(value) AS (VALUES (NULL), (2))
SELECT value FROM a
INTERSECT
SELECT value FROM b
ORDER BY value NULLS LAST;
```

The result is one NULL row. Both inputs contain that absent value for the purpose of set membership, and the ordinary INTERSECT removes repeated result copies. UNION on these inputs produces 1, 2, and one NULL; UNION ALL preserves all three NULL occurrences as well as 1 and 2. A EXCEPT B retains just 1.

This is why rewriting EXCEPT as an anti-join requires two decisions. A NOT EXISTS test using ordinary equality would fail to match the NULLs and could leave them on the left. To reproduce set difference for nullable scalar values, use a NULL-aware match such as IS NOT DISTINCT FROM and remove duplicate left output rows deliberately. On our non-NULL, one-tenant document IDs those NULL complications are absent, but duplicate-left behavior still matters.

Likewise, NOT IN with a nullable right input is not a safe general replacement for EXCEPT. Its unknown comparisons can remove rows that set difference would retain, as the previous lesson demonstrated. Define whether the comparison is ordinary equality, NULL-aware matching, or set membership before declaring the queries equivalent.

## 3.1.7.8 Make grouping and limits explicit across dialects

The operator now wants the merged candidates that have any assigned job. Let A be lexical IDs, B semantic IDs, and C the non-NULL assigned-job document IDs. In this fixture, their distinct memberships are A={1,2,5}, B={1,5,8,11}, and C={1,2}.

Do not leave this expression's grouping to a dialect assumption:

```sql
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
UNION
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
INTERSECT
SELECT doc_id FROM jobs WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
ORDER BY doc_id;
```

SQLite groups these compound operators left to right, giving `(A UNION B) INTERSECT C` and result 1,2. PostgreSQL gives INTERSECT higher precedence, so it reads `A UNION (B INTERSECT C)` and would retain 1,2,5. That PostgreSQL result follows its documented rule; it was not executed on a server here.

Use a named stage to express our intended merged-then-filtered meaning:

```sql
WITH combined AS (
    SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
    UNION
    SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
)
SELECT doc_id FROM combined
INTERSECT
SELECT doc_id FROM jobs WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
ORDER BY doc_id;
```

Both studied dialects can now interpret the intended stages without relying on operator priority. PostgreSQL also allows parentheses around set-expression operands, while branch syntax in SQLite has its own restrictions; CTEs make the independent rowsets clear in our shared examples.

A final ORDER BY or LIMIT applies to the compound result. To limit each source independently, put its ordering and limit inside its own stage:

```sql
WITH left_top AS (
    SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
    ORDER BY score DESC NULLS LAST, hit_id LIMIT 2
), right_top AS (
    SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
    ORDER BY score DESC NULLS LAST, hit_id LIMIT 2
)
SELECT doc_id FROM left_top
UNION
SELECT doc_id FROM right_top
ORDER BY doc_id;
```

The lexical branch supplies 1,1, while semantic supplies 1,5. The final unique result is just 1,5. Two hits per source did not produce four unique documents, or even three. If the product needs a fixed number of distinct candidates, choose a document-level source ranking or an explicit refill policy; changing LIMIT placement cannot wish away overlap and repeated hits.

These scores only choose order within each source. UNION does not implement a relevance ranking or make 90.0 comparable to 0.95. A later fusion/reranking stage needs an explicit scoring policy. Similarly, replacing two overlapping same-table predicates with UNION ALL can repeat rows that a single OR condition would have selected once; OR combines predicates over one input, while a set operator combines result occurrences. Different qualifying input rows can still project the same document ID under OR; it does not perform document-level deduplication either.

## 3.1.7.9 Run the four candidate-list policies

Save `set_lesson.py`. It repeats the unchanged constrained document/job fixture from 3.1.6 and adds the two hit tables. Each hit's complete document reference names an existing document in the same tenant. The setup enables and checks foreign keys before entering a transaction and commits the fixture once it is complete.

candidate_ids accepts four named modes. Their SQL operator text comes only from the module's fixed allowlist, not from an arbitrary caller string. Operator keywords cannot be supplied through value placeholders, so the function validates the mode before choosing one. Both tenant values are still bound parameters. The table-name interpolation in fixture setup similarly uses only its two fixed internal names.

```python file=set_lesson.py
import sqlite3
from contextlib import closing

DOCUMENTS = [
    ("acme", 1, "Guide", 120, None),
    ("acme", 2, "Draft", 0, 1),
    ("acme", 5, "Notes", None, 1),
    ("acme", 8, "Revision", 40, 5),
    ("acme", 11, "Appendix", 20, 8),
    ("acme", 12, "Sibling", 40, 5),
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
LEXICAL = [(101,"acme",1,90.0), (102,"acme",1,80.0), (103,"acme",2,50.0),
           (104,"acme",5,None), (105,"other",1,99.0)]
SEMANTIC = [(201,"acme",1,0.95), (202,"acme",5,0.8), (203,"acme",8,0.7),
            (204,"acme",8,0.65), (205,"acme",11,None), (206,"other",9,0.99)]
OPERATORS = {"either":"UNION", "all_hits":"UNION ALL",
             "both":"INTERSECT", "lexical_only":"EXCEPT"}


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
        for table, hits in (("lexical_hits", LEXICAL), ("semantic_hits", SEMANTIC)):
            connection.execute(f"""
                CREATE TABLE {table} (
                    hit_id INTEGER NOT NULL PRIMARY KEY,
                    tenant_id TEXT NOT NULL, doc_id INTEGER NOT NULL, score REAL,
                    FOREIGN KEY (tenant_id, doc_id)
                        REFERENCES documents (tenant_id, doc_id)
                )
            """)
            connection.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?)", hits)
        connection.commit()
        return connection
    except BaseException:
        connection.close()
        raise


def candidate_ids(connection, tenant_id, mode="either"):
    if not isinstance(tenant_id, str) or not tenant_id:
        raise ValueError("tenant_id must be a nonempty string")
    if not isinstance(mode, str) or mode not in OPERATORS:
        raise ValueError("unsupported set-operation mode")
    operator = OPERATORS[mode]
    statement = f"""
        SELECT doc_id FROM lexical_hits WHERE tenant_id = ?
        {operator}
        SELECT doc_id FROM semantic_hits WHERE tenant_id = ?
        ORDER BY doc_id
    """
    return [row[0] for row in connection.execute(statement, (tenant_id, tenant_id))]


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        for mode in OPERATORS:
            print(mode + ":", candidate_ids(database, "acme", mode))
```

The result list extracts the first column of each cursor row, yielding sorted integer IDs. The two placeholders receive the same authorized tenant, once per branch. A caller cannot select arbitrary SQL by supplying a mode string; unsupported modes are rejected before execution. Input shape validation does not authorize a tenant on the caller's behalf.

Run without installing packages:

```bash
python3.13 set_lesson.py
```

Expected output:

```text
either: [1, 2, 5, 8, 11]
all_hits: [1, 1, 1, 2, 5, 5, 8, 8, 11]
both: [1, 5]
lexical_only: [2]
```

The demo closes the connection with closing; fixture setup commits explicitly. None of the modes implements a bounded page or byte limit. UNION ALL avoids duplicate elimination, but the requested final ordering and upstream queries can still require substantial work. UNION's need to eliminate duplicates can introduce additional processing and memory costs, whose exact implementation depends on the database and plan. No plan or latency measurement is inferred from eleven fixture hits.

If source scores, text keys, or output types change, recheck the equality policy. Text comparison can depend on a backend's configured collation, the rules used to compare text. A candidate merge by numeric identity is different from deduplicating titles, rendered text, or meaning. UNION is neither a semantic duplicate detector nor a database upsert; it computes a query result without persisting that merged list.

## 3.1.7.10 Appendix: test membership, copies, and query boundaries

Save `test_set_lesson.py` beside the module. It uses a fresh real SQLite fixture and closes each connection through unittest cleanup. Membership checks assert the exact identities; the UNION ALL test also checks occurrence counts with Counter, a Python mapping that counts how often each value occurs. Projection tests show why source labels and score columns change duplicate elimination.

The suite also checks nullable scalar rowsets, the NULL-aware anti-join comparison, explicit stage grouping, branch limits, mismatched column counts, empty inputs, and an omitted tenant filter. Unsupported INTERSECT ALL and EXCEPT ALL syntax must raise in SQLite. Those tests do not establish their PostgreSQL runtime behavior; their PostgreSQL multiplicity rules are supported by documentation.

```python file=test_set_lesson.py
from collections import Counter
import sqlite3
import unittest
from set_lesson import create_fixture, candidate_ids

NULL_INPUTS='WITH a(value) AS (VALUES(NULL),(NULL),(1)), b(value) AS (VALUES(NULL),(2)) '


class SetTests(unittest.TestCase):
    def setUp(self):
        self.database=create_fixture()
        self.addCleanup(self.database.close)

    def query(self,sql,values=()):
        return self.database.execute(sql,values).fetchall()

    def test_union_removes_within_and_across_source_duplicates(self):
        self.assertEqual(candidate_ids(self.database,'acme'),[1,2,5,8,11])

    def test_union_all_preserves_occurrences(self):
        result=candidate_ids(self.database,'acme','all_hits')
        self.assertEqual(result,[1,1,1,2,5,5,8,8,11])
        self.assertEqual(Counter(result),Counter({1:3,2:1,5:2,8:2,11:1}))

    def test_intersection_is_distinct(self):
        self.assertEqual(candidate_ids(self.database,'acme','both'),[1,5])

    def test_difference_is_directional(self):
        self.assertEqual(candidate_ids(self.database,'acme','lexical_only'),[2])
        self.assertEqual(self.query('''SELECT doc_id FROM semantic_hits WHERE tenant_id='acme'
            EXCEPT SELECT doc_id FROM lexical_hits WHERE tenant_id='acme' ORDER BY doc_id'''),[(8,),(11,)])

    def test_source_label_changes_deduplication_key(self):
        rows=self.query('''SELECT doc_id,'lexical' AS source FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id,'semantic' FROM semantic_hits WHERE tenant_id='acme'
            ORDER BY doc_id,source''')
        self.assertEqual(rows,[(1,'lexical'),(1,'semantic'),(2,'lexical'),
                               (5,'lexical'),(5,'semantic'),(8,'semantic'),(11,'semantic')])

    def test_score_changes_complete_row_identity(self):
        rows=self.query('''SELECT doc_id,score FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id,score FROM semantic_hits WHERE tenant_id='acme'
            ORDER BY doc_id,score NULLS LAST''')
        self.assertEqual(len(rows),9)
        self.assertEqual([r[1] for r in rows if r[0]==1],[0.95,80.0,90.0])

    def test_nulls_match_for_duplicate_and_set_membership(self):
        for op,answer in (('UNION',[(1,),(2,),(None,)]),('INTERSECT',[(None,)]),
                          ('EXCEPT',[(1,)]),('UNION ALL',[(1,),(2,),(None,),(None,),(None,)])):
            with self.subTest(op=op):
                self.assertEqual(self.query(NULL_INPUTS+f'SELECT value FROM a {op} SELECT value FROM b ORDER BY value NULLS LAST'),answer)

    def test_except_and_anti_join_need_matching_null_and_distinct_policy(self):
        ordinary=self.query(NULL_INPUTS+'''SELECT DISTINCT x.value FROM a AS x
            WHERE NOT EXISTS (SELECT 1 FROM b AS y WHERE y.value=x.value)
            ORDER BY x.value NULLS LAST''')
        aware=self.query(NULL_INPUTS+'''SELECT DISTINCT x.value FROM a AS x
            WHERE NOT EXISTS (SELECT 1 FROM b AS y WHERE y.value IS NOT DISTINCT FROM x.value)
            ORDER BY x.value NULLS LAST''')
        self.assertEqual(ordinary,[(1,),(None,)])
        self.assertEqual(aware,[(1,)])

    def test_sqlite_left_to_right_precedence(self):
        self.assertEqual(self.query('''SELECT doc_id FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id FROM semantic_hits WHERE tenant_id='acme'
            INTERSECT SELECT doc_id FROM jobs WHERE tenant_id='acme' AND doc_id IS NOT NULL
            ORDER BY doc_id'''),[(1,),(2,)])

    def test_explicit_stages_choose_the_intended_grouping(self):
        self.assertEqual(self.query('''WITH shared AS (
            SELECT doc_id FROM semantic_hits WHERE tenant_id='acme'
            INTERSECT SELECT doc_id FROM jobs WHERE tenant_id='acme' AND doc_id IS NOT NULL)
            SELECT doc_id FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id FROM shared ORDER BY doc_id'''),[(1,),(2,),(5,)])

    def test_branch_limit_can_underfill_unique_candidate_count(self):
        self.assertEqual(self.query('''WITH left_top AS (
            SELECT doc_id FROM lexical_hits WHERE tenant_id='acme'
            ORDER BY score DESC NULLS LAST,hit_id LIMIT 2), right_top AS (
            SELECT doc_id FROM semantic_hits WHERE tenant_id='acme'
            ORDER BY score DESC NULLS LAST,hit_id LIMIT 2)
            SELECT doc_id FROM left_top UNION SELECT doc_id FROM right_top ORDER BY doc_id'''),[(1,),(5,)])

    def test_union_shape_mismatch_is_rejected(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.query('SELECT doc_id FROM lexical_hits UNION SELECT doc_id,score FROM semantic_hits')

    def test_output_name_comes_from_left_projection(self):
        cursor=self.database.execute('''SELECT doc_id AS candidate FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id AS other_name FROM semantic_hits WHERE tenant_id='acme' ORDER BY candidate''')
        self.assertEqual(cursor.description[0][0],'candidate')
        self.assertEqual(cursor.fetchall(),[(1,),(2,),(5,),(8,),(11,)])

    def test_empty_right_set_and_bag_are_different(self):
        self.database.execute("DELETE FROM semantic_hits WHERE tenant_id='acme'")
        self.assertEqual(candidate_ids(self.database,'acme'),[1,2,5])
        self.assertEqual(candidate_ids(self.database,'acme','all_hits'),[1,1,2,5])
        self.assertEqual(candidate_ids(self.database,'acme','both'),[])
        self.assertEqual(candidate_ids(self.database,'acme','lexical_only'),[1,2,5])

    def test_two_empty_inputs(self):
        self.database.execute('DELETE FROM lexical_hits')
        self.database.execute('DELETE FROM semantic_hits')
        for mode in ('either','all_hits','both','lexical_only'):
            with self.subTest(mode=mode):
                self.assertEqual(candidate_ids(self.database,'acme',mode),[])

    def test_each_branch_requires_tenant_scope(self):
        self.assertEqual(candidate_ids(self.database,'other'),[1,9])
        self.assertEqual(candidate_ids(self.database,"acme' OR 1=1 --"),[])
        self.assertEqual(self.query('''SELECT doc_id FROM lexical_hits WHERE tenant_id='acme'
            UNION SELECT doc_id FROM semantic_hits ORDER BY doc_id'''),[(1,),(2,),(5,),(8,),(9,),(11,)])

    def test_cross_tenant_identity_requires_both_columns(self):
        self.assertEqual(self.query('''SELECT tenant_id,doc_id FROM lexical_hits
            UNION SELECT tenant_id,doc_id FROM semantic_hits ORDER BY tenant_id,doc_id'''),
                         [('acme',1),('acme',2),('acme',5),('acme',8),('acme',11),('other',1),('other',9)])

    def test_foreign_keys_are_active_for_hits(self):
        self.assertEqual(self.query('PRAGMA foreign_keys'),[(1,)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute("INSERT INTO lexical_hits VALUES (999,'acme',999,1.0)")

    def test_sqlite_rejects_intersect_all_and_except_all(self):
        for operator in ('INTERSECT ALL','EXCEPT ALL'):
            with self.subTest(operator=operator):
                with self.assertRaises(sqlite3.OperationalError):
                    self.query(f'SELECT doc_id FROM lexical_hits {operator} SELECT doc_id FROM semantic_hits')

    def test_invalid_modes_and_tenant(self):
        for mode in ('UNION; DELETE','unknown',None,True):
            with self.subTest(mode=mode):
                with self.assertRaises(ValueError):
                    candidate_ids(self.database,'acme',mode)
        with self.assertRaises(ValueError):
            candidate_ids(self.database,'')


if __name__=='__main__':
    unittest.main()
```

```bash
python3.13 -m unittest -v test_set_lesson
```

Expected result: twenty passing test methods. Several contain subTest variations, which remain within the discovered method count. The local suite verifies SQLite semantics and the helper's policy; PostgreSQL-specific type resolution, ALL variants, and precedence are researched separately.

## 3.1.7.11 Reconstruct the next candidate policy yourself

First find semantic-only document IDs. Predict the result before swapping the set operands.

**Solution:**

```sql
SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
EXCEPT
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

The answer is 8,11. Semantic's two occurrences of 8 collapse into one output row because this is EXCEPT, not occurrence subtraction. Reversing EXCEPT is not the same report with a different display order.

Next implement `A UNION (B INTERSECT C)` explicitly, where C is the assigned-job set from the worked example. Which lexical document survives even without a job?

**Solution:**

```sql
WITH semantic_with_jobs AS (
    SELECT doc_id FROM semantic_hits WHERE tenant_id = 'acme'
    INTERSECT
    SELECT doc_id FROM jobs WHERE tenant_id = 'acme' AND doc_id IS NOT NULL
)
SELECT doc_id FROM lexical_hits WHERE tenant_id = 'acme'
UNION
SELECT doc_id FROM semantic_with_jobs
ORDER BY doc_id;
```

The result is 1,2,5. The stage shared by B and C contains only 1; adding all lexical membership keeps 5 even though Notes has no job. The earlier merged-then-intersected query returned only 1,2. Named stages make this changed requirement visible in either studied dialect.

For a third exercise, the audit requires every acme hit's source, hit ID, and document ID. Write the projection and operator so repeated document IDs do not disappear.

**Solution:**

```sql
SELECT 'lexical' AS source, hit_id, doc_id
FROM lexical_hits WHERE tenant_id = 'acme'
UNION ALL
SELECT 'semantic' AS source, hit_id, doc_id
FROM semantic_hits WHERE tenant_id = 'acme'
ORDER BY source, hit_id;
```

All nine acme occurrences remain, and the source plus source-local hit ID identifies each audit record. The complete fixture's hit IDs happen to differ across the two tables, but the source tag makes no assumption of cross-table uniqueness. This audit shape should not be mistaken for the unique-document input expected by a downstream processor.

Finally, a nullable scalar left input contains NULL, NULL, and 1; the right contains NULL and 2. What does left EXCEPT right return, and what two changes would an ordinary NOT EXISTS rewrite need?

**Solution:** the set difference returns only 1. Match scalar NULLs with IS NOT DISTINCT FROM instead of ordinary equality, and remove repeated left output rows if the replacement is intended to retain EXCEPT's distinct-result policy. An identity-only anti-join with non-NULL keys may avoid the first complication, but not the multiplicity question.

Combining lists is straightforward once the meaning of one row is stable. Choose whether membership or occurrence counts matter, align the complete identity, and state the stages explicitly; the operator then expresses a decision you have already made.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Combining Queries](https://www.postgresql.org/docs/18/queries-union.html) and [SELECT: set-operation clauses](https://www.postgresql.org/docs/18/sql-select.html#SQL-UNION). Support UNION/INTERSECT/EXCEPT, default duplicate removal, ALL multiplicity, operator precedence, and ordering/limit scope. PostgreSQL was researched against version 18, not server-executed.
- PostgreSQL Global Development Group, [PostgreSQL 18: UNION, CASE, and Related Constructs](https://www.postgresql.org/docs/18/typeconv-union-case.html). Supports corresponding-column type resolution and explicit typing of missing values. SQLite acceptance is not treated as PostgreSQL type-checking evidence.
- SQLite project, [SELECT: Compound Select Statements](https://www.sqlite.org/lang_select.html#compound_select_statements). Supports local operator availability, left-to-right grouping, complete-row/NULL duplicate comparison, output shape, and compound ordering/limit restrictions. Local engine tested: SQLite 3.45.1.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html), and SQLite project, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html). Support bound values, connection lifecycle, and the constrained document/hit fixture. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the four candidate lists shown. All 20 unittest methods passed. All 13 fenced SQL examples matched their stated SQLite results, including the intentionally ungrouped mixed-operation query. The multiplicity table was checked against counted fixture occurrences with Python Counters; this is arithmetic evidence, not execution of PostgreSQL ALL operators. An additional experiment checked overlapping OR predicates versus UNION ALL. Tests covered membership, duplicates within/across inputs, complete-row projections, NULL comparison, anti-join differences, precedence/staging, branch limits, column shape/names, empty inputs, tenant boundaries, active hit references, invalid modes, and SQLite rejection of unsupported ALL variants. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL ALL multiplicity, type-resolution rules, and precedence were verified through version 18 documentation, not server execution. Production authorization, retrieval relevance, score fusion, large-result plans/resources, pagination, response-byte limits, and backend-specific text collations were not tested.

Verified on: 2026-12-11
