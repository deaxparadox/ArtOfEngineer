<a id="topic-3-1-6"></a>

# 3.1.6 NULL semantics

The dashboard selects documents with at least 40 measured tokens. That list is correct. The operator adds a second list by negating the condition, expecting everything else to appear there. Notes appears in neither list. Its measurement is missing, and SQL refuses to pretend that missing information proves either eligibility or ineligibility.

This is the same Notes we have carried through the SQL lessons, not an exotic edge case. A row that has not finished preparation, a job without an assignment, and an optional note can all contain NULL for different reasons. We need to preserve those reasons while writing filters, summaries, and constraints that behave deliberately.

**Scope:** [3.1.6 NULL semantics](README.md#topic-3-1-6): missing values and three-valued logic, filtering and negation, NULL-aware equality, CASE/COALESCE/NULLIF, aggregate populations, membership and joins, grouping/order/uniqueness, defaults and constraints, and Python parameter intent. Set-operation consequences continue in [3.1.7](README.md#topic-3-1-7). This separate file preserves the study-unit ID and does not establish mastery.

**Prerequisites and setup:** [3.1.1 Predicates](QA-3.1.1-select-and-where.md#topic-3-1-1), [3.1.2 Aggregates](QA-3.1.2-group-by-and-having.md#topic-3-1-2), and [3.1.3 Joins and absence](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3). The fixture is unchanged from [3.1.5](QA-3.1.5-window-functions.md#topic-3-1-5). Examples run with CPython 3.13.11 and standard-library sqlite3 linked to SQLite 3.45.1 on Linux. PostgreSQL version 18 semantics are researched, not server-executed. Examples concern scalar values; composite-row predicates have additional engine-specific rules outside this implementation.

## 3.1.6.1 Distinguish a missing measurement from a measured zero

Acme's six documents still contain these counts:

| doc_id | title | tokens |
| --- | --- | --- |
| 1 | Guide | 120 |
| 2 | Draft | 0 |
| 5 | Notes | NULL |
| 8 | Revision | 40 |
| 11 | Appendix | 20 |
| 12 | Sibling | 40 |

Draft has a measured count of zero. Notes has no count. SQL NULL marks the absence of an ordinary value in that position; it is not the integer zero, an empty string, the text `'NULL'`, or a known Boolean false.

NULL alone does not record why the value is absent. In this fixture it means unmeasured. In a different field it could mean not applicable or deliberately unavailable. If a workflow must distinguish those reasons, store explicit status or reason information rather than expecting NULL to encode several states invisibly.

Project the eligibility comparison itself instead of immediately filtering on it:

```sql
SELECT doc_id, tokens, tokens >= 40 AS eligible,
       NOT (tokens >= 40) AS below_threshold
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

SQLite displays true as 1, false as 0, and an unknown result as NULL. PostgreSQL uses its Boolean representation instead. The logical results are:

| doc_id | eligible | NOT eligible |
| --- | --- | --- |
| 1 | true | false |
| 2 | false | true |
| 5 | unknown | unknown |
| 8 | true | false |
| 11 | false | true |
| 12 | true | false |

For Notes we cannot establish that the count reaches 40. We also cannot establish the opposite. Negating uncertainty leaves uncertainty. This third truth result is why a SQL predicate is not always equivalent to an ordinary two-valued Python condition.

## 3.1.6.2 Follow unknown through the filter

WHERE retains rows for which its condition is true. It discards both false and unknown. Therefore the positive filter returns IDs 1, 8, and 12, while the negated filter returns only 2 and 11:

```sql
SELECT doc_id
FROM documents
WHERE tenant_id = 'acme' AND NOT (tokens >= 40)
ORDER BY doc_id;
```

Notes is excluded from both because neither condition is true for it. The two lists do not partition all documents into complete opposites. In three-valued logic, even `p OR NOT p` remains unknown when predicate p is unknown.

For a review list that means “not known to meet the threshold,” make that policy explicit:

```sql
SELECT doc_id
FROM documents
WHERE tenant_id = 'acme' AND (tokens >= 40) IS NOT TRUE
ORDER BY doc_id;
```

The result is 2, 5, and 11. IS NOT TRUE accepts both false and unknown, whereas IS FALSE accepts only false. An equivalent condition for this particular count policy is `(tokens < 40 OR tokens IS NULL)`. Keep the tenant restriction outside that OR group so every route into the list still requires the tenant match.

This does not make an unmeasured document a known failure. It puts unknown and known-below-threshold documents into the same review action, a choice the product made. The final implementation will keep separate labels so the operator can still tell them apart.

```text
count known and >= 40 -> eligible
count known and < 40  -> below threshold
count absent         -> unmeasured
                             |
                             v
                 separate review reason remains visible
```

**Try it:** does `tokens <> 0` include Notes because its count is not a known zero?

**Answer:** no. The comparison is unknown, so WHERE excludes it. Use `tokens IS NULL` to select missing measurements, or explicitly combine absence with the known-value condition you intend.

## 3.1.6.3 Derive the three-valued logic instead of memorizing surprises

A comparison such as `tokens >= 40` can produce true, false, or unknown. AND and OR combine those outcomes. If one side is unknown, ask whether either possible known value for that side would change the answer.

For `false AND unknown`, the answer is false regardless of the missing side: both inputs would need to be true. For `true OR unknown`, the answer is already true regardless of the missing side: one true input suffices. But `true AND unknown` depends on the missing side, so it remains unknown; `false OR unknown` does too.

| left | right | left AND right | left OR right |
| --- | --- | --- | --- |
| true | true | true | true |
| true | false | false | true |
| true | unknown | unknown | true |
| false | true | false | true |
| false | false | false | false |
| false | unknown | false | unknown |
| unknown | true | unknown | true |
| unknown | false | false | unknown |
| unknown | unknown | unknown | unknown |

NOT swaps true and false but leaves unknown unknown. These rules explain why an ordinary tenant mismatch combined with an unknown measurement is false, while a matching tenant combined with that measurement is unknown. In both cases WHERE excludes the row, for different logical reasons.

NULL often propagates through arithmetic too: adding ten to an unknown count is unknown, and multiplying it by zero does not establish a measured result. Do not turn this into the mistaken rule that every operation containing NULL yields NULL; the AND/OR cases above and IS NULL are explicit counterexamples.

This reasoning specifies values, not evaluation order. A query optimizer need not evaluate Boolean expressions left to right like Python. Do not depend on a preceding condition to guard an unsafe later arithmetic expression; a denominator guard such as NULLIF, introduced below, expresses the intended value directly.

## 3.1.6.4 Choose whether absence itself should match

Ordinary equality asks whether two known values are equal. If either operand is NULL, it cannot establish that answer, even for `NULL = NULL`. Testing `tokens = NULL` or `tokens <> NULL` therefore does not select the missing measurements. IS NULL and IS NOT NULL test presence directly.

Sometimes the application needs a different comparison: treat two absent counts as the same filter value, while preserving ordinary equality for measured counts. IS NOT DISTINCT FROM provides that NULL-aware scalar comparison. Its inverse, IS DISTINCT FROM, detects a known difference, including one side absent and the other present.

| left | right | ordinary equality | IS NOT DISTINCT FROM |
| --- | --- | --- | --- |
| NULL | NULL | unknown | true |
| NULL | 0 | unknown | false |
| 0 | NULL | unknown | false |
| 0 | 0 | true | true |
| 0 | 1 | false | false |

This gives a useful parameterized filter. With a bound value of None, Python's sqlite3 sends SQL NULL; with zero, it sends a known integer. The SQL structure can stay fixed:

```sql
SELECT doc_id, title, tokens
FROM documents
WHERE tenant_id = 'acme' AND tokens IS NOT DISTINCT FROM NULL
ORDER BY doc_id;
```

The result is `(5,Notes,NULL)`. Replacing the comparison's final NULL with 0 selects only Draft, while 40 selects Revision and Sibling. The complete Python function below uses a placeholder for that value.

Binding None does not rewrite `tokens = ?` into IS NULL. It faithfully supplies a NULL operand, so that ordinary equality still matches no rows. Parameter binding prevents supplied data from becoming SQL instructions; it does not choose an absence policy for you. We use IS NOT DISTINCT FROM, supported by the tested SQLite engine and documented PostgreSQL version, rather than SQLite-specific shorthand whose meaning may differ elsewhere.

## 3.1.6.5 Classify absence before applying a fallback

The operator needs all documents labeled as eligible, below threshold, or unmeasured. A searched CASE tests conditions in order and chooses the result of the first true branch:

```sql
SELECT doc_id, tokens,
       CASE WHEN tokens IS NULL THEN 'unmeasured'
            WHEN tokens >= 40 THEN 'eligible'
            ELSE 'below_threshold' END AS eligibility
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

Notes enters the first branch. The measured rows reach the second branch: Guide, Revision, and Sibling satisfy it; Draft and Appendix reach ELSE. Without the explicit absence branch, unknown would fail the threshold test and fall into the same ELSE as a known small count. That might assign a desired action but would erase its reason.

A simple CASE written as `CASE tokens WHEN NULL THEN ...` uses ordinary equality against its WHEN values. It does not detect absence. Use the searched form `CASE WHEN tokens IS NULL ...` when presence is the question. An omitted ELSE supplies NULL when no branch is true, so a CASE result can itself remain missing.

COALESCE returns the first non-NULL argument. It is useful for a display placeholder or a deliberately chosen default, but it changes the value the next operation sees. Compare these aggregate populations:

```sql
SELECT COUNT(*) AS documents, COUNT(tokens) AS measured,
       SUM(tokens) AS known_tokens, AVG(tokens) AS measured_mean,
       AVG(COALESCE(tokens, 0)) AS mean_with_missing_as_zero
FROM documents
WHERE tenant_id = 'acme';
```

There are six documents, five measurements, and 220 known tokens. The measured mean is 220/5 = 44. The second mean is 220/6, about 36.6667, because Notes now contributes an invented zero. Both expressions run successfully; only the product's policy can decide whether that replacement is appropriate. The fixture's meaning is unmeasured, so we preserve that distinction in the report.

A fallback's placement matters even when the chosen default is zero:

```sql
SELECT COUNT(*) AS documents,
       SUM(tokens) AS known_tokens,
       SUM(COALESCE(tokens, 0)) AS sum_defaulted_inputs,
       COALESCE(SUM(tokens), 0) AS defaulted_summary
FROM documents
WHERE tenant_id = 'missing';
```

The result is `(0,NULL,NULL,0)`. With no input rows, there are no per-row values for the inner COALESCE to replace. Only the COALESCE outside SUM receives the absent aggregate result and substitutes zero. The existence of a summary row, the existence of contributing rows, and the presence of their measurements are separate questions.

**Try it:** the input contains only Notes. What do COUNT(*), COUNT(tokens), SUM(tokens), and AVG(tokens) produce?

**Answer:** 1, 0, NULL, NULL. A real row exists, but it supplies no known numeric measurement. A known-zero row instead contributes one measured value and numeric zero to the aggregate.

## 3.1.6.6 Keep undefined ratios explicit

A manual measured mean divides known volume by the number of measured documents. For a group with no measurements, the denominator is zero. NULLIF(a,b) returns NULL when a equals b; otherwise it returns a. Apply it to the denominator:

```sql
SELECT SUM(tokens) * 1.0 / NULLIF(COUNT(tokens), 0) AS measured_mean
FROM documents
WHERE tenant_id = 'acme' AND doc_id = 5;
```

The result is NULL. The denominator is absent rather than a known nonzero divisor, and Notes supplies no known sum either. This preserves “no defined measured mean.” Multiplying by 1.0 also requests fractional arithmetic for this fixture rather than SQLite's integer division.

COALESCE around that whole expression could turn it into a displayed zero, but that would be a separate policy decision. A real mean of zero and an undefined mean should not become indistinguishable accidentally. Engine behavior and numeric types differ; the example does not infer PostgreSQL division or serialization behavior from SQLite's result.

## 3.1.6.7 Explain missing matches and the NOT IN trap with the same rules

A left join can create NULL-extended right-side fields even when the stored right-side columns are constrained NOT NULL. Notes has no job, so its joined job_id is NULL. Guide matches job 101 whose optional note is already NULL. Those two missing-looking values arise for different reasons.

As 3.1.3 showed, testing a nullable note does not reliably find unmatched documents. Use a matched-side key guaranteed present on a real match. In our fixture j.job_id is such a key. A NULL-aware equality operator is also not a universal repair for joins: two unassigned references being absent does not establish that they refer to the same document.

Now ask which acme documents have no assigned job. This membership expression fails in a revealing way:

```sql
SELECT d.doc_id
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND d.doc_id NOT IN (
      SELECT j.doc_id FROM jobs AS j WHERE j.tenant_id = d.tenant_id
  )
ORDER BY d.doc_id;
```

It returns no rows. Acme's job document IDs are 1, 1, 2, and NULL from unassigned job 104. For Notes, think through the demand that 5 differ from every list member: comparisons with 1 and 2 are true, but `5 <> NULL` is unknown. Combining them with AND remains unknown, so WHERE excludes Notes. IDs that actually match 1 or 2 are false for NOT IN and are excluded as well.

The direct absence test is:

```sql
SELECT d.doc_id
FROM documents AS d
WHERE d.tenant_id = 'acme'
  AND NOT EXISTS (
      SELECT 1 FROM jobs AS j
      WHERE j.tenant_id = d.tenant_id AND j.doc_id = d.doc_id
  )
ORDER BY d.doc_id;
```

This returns 5, 8, 11, and 12. Each lacks a true identity match; unassigned job 104 supplies no such match. NOT EXISTS asks whether the matching query returns a row, not whether every comparison against a nullable list is known to differ. If the requirement becomes “no successful job,” add that state predicate to the inner match, as taught in 3.1.3.

## 3.1.6.8 Separate comparison, grouping, and storage rules

Rows with NULL grouping keys share a group, and SELECT DISTINCT retains one representative of repeated NULL output values. This does not mean ordinary equality changed to make `NULL = NULL` true; grouping and duplicate elimination answer different questions from the equality predicate.

```sql
SELECT tokens, COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme'
GROUP BY tokens
ORDER BY tokens NULLS LAST;
```

The fixture gives `(0,1)`, `(20,1)`, `(40,2)`, `(120,1)`, `(NULL,1)`. Add another unmeasured document and that last group's count becomes two. NULLS LAST explicitly places the absent measurement at the end; it does not replace it with a high or low numeric value. Do not depend on a cross-engine default ordering policy.

Storage constraints make another distinction. In our SQLite fixture and PostgreSQL's default UNIQUE behavior, multiple NULL entries are allowed in a nullable unique column, while duplicate known values are rejected. SELECT DISTINCT over those rows still produces one NULL output value. A nullable unique code therefore does not mean “only one record may have no code.”

PostgreSQL 18 can specify UNIQUE NULLS NOT DISTINCT to make null-containing values collide for that constraint. The SQLite experiment does not implement or execute that PostgreSQL syntax. Choose a documented uniqueness policy for the actual backend rather than inferring it from GROUP BY or SELECT DISTINCT. [3.2.1](README.md#topic-3-2-1) develops keys and constraints in full.

Our token column has CHECK(tokens >= 0), but that check does not prohibit missing counts. CHECK rejects a false condition; a NULL result does not violate this check in SQLite or PostgreSQL. Thus an unmeasured document passes, a known negative count fails, and a separate NOT NULL rule would be needed to reject absence. In contrast, WHERE retains only true. The same predicate text can therefore have different admission behavior in a filter and a constraint.

A column DEFAULT also is not a general NULL replacement. In the tested SQLite setup, DEFAULT 0 supplies zero when the column is omitted from an insertion. Explicitly inserting NULL into a nullable column preserves NULL. Combine a default with the appropriate presence constraint if that is the intended stored-data policy. The lesson's tests exercise omission and explicit NULL separately.

## 3.1.6.9 Make Python's parameter intent unambiguous

Python's sqlite3 converts None to SQL NULL and converts SQL NULL back to None. The string 'NULL', an empty string, and integer zero are different supplied values. Checking a fetched count with `if not count` would conflate zero and None; use `count is None` when testing absence.

Our equality function requires a value argument. Passing None means “select unmeasured counts”; passing zero means “select measured zeros.” There is no omitted-argument meaning of “disable this filter.” An API that needs omission, explicit clearing, and a supplied value must keep those operations distinct before it reaches SQL. One None convention cannot silently stand for every intent.

Save `null_lesson.py`. It repeats the unchanged constrained document/job fixture from 3.1.5 and needs no earlier Python file. CLASSIFY binds the numeric threshold first and the tenant second, matching placeholder order. MATCH_COUNT binds tenant and a nullable value to IS NOT DISTINCT FROM. The count validator accepts nonnegative signed-64-bit integers for SQLite, excludes booleans, and permits None only in the explicit nullable-match path.

```python file=null_lesson.py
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
CLASSIFY = """
SELECT doc_id, tokens,
       CASE WHEN tokens IS NULL THEN 'unmeasured'
            WHEN tokens >= ? THEN 'eligible'
            ELSE 'below_threshold' END AS eligibility
FROM documents WHERE tenant_id = ? ORDER BY doc_id
"""
MATCH_COUNT = """
SELECT doc_id, title, tokens FROM documents
WHERE tenant_id = ? AND tokens IS NOT DISTINCT FROM ?
ORDER BY doc_id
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


def validate_count(value):
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise ValueError("count must be a nonnegative signed-64-bit integer")


def classify_documents(connection, tenant_id, threshold=40):
    validate_tenant(tenant_id)
    validate_count(threshold)
    return connection.execute(CLASSIFY, (threshold, tenant_id)).fetchall()


def match_token_count(connection, tenant_id, value):
    validate_tenant(tenant_id)
    if value is not None:
        validate_count(value)
    return connection.execute(MATCH_COUNT, (tenant_id, value)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        print("classification:", classify_documents(database, "acme"))
        print("unmeasured:", match_token_count(database, "acme", None))
        print("known zero:", match_token_count(database, "acme", 0))
```

Input validation defines the callable contract, not authorization. The caller still supplies an authorized tenant. The fixture enables and checks its foreign keys before starting a transaction, then commits setup and closes the connection on setup failure. The declared SQLite types and small count CHECK are not a complete production type-validation design; the demonstrated public count arguments are validated explicitly.

Run without installing packages:

```bash
python3.13 null_lesson.py
```

The classification list is:

| doc_id | tokens | eligibility |
| --- | --- | --- |
| 1 | 120 | eligible |
| 2 | 0 | below_threshold |
| 5 | NULL | unmeasured |
| 8 | 40 | eligible |
| 11 | 20 | below_threshold |
| 12 | 40 | eligible |

The two matching calls print `[(5, 'Notes', None)]` for None and `[(2, 'Draft', 0)]` for zero. The demo closes its connection with closing. These functions return all matching rows for the tenant; they do not implement pagination or a response-byte limit.

COALESCE and CASE result branches also need types appropriate to the backend. PostgreSQL must resolve a compatible result type; an integer column and arbitrary display text are not interchangeable defaults. Keep numeric computation and textual presentation separate when that distinction matters. We do not infer PostgreSQL type coercion or query plans from SQLite's flexible typing.

## 3.1.6.10 Appendix: check every truth outcome and admission rule

Save `test_null_lesson.py` beside the module. It uses a fresh real SQLite database per test and closes it through unittest cleanup. The AND/OR matrix exercises all nine input pairs rather than sampling only known booleans. Other tests distinguish NULL from zero, unknown from false, an absent join row from a missing note, and empty aggregates from an all-unknown input.

The constraint cases keep enforcement active. They verify that a known negative count fails, an absent count is allowed, an absent title fails, nullable uniqueness permits two missing codes, and a default does not rewrite an explicit NULL. Those checks describe the tested backend and fixture; they are not a substitute for testing a production PostgreSQL schema.

```python file=test_null_lesson.py
import sqlite3
import unittest
from null_lesson import create_fixture, classify_documents, match_token_count


class NullTests(unittest.TestCase):
    def setUp(self):
        self.database=create_fixture()
        self.addCleanup(self.database.close)

    def query(self,sql,values=()):
        return self.database.execute(sql,values).fetchall()

    def test_classification_preserves_unmeasured_document(self):
        self.assertEqual(classify_documents(self.database,'acme'),[
            (1,120,'eligible'),(2,0,'below_threshold'),(5,None,'unmeasured'),
            (8,40,'eligible'),(11,20,'below_threshold'),(12,40,'eligible')])

    def test_comparison_and_negation_leave_unknown_unknown(self):
        self.assertEqual(self.query('''
            SELECT doc_id,tokens>=40,NOT(tokens>=40)
            FROM documents WHERE tenant_id='acme' ORDER BY doc_id
        '''),[(1,1,0),(2,0,1),(5,None,None),(8,1,0),(11,0,1),(12,1,0)])

    def test_not_true_includes_false_and_unknown(self):
        self.assertEqual(self.query('''
            SELECT doc_id FROM documents WHERE tenant_id='acme'
            AND (tokens>=40) IS NOT TRUE ORDER BY doc_id
        '''),[(2,),(5,),(11,)])
        self.assertEqual(self.query('''
            SELECT doc_id FROM documents WHERE tenant_id='acme'
            AND NOT(tokens>=40) ORDER BY doc_id
        '''),[(2,),(11,)])

    def test_three_valued_and_or_matrix(self):
        answers={(1,1):(1,1),(1,0):(0,1),(1,None):(None,1),
                 (0,1):(0,1),(0,0):(0,0),(0,None):(0,None),
                 (None,1):(None,1),(None,0):(0,None),(None,None):(None,None)}
        for (left,right),answer in answers.items():
            with self.subTest(left=left,right=right):
                self.assertEqual(self.query('SELECT ? AND ?, ? OR ?',
                                           (left,right,left,right)),[answer])

    def test_equality_to_none_is_not_absence_test(self):
        self.assertEqual(self.query('''SELECT doc_id FROM documents
            WHERE tenant_id=? AND tokens=?''',('acme',None)),[])
        self.assertEqual(self.query('''SELECT doc_id FROM documents
            WHERE tenant_id=? AND tokens IS NULL''',('acme',)),[(5,)])

    def test_null_safe_equality_and_difference(self):
        for left,right,same in ((None,None,1),(None,0,0),(0,None,0),(0,0,1),(0,1,0)):
            with self.subTest(left=left,right=right):
                self.assertEqual(self.query('SELECT ? IS NOT DISTINCT FROM ?, ? IS DISTINCT FROM ?',
                                           (left,right,left,right)),[(same,1-same)])
        self.assertEqual(match_token_count(self.database,'acme',None),[(5,'Notes',None)])
        self.assertEqual(match_token_count(self.database,'acme',0),[(2,'Draft',0)])
        self.assertEqual(match_token_count(self.database,'acme',40),
                         [(8,'Revision',40),(12,'Sibling',40)])

    def test_coalescing_changes_average_population(self):
        rows=self.query('''SELECT COUNT(*),COUNT(tokens),SUM(tokens),AVG(tokens),
            AVG(COALESCE(tokens,0)) FROM documents WHERE tenant_id='acme' ''')
        self.assertEqual(rows[0][:4],(6,5,220,44.0))
        self.assertAlmostEqual(rows[0][4],220/6)

    def test_empty_aggregate_default_inside_vs_outside(self):
        self.assertEqual(self.query('''SELECT COUNT(*),SUM(tokens),
            SUM(COALESCE(tokens,0)),COALESCE(SUM(tokens),0)
            FROM documents WHERE tenant_id='missing' '''),[(0,None,None,0)])

    def test_all_unknown_aggregate_and_nullif_denominator(self):
        self.assertEqual(self.query('''SELECT COUNT(*),COUNT(tokens),SUM(tokens),AVG(tokens),
            SUM(tokens)*1.0/NULLIF(COUNT(tokens),0)
            FROM documents WHERE tenant_id='acme' AND doc_id=5'''),[(1,0,None,None,None)])

    def test_case_unknown_branch_and_simple_case_null(self):
        self.assertEqual(self.query('''SELECT CASE NULL WHEN NULL THEN 'missing' ELSE 'other' END,
            CASE WHEN NULL IS NULL THEN 'missing' ELSE 'other' END'''),[('other','missing')])

    def test_not_in_null_and_not_exists(self):
        self.assertEqual(self.query('''SELECT d.doc_id FROM documents AS d
            WHERE d.tenant_id='acme' AND d.doc_id NOT IN (
                SELECT j.doc_id FROM jobs AS j WHERE j.tenant_id=d.tenant_id)
            ORDER BY d.doc_id'''),[])
        self.assertEqual(self.query('''SELECT d.doc_id FROM documents AS d
            WHERE d.tenant_id='acme' AND NOT EXISTS (
                SELECT 1 FROM jobs AS j WHERE j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id)
            ORDER BY d.doc_id'''),[(5,),(8,),(11,),(12,)])

    def test_check_allows_unknown_not_negative(self):
        self.database.execute("INSERT INTO documents VALUES ('acme',30,'New',NULL,NULL)")
        self.assertEqual(match_token_count(self.database,'acme',None),
                         [(5,'Notes',None),(30,'New',None)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute("INSERT INTO documents VALUES ('acme',31,'Bad',-1,NULL)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute("INSERT INTO documents VALUES ('acme',32,NULL,1,NULL)")

    def test_default_does_not_replace_explicit_null(self):
        self.database.execute('CREATE TABLE defaults_demo (value INTEGER DEFAULT 0)')
        self.database.execute('INSERT INTO defaults_demo DEFAULT VALUES')
        self.database.execute('INSERT INTO defaults_demo (value) VALUES (NULL)')
        self.assertEqual(self.query('SELECT value FROM defaults_demo ORDER BY rowid'),[(0,),(None,)])

    def test_unique_null_and_nonnull_duplicates_differ(self):
        self.database.execute('CREATE TABLE lookup_codes (code INTEGER UNIQUE)')
        self.database.executemany('INSERT INTO lookup_codes VALUES (?)',[(None,),(None,),(0,)])
        self.assertEqual(self.query('SELECT COUNT(*),COUNT(code) FROM lookup_codes'),[(3,1)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.execute('INSERT INTO lookup_codes VALUES (0)')
        self.assertEqual(self.query('SELECT DISTINCT code FROM lookup_codes ORDER BY code NULLS LAST'),
                         [(0,),(None,)])

    def test_grouping_and_explicit_null_order(self):
        self.database.execute("INSERT INTO documents VALUES ('acme',30,'New',NULL,NULL)")
        self.assertEqual(self.query('''SELECT tokens,COUNT(*) FROM documents
            WHERE tenant_id='acme' GROUP BY tokens ORDER BY tokens NULLS LAST'''),
                         [(0,1),(20,1),(40,2),(120,1),(None,2)])

    def test_nullable_note_does_not_mean_missing_join(self):
        self.assertEqual(self.query('''SELECT d.doc_id,j.job_id,j.note
            FROM documents AS d LEFT JOIN jobs AS j
              ON j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id
            WHERE d.tenant_id='acme' AND d.doc_id IN (1,5)
              AND j.note IS NULL ORDER BY d.doc_id'''),[(1,101,None),(5,None,None)])

    def test_none_is_not_text_or_zero(self):
        for value,is_null in ((None,1),('NULL',0),('',0),(0,0)):
            with self.subTest(value=value):
                self.assertEqual(self.query('SELECT ? IS NULL',(value,)),[(is_null,)])

    def test_parameter_policy_and_tenant_boundary(self):
        self.assertEqual(match_token_count(self.database,'other',None),[])
        self.assertEqual(match_token_count(self.database,"acme' OR 1=1 --",None),[])
        self.assertEqual(classify_documents(self.database,'missing'),[])
        for value in (True,-1,2**63,'NULL',''):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    match_token_count(self.database,'acme',value)
        with self.assertRaises(ValueError):
            classify_documents(self.database,'acme',None)


if __name__=='__main__':
    unittest.main()
```

```bash
python3.13 -m unittest -v test_null_lesson
```

Expected result: eighteen passing test methods. Several methods contain subTest variations for truth pairs, equality pairs, supplied values, or invalid arguments; those do not become separately discovered methods. The SQLite truth projection uses 1/0/None, whereas the conceptual tables use true/false/unknown.

## 3.1.6.11 Reconstruct the next missing-data policy yourself

First write a query for acme documents that either have no measurement or have a measured count below 20. Keep the reason visible instead of replacing missing counts with zero. Which IDs should it return?

**Solution:**

```sql
SELECT doc_id, tokens,
       CASE WHEN tokens IS NULL THEN 'unmeasured'
            ELSE 'measured_below_20' END AS reason
FROM documents
WHERE tenant_id = 'acme' AND (tokens IS NULL OR tokens < 20)
ORDER BY doc_id;
```

It returns `(2,0,measured_below_20)` and `(5,NULL,unmeasured)`. Appendix's known 20 does not pass the strict below-20 test. Keeping the tenant condition outside the OR prevents the missing-value branch from admitting another tenant's documents.

Next an engineer replaces AVG(tokens) with `COALESCE(AVG(tokens),0)`. Is that the same population change as AVG(COALESCE(tokens,0))?

**Solution:** no. The outer COALESCE changes only a missing aggregate result. For acme, AVG(tokens) already returns 44, so it remains 44. The inner COALESCE supplies a zero for Notes before averaging and changes the mean to 220/6. For an all-unknown group, the outer replacement also displays zero, but reaching the same displayed value on one input does not make the two policies equivalent.

For a third exercise, a count must be present and nonnegative from now on. Is CHECK(tokens >= 0) alone enough, and would DEFAULT 0 repair existing missing measurements?

**Solution:** the check allows unknown, so it needs an explicit presence rule such as NOT NULL as well. A default supplies a value for future omitted inserts under the defined backend behavior; it does not backfill existing rows or justify replacing unknown measurements with known zero. A migration must resolve existing missing data according to the actual domain policy before enforcing the stronger requirement. The migration procedure belongs to [3.5](README.md#topic-3-5).

Finally, compare `tokens = ?` and `tokens IS NOT DISTINCT FROM ?` with the bound value None. Explain the difference without saying the driver “forgot” to replace NULL.

**Solution:** the driver correctly supplied SQL NULL in both cases. Ordinary equality yields unknown for every comparison involving that operand, so WHERE retains no rows. The NULL-aware comparison deliberately considers two absent scalar values not distinct and selects Notes. The difference is the chosen SQL operation, not parameter substitution failure.

Missing information deserves an explicit place in the model and in the result. Once unknown is kept separate from false and zero, the same rules explain a disappearing filter row, an unexpected mean, and a constraint that correctly accepts an unmeasured document.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Comparison Functions and Operators](https://www.postgresql.org/docs/18/functions-comparison.html) and [Logical Operators](https://www.postgresql.org/docs/18/functions-logical.html). Support scalar comparisons, IS NULL, IS TRUE/FALSE, IS DISTINCT FROM, and three-valued AND/OR/NOT. PostgreSQL's optional transform_null_equals compatibility setting is not assumed.
- PostgreSQL Global Development Group, [PostgreSQL 18: Conditional Expressions](https://www.postgresql.org/docs/18/functions-conditional.html) and [Subquery Expressions: NOT IN](https://www.postgresql.org/docs/18/functions-subquery.html#FUNCTIONS-SUBQUERY-NOTIN). Support CASE, compatible result types, COALESCE, NULLIF, and nullable membership reasoning. PostgreSQL was researched against version 18, not server-executed.
- PostgreSQL Global Development Group, [PostgreSQL 18: Constraints](https://www.postgresql.org/docs/18/ddl-constraints.html), and SQLite project, [CREATE TABLE](https://www.sqlite.org/lang_createtable.html). Support CHECK versus NOT NULL, default uniqueness/null policies, PostgreSQL NULLS NOT DISTINCT, and SQLite defaults/constraint behavior. The PostgreSQL uniqueness option was not executed on SQLite.
- SQLite project, [NULL Handling](https://www.sqlite.org/nulls.html) and [SQL Expressions](https://www.sqlite.org/lang_expr.html), and Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). Support the tested NULL representation, duplicate/comparison distinctions, scalar logic, CASE behavior, and None parameter/result conversion. The NULL-handling article contains historical comparisons; claims about PostgreSQL 18 use the current versioned documentation above. Local runtime: CPython 3.13.11 and SQLite 3.45.1.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the six classifications and distinct None/zero match results described above. All 18 unittest methods passed, including subcases for all nine AND/OR input pairs, NULL-aware equality pairs, supplied values, and invalid arguments. All 12 fenced SQL examples matched expected results; fractional means were compared with a tolerance. Additional experiments checked arithmetic/negation UNKNOWN, CASE fallthrough, IS FALSE, and inner-versus-outer mean defaults. Tests covered None binding, ordinary versus NULL-aware equality, aggregate populations, empty input, NOT IN/NOT EXISTS, join match markers, grouped missing keys, active CHECK/NOT NULL constraints, nullable uniqueness, and default omission versus explicit NULL. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior, including UNIQUE NULLS NOT DISTINCT and result-type rules, was verified through version 18 documentation, not server execution. Production authorization, schema migrations, backend-specific type/coercion edge cases, composite-row NULL predicates, query plans, pagination, and response limits were not tested.

Verified on: 2026-12-11
