<a id="topic-3-1-1"></a>

# 3.1.1 SELECT and WHERE

The document service has successfully saved its imports. Now a customer opens a page asking for ready documents large enough to process. The page returns a document belonging to another customer. Nothing crashed, and every returned row exists. The query answered a different question from the one the service intended to ask.

Our task is to turn that question into an exact rule: for customer acme, return the ID, title, and token count of ready documents with at least 100 tokens. We will build that rule a piece at a time, deliberately break it when the page grows a second status option, and make the repaired query safe to call from Python.

**Scope:** [3.1.1 SELECT and WHERE](README.md#topic-3-1-1): choosing result columns, filtering rows, composing conditions, missing values, duplicate results, explicit ordering and small result limits, and bound query values. Aggregation, joins, and deeper missing-value logic belong to [3.1.2](README.md#topic-3-1-2), [3.1.3](README.md#topic-3-1-3), and [3.1.6](README.md#topic-3-1-6). This is one study-unit file; writing it does not mark the unit mastered.

**Prerequisites and setup:** basic Python values, comparisons, and function calls are enough to begin. [2.4.5](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5) introduced database connections and committed-state evidence; we explain the SQL needed here without assuming previous SQL fluency. Runnable examples use CPython 3.13.11 and its standard-library sqlite3 module, linked locally to SQLite 3.45.1. PostgreSQL behavior is checked against version 18 documentation; no PostgreSQL server was used for execution. Parameter markers and some SQL extensions differ between drivers and engines.

## 3.1.1.1 Give the question some actual rows

A table organizes records into named columns. In our hypothetical service, each row describes one document. `doc_id` identifies the document; `tenant_id` identifies the customer whose data it belongs to. A tenant is an independently served customer or organization sharing the application. `state` records processing status, and `tokens` records the number of text units measured by this service's tokenizer. The fixture supplies these counts; this lesson does not run a tokenizer.

Use this fixed fixture throughout the lesson:

| doc_id | tenant_id | title | state | tokens |
| --- | --- | --- | --- | --- |
| 1 | acme | Guide | ready | 120 |
| 2 | acme | Draft | pending | 0 |
| 3 | other | Guide | ready | 40 |
| 4 | acme | Retry | failed | 80 |
| 5 | acme | Notes | ready | NULL |
| 6 | acme | Guide | ready | 200 |
| 7 | other | Broken | failed | 5 |

`NULL` marks an absent or unknown value: document 5 has no measured token count. That differs from document 2's known count of zero. The fixture's increasing IDs make it readable; a table does not promise to return rows in this displayed order unless the query requests an order.

SQL means Structured Query Language. A SQL statement describes a database operation. `SELECT` asks for a result; `FROM documents` names the input table. Begin with the obvious inspection query:

```sql
SELECT *
FROM documents
ORDER BY doc_id;
```

The star requests every column. `ORDER BY doc_id` asks for increasing IDs, giving the seven rows shown above. The semicolon terminates the statement; capitalization of these SQL keywords is a readability convention. Column names are identifiers, while `'acme'` is a string value written in single quotes. Double quotes have an identifier-quoting role in PostgreSQL; do not substitute them for string quotes.

This is useful for inspecting a tiny fixture. It is a poor service response: the customer did not request other customers' documents, internal status fields, or every future column someone might add. We must decide separately which columns to return and which rows qualify.

## 3.1.1.2 Choose columns without accidentally discarding documents

First narrow the response shape:

```sql
SELECT doc_id, title, tokens AS input_tokens
FROM documents
ORDER BY doc_id;
```

The select list is the comma-separated list after `SELECT`. Each result row now has three positions: ID, title, token count. `AS input_tokens` gives the last output column a name suitable for the consumer. It does not rename the stored column or alter its values. The first output row is `(1, 'Guide', 120)`; document 5's last value remains NULL.

Choosing output columns is often called projection. Filtering rows is a separate operation. Removing `doc_id` from the select list would hide the identifiers, not reduce the seven input records to unique titles. Documents 1, 3, and 6 are distinct documents even though all three are named Guide.

That distinction prevents a tempting repair later. If a page displays Guide twice, `DISTINCT` may hide a valid document rather than fix a query. We will return to that after deciding which documents actually belong on this page.

## 3.1.1.3 Derive the filter from the request

`WHERE` keeps only rows for which its condition is true. Such a condition is also called a predicate. Start with ownership alone:

```sql
SELECT doc_id, title, tokens AS input_tokens
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

The equality operator is `=`, not Python's `==`. The result contains IDs 1, 2, 4, 5, and 6. IDs 3 and 7 fail the tenant comparison. SQL writes `SELECT` first, but understanding the answer is easier if we start from the input rows, apply the filter, and then read the selected values.

The customer also asked for ready documents with at least 100 tokens. `AND` requires both connected conditions to hold, so we add these requirements to the existing ownership rule:

```sql
SELECT doc_id, title, tokens AS input_tokens
FROM documents
WHERE tenant_id = 'acme'
  AND state = 'ready'
  AND tokens >= 100
ORDER BY doc_id;
```

The threshold uses `>=`, meaning greater than or equal to. Follow the actual decisions before generalizing:

| ID | Belongs to acme? | Ready? | At least 100 tokens? | Keep? |
| --- | --- | --- | --- | --- |
| 1 | yes | yes | yes: 120 | yes |
| 2 | yes | no | no: 0 | no |
| 3 | no | yes | no: 40 | no |
| 4 | yes | no | no: 80 | no |
| 5 | yes | yes | unknown | no |
| 6 | yes | yes | yes: 200 | yes |
| 7 | no | no | no: 5 | no |

Only 1 and 6 survive. Their output is `(1, 'Guide', 120)` and `(6, 'Guide', 200)`. Document 5 will need a policy for its missing count; we have not silently treated it as zero or assumed it is large enough.

```text
documents: 1 2 3 4 5 6 7
             |
             v
WHERE tenant, state, threshold -> keep 1 6
             |
             v
SELECT id, title, count -> two three-column rows
             |
             v
ORDER BY id -> 1 before 6
```

This is a logical explanation of the answer, not an execution schedule. A database query optimizer chooses how to obtain that answer and may use an index or rearrange evaluation where semantics permit. An index is an additional lookup structure; [3.3.1](README.md#topic-3-3-1) develops its costs and benefits. Writing the tenant condition first is not proof that the engine physically checks it first, or that later expressions are protected by Python-style short-circuit evaluation.

**Try it:** change the threshold to 120, then 121. Predict the IDs before running the queries.

**Answer:** 120 keeps 1 and 6 because equality qualifies. At 121, only 6 remains. A boundary test with exactly 120 distinguishes `>=` from the plausible but incorrect `>`.

## 3.1.1.4 Add a second status without widening ownership

The customer next wants to inspect both ready and failed documents, regardless of token count. A developer makes this edit:

```sql
SELECT doc_id, title
FROM documents
WHERE tenant_id = 'acme' AND state = 'ready' OR state = 'failed'
ORDER BY doc_id;
```

The output IDs are 1, 4, 5, 6, and **7**. Document 7 belongs to other. Why did an apparently present tenant condition fail to protect it?

SQL groups `AND` more tightly than `OR`. The condition means `(belongs to acme AND ready) OR failed`. For document 7, the left group is false, but failed is true; false OR true is true. The failed branch is an independent route into the result.

The intended rule is ownership AND either allowed status. Put that rule into parentheses:

```sql
SELECT doc_id, title
FROM documents
WHERE tenant_id = 'acme'
  AND (state = 'ready' OR state = 'failed')
ORDER BY doc_id;
```

Now the IDs are 1, 4, 5, and 6. For document 7, the status group is true but ownership is false, so the combined AND is false. The parentheses changed which requirements apply together; they did not merely decorate the query.

For a list of allowed equality values, `IN` expresses the same idea more compactly:

```sql
SELECT doc_id, title
FROM documents
WHERE tenant_id = 'acme'
  AND state IN ('ready', 'failed')
ORDER BY doc_id;
```

`NOT` negates a condition, for example `NOT (state = 'pending')`. Its priority is above AND, which is above OR; explicit parentheses remain useful when combining policies. Our fixture has no missing states, but “not pending” would also include any newly introduced non-pending state. Enumerating allowed states answers a different business question and can be safer when future states should remain excluded.

The repaired filter is necessary application logic. It is not a database-wide authorization guarantee: another query could omit it. The service must derive the tenant from trusted authenticated context and authorize the operation. Database-enforced tenant isolation is a separate defense developed in [3.2.4](README.md#topic-3-2-4). A test containing only acme rows would never expose this leak; document 7 exists to make the incorrect grouping observable.

## 3.1.1.5 Decide what an unknown count should do

Return to document 5. Asking whether its unknown token count is at least 100 cannot produce a known true answer. `WHERE` retains true conditions, so it excludes that row. The same problem affects a seemingly reasonable attempt to find missing measurements:

```sql
SELECT doc_id
FROM documents
WHERE tokens = NULL
ORDER BY doc_id;
```

This returns no rows, including no document 5. Ordinary equality does not ask whether a value is absent; comparing to NULL yields an unknown result. Use the dedicated absence test instead:

```sql
SELECT doc_id
FROM documents
WHERE tokens IS NULL
ORDER BY doc_id;
```

The result is `(5,)`. `IS NOT NULL` finds measured counts. Neither test changes the stored value. Likewise, `tokens <> 0`, where `<>` means not equal, does not include the unknown count just because it is not a known zero. Among acme's rows, that comparison keeps 1, 4, and 6.

If the customer's page should include missing counts for investigation, say so explicitly: `tenant_id = 'acme' AND (tokens >= 100 OR tokens IS NULL)`. Add the ready-state requirement as a separate AND if that remains part of the request. Replacing unknown with zero would instead decide that missing measurements behave like empty documents. That may be a business policy, but it is not a fact implied by the data. [3.1.6](README.md#topic-3-1-6) develops the wider consequences of SQL's missing-value logic.

**Try it:** should `tokens IS NOT NULL` exclude document 2's zero?

**Answer:** no. Zero is a known integer, so document 2 passes the absence check. A separate positive-count requirement would be needed to exclude it.

## 3.1.1.6 Preserve identity and specify the first page

The ready page still has two Guide documents for acme. This query keeps both, and also Notes:

```sql
SELECT title
FROM documents
WHERE tenant_id = 'acme' AND state = 'ready'
ORDER BY doc_id;
```

Its values are Guide, Notes, Guide. Plain SELECT preserves duplicate result rows. If the product actually asks for unique title values, `SELECT DISTINCT title` removes repeated output rows, giving Guide and Notes. With multiple selected columns, DISTINCT compares the whole selected row: adding the distinct IDs back would preserve both Guides.

There is no universal right choice independent of the request. A document list needs document identity; a title-choice menu may intentionally need unique labels. Neither DISTINCT nor a primary key promises display order. A primary key is the table's identity constraint, not an implicit ORDER BY.

Return to the original ready-and-at-least-100 query and add a small response limit:

```sql
SELECT doc_id, title, tokens AS input_tokens
FROM documents
WHERE tenant_id = 'acme' AND state = 'ready' AND tokens >= 100
ORDER BY doc_id
LIMIT 1;
```

The result is document 1. `LIMIT 1` caps the number of returned rows after the requested order. Without an order, “first” has no stable meaning. Ordering by a nonunique title alone also leaves ties unresolved; using the unique doc_id here supplies a complete ordering within this table for a fixed dataset. Concurrent inserts and updates can still change later requests' results; this is not a cross-request snapshot or a complete pagination protocol.

A small limit bounds returned rows, not necessarily all scanning or sorting work. Selecting only needed columns reduces the response data, while efficient access depends on data volume, indexes, and the execution plan. We have measured no performance improvement on this seven-row fixture. Query planning and pagination are separate studies in [3.3](README.md#topic-3-3).

A further request narrows the page to titles beginning with Gui and measured counts from 120 through 200. It also asks for a planning count that reserves ten additional tokens per document. We can express all three decisions without changing the underlying rows:

```sql
SELECT doc_id, tokens + 10 AS planned_tokens
FROM documents
WHERE tenant_id = 'acme'
  AND title LIKE 'Gui%'
  AND tokens BETWEEN 120 AND 200
ORDER BY doc_id;
```

The result is `(1, 130)` and `(6, 210)`. `BETWEEN 120 AND 200` includes both endpoints, equivalent here to `tokens >= 120 AND tokens <= 200`. Write both comparisons rather than Python's chained `120 <= tokens <= 200`; PostgreSQL does not interpret that chain as a range test. The arithmetic expression adds ten only to the output. It does not update the stored counts, and these planning numbers are a hypothetical reserve, not measured model usage.

`LIKE` matches a text pattern: `%` permits any number of characters, including none, and `_` permits one character. Gui% therefore matches Guide. This is a character-pattern query, not semantic similarity or a regular expression. Case and character behavior depend on the database and its text-comparison configuration, so we intentionally use matching case here. PostgreSQL LIKE is ordinarily case-sensitive, while SQLite's default LIKE ignores ASCII letter case. A literal search containing percent or underscore needs a deliberate escaping policy; binding that pattern as a value prevents SQL injection but does not disable its wildcards.

## 3.1.1.7 Pass caller values without turning them into SQL

Our Python function will receive the trusted tenant, a minimum count, and a response limit. Do not interpolate them into a SQL string. A malicious value such as `acme' OR 1=1 --` could close a quoted value and introduce another condition if assembled unsafely. SQL injection means data supplied by a caller becomes part of the statement's instructions.

Keep the statement fixed and pass values separately through the driver's parameter-binding interface. For sqlite3, each `?` marks one value position:

```python
# Partial call; connection and QUERY are defined in the full module.
rows = connection.execute(QUERY, (tenant_id, min_tokens, limit)).fetchall()
```

`execute` receives SQL and a tuple of three values. The tuple's order matches the placeholders: tenant, minimum, limit. It returns a cursor, which exposes the query's result; `fetchall()` collects the result rows into a Python list of tuples. SQL NULL becomes Python None. The bound malicious tenant remains one literal value; no fixture tenant matches it, so the result is empty. Do not add SQL quote characters around a placeholder.

Binding values does not choose table names or sort directions. `ORDER BY ?` would bind a value expression, not safely substitute a requested column identifier. Keep our sort fixed. If a later feature permits sort choices, select among explicitly allowed statement fragments rather than interpolating arbitrary request text. A PostgreSQL driver may use a different marker style; sqlite3's `?` syntax is not a universal Python database API syntax.

We also validate minimum and limit before calling the database. In SQLite a negative LIMIT means no upper bound, which contradicts this function's promise of a small response. We require an integer from 1 through 100, and reject booleans even though Python treats them as integer subclasses. Binding prevents instruction injection; validation enforces the application's accepted values. Neither mechanism authenticates the tenant.

## 3.1.1.8 Complete runnable example

Save `select_lesson.py`. The fixture helper constructs a private in-memory database for this experiment, inserts the seven rows with bound values, commits setup, and returns the connection. A primary key prevents duplicate document IDs; NOT NULL rejects missing tenant, title, and state values. The token CHECK rejects negative known counts but permits NULL, which we intentionally need for document 5. This is a teaching fixture, not a production schema or migration policy.

`ready_documents` contains the fixed query we derived. The alias names its third output column; the WHERE condition still refers to the stored `tokens` name. PostgreSQL does not make select-list output aliases available in WHERE, so refer to the original column there. We keep every filter and ordering decision visible rather than constructing query strings from optional fragments.

```python file=select_lesson.py
import sqlite3
from contextlib import closing

FIXTURE = [
    (1, "acme", "Guide", "ready", 120),
    (2, "acme", "Draft", "pending", 0),
    (3, "other", "Guide", "ready", 40),
    (4, "acme", "Retry", "failed", 80),
    (5, "acme", "Notes", "ready", None),
    (6, "acme", "Guide", "ready", 200),
    (7, "other", "Broken", "failed", 5),
]

QUERY = """
SELECT doc_id, title, tokens AS input_tokens
FROM documents
WHERE tenant_id = ? AND state = 'ready' AND tokens >= ?
ORDER BY doc_id
LIMIT ?
"""


def create_fixture(*, reverse=False):
    connection = sqlite3.connect(":memory:", autocommit=False)
    try:
        connection.execute("""
            CREATE TABLE documents (
                doc_id INTEGER PRIMARY KEY,
                tenant_id TEXT NOT NULL,
                title TEXT NOT NULL,
                state TEXT NOT NULL,
                tokens INTEGER CHECK (tokens >= 0)
            )
        """)
        values = list(reversed(FIXTURE)) if reverse else FIXTURE
        connection.executemany("INSERT INTO documents VALUES (?, ?, ?, ?, ?)", values)
        connection.commit()
        return connection
    except BaseException:
        connection.close()
        raise


def ready_documents(connection, tenant_id, min_tokens=100, limit=20):
    if not isinstance(tenant_id, str) or not tenant_id:
        raise ValueError("tenant_id must be a nonempty string")
    if type(min_tokens) is not int or min_tokens < 0:
        raise ValueError("min_tokens must be a nonnegative integer")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 through 100")
    return connection.execute(QUERY, (tenant_id, min_tokens, limit)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        for row in ready_documents(database, "acme"):
            print(*row, sep=" | ")
```

The schema allows an unknown token count, so `None` in the Python fixture is intentional. `executemany` runs the same insert with each row's bound values. The five question marks correspond to the five table columns, in the declared order. The helper closes the connection if setup fails, including cancellation-like BaseException paths, rather than returning a half-initialized fixture. Its `reverse` option is only a test aid for changing insertion order.

In the service function, the validation checks reject unsupported arguments before executing SQL. `type(value) is int` deliberately excludes booleans; tenant validation checks only the input's shape, not its authorization. The application supplies a tenant already established by its authentication and authorization boundary. In the demo, `closing` closes the connection when the block ends; it is not a transaction-commit context manager. Fixture setup has already committed.

Run the module without installing any package:

```bash
python3.13 select_lesson.py
```

Expected output:

```text
1 | Guide | 120
6 | Guide | 200
```

For tenant acme, min_tokens 100, and limit 20, the placeholders receive exactly those three values. The predicate excludes 2, 3, 4, 5, and 7 as traced earlier. Ordering places 1 before 6; the limit removes nothing because only two rows qualify. Fetching all is acceptable here because the function caps its result at 100 rows, and the selected fields are small fixture values. A row-count cap alone does not bound bytes if real titles or other selected payloads can be arbitrarily large.

## 3.1.1.9 Appendix: focused checks for the question we meant to ask

Save `test_select_lesson.py` beside the module. Each test gets a fresh in-memory database. `addCleanup` registers connection closure even if a later assertion fails. The cursor's `description` exposes output-column metadata, allowing the alias test to check both the values and the response shape. Seven invalid input variations share one test through `subTest`, which names each variation without making seven separate test methods.

These are real SQLite query tests, not a fake SQL parser. They establish this engine's observed behavior for the fixture. They do not prove PostgreSQL execution behavior, production tenant isolation, query plans, or performance. Reverse insertion order is an additional perturbation; the justification for stable output is the explicit unique-key ORDER BY, not an assumption that reversing inserts must otherwise change the result.

```python file=test_select_lesson.py
from contextlib import closing
import unittest
from select_lesson import create_fixture, ready_documents


class SelectTests(unittest.TestCase):
    def setUp(self):
        self.database = create_fixture()
        self.addCleanup(self.database.close)

    def query(self, sql, parameters=()):
        return self.database.execute(sql, parameters).fetchall()

    def test_projection_and_alias(self):
        cursor = self.database.execute(
            "SELECT doc_id, tokens AS input_tokens FROM documents WHERE doc_id = 1"
        )
        self.assertEqual([column[0] for column in cursor.description],
                         ["doc_id", "input_tokens"])
        self.assertEqual(cursor.fetchall(), [(1, 120)])

    def test_service_result(self):
        self.assertEqual(ready_documents(self.database, "acme"),
                         [(1, "Guide", 120), (6, "Guide", 200)])

    def test_threshold_is_inclusive(self):
        self.assertEqual(len(ready_documents(self.database, "acme", 120)), 2)
        self.assertEqual(ready_documents(self.database, "acme", 121),
                         [(6, "Guide", 200)])

    def test_no_match(self):
        self.assertEqual(ready_documents(self.database, "acme", 201), [])

    def test_other_tenant(self):
        self.assertEqual(ready_documents(self.database, "other", 0),
                         [(3, "Guide", 40)])

    def test_ungrouped_or_leaks_failed_other_tenant(self):
        actual = self.query("""
            SELECT doc_id FROM documents
            WHERE tenant_id = 'acme' AND state = 'ready' OR state = 'failed'
            ORDER BY doc_id
        """)
        self.assertEqual(actual, [(1,), (4,), (5,), (6,), (7,)])

    def test_grouped_or_preserves_tenant_filter(self):
        actual = self.query("""
            SELECT doc_id FROM documents
            WHERE tenant_id = 'acme' AND (state = 'ready' OR state = 'failed')
            ORDER BY doc_id
        """)
        self.assertEqual(actual, [(1,), (4,), (5,), (6,)])
        self.assertEqual(actual, self.query("""
            SELECT doc_id FROM documents
            WHERE tenant_id = 'acme' AND state IN ('ready', 'failed')
            ORDER BY doc_id
        """))

    def test_missing_value_needs_is_null(self):
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE tokens = NULL"), [])
        self.assertEqual(self.query("SELECT doc_id FROM documents WHERE tokens IS NULL"),
                         [(5,)])
        self.assertEqual(self.query("""
            SELECT doc_id FROM documents
            WHERE tenant_id = 'acme' AND tokens <> 0 ORDER BY doc_id
        """), [(1,), (4,), (6,)])

    def test_distinct_changes_output_identity(self):
        sql = "FROM documents WHERE tenant_id = 'acme' AND state = 'ready'"
        self.assertEqual(self.query("SELECT title " + sql + " ORDER BY doc_id"),
                         [("Guide",), ("Notes",), ("Guide",)])
        self.assertEqual(self.query("SELECT DISTINCT title " + sql + " ORDER BY title"),
                         [("Guide",), ("Notes",)])

    def test_range_and_title_pattern(self):
        self.assertEqual(self.query("""
            SELECT doc_id, tokens + 10 AS planned_tokens FROM documents
            WHERE tenant_id = ? AND title LIKE ?
              AND tokens BETWEEN ? AND ? ORDER BY doc_id
        """, ("acme", "Gui%", 120, 200)), [(1, 130), (6, 210)])

    def test_bound_value_cannot_change_predicate(self):
        self.assertEqual(ready_documents(self.database, "acme' OR 1=1 --", 0), [])
        self.assertEqual(len(ready_documents(self.database, "acme")), 2)

    def test_explicit_order_and_limit(self):
        with closing(create_fixture(reverse=True)) as database:
            self.assertEqual(ready_documents(database, "acme", limit=1),
                             [(1, "Guide", 120)])

    def test_invalid_boundaries_rejected(self):
        for options in ({"limit": 0}, {"limit": -1}, {"limit": 101},
                        {"limit": True}, {"min_tokens": -1},
                        {"min_tokens": True}, {"tenant_id": ""}):
            with self.subTest(options=options):
                arguments = {"tenant_id": "acme", **options}
                with self.assertRaises(ValueError):
                    ready_documents(self.database, **arguments)


if __name__ == "__main__":
    unittest.main()
```

```bash
python3.13 -m unittest -v test_select_lesson
```

Expected result: thirteen passing test methods. The intentionally incorrect query is expected to return document 7; that test preserves evidence of the failure mechanism rather than treating the leak as correct application behavior. The next test verifies that grouping and IN both return only the intended acme documents.

## 3.1.1.10 Reconstruct the next query yourself

The customer changes the request: “Show my ready documents whose count is either from 100 through 150 inclusive or still missing. Return IDs and titles, largest ID first, at most ten rows.” Write the query before reading the solution. Predict its output for our seven documents.

**Solution:**

```sql
SELECT doc_id, title
FROM documents
WHERE tenant_id = 'acme'
  AND state = 'ready'
  AND ((tokens >= 100 AND tokens <= 150) OR tokens IS NULL)
ORDER BY doc_id DESC
LIMIT 10;
```

`DESC` asks for descending order, so the result is `(5, 'Notes')` followed by `(1, 'Guide')`. Document 1 meets both inclusive bounds. Document 5 enters through IS NULL. Document 6 is too large. The status and ownership requirements remain outside the OR group, so neither can be bypassed by a missing count. The limit of ten does not change these two rows.

For a smaller challenge, remove `doc_id` from the original ready-page output and return unique title values. Will that still be a list of documents?

**Solution:** it will be a list of title values. With the original threshold, both qualifying documents are Guide, so `SELECT DISTINCT title` produces one row. Use `ORDER BY title` if you need that value list sorted. If the customer needs both documents, keep their IDs and preserve both rows instead of deduplicating their labels.

Finally, adapt the Python function to accept the range's lower and upper bounds while preserving the “include unknown counts” branch. What belongs in SQL, and what belongs in validation?

**Solution:** keep the SQL structure fixed, group the range and IS NULL branch, and bind both range values alongside the trusted tenant and limit. Validate nonnegative integer bounds, lower no greater than upper, and the existing limit policy. A reversed range should be rejected as an invalid request rather than silently converted to an empty answer. Changing the count logic must not move the tenant condition inside an optional branch. Re-run the document-7 leak case as well as exact-boundary and missing-value cases.

A useful query begins with a precise question about which records qualify and which values the caller needs. When those decisions stay separate and visible, an ordinary SELECT becomes something you can explain, test, and defend when the request changes.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Querying a Table](https://www.postgresql.org/docs/18/tutorial-select.html) and [SELECT](https://www.postgresql.org/docs/18/sql-select.html). Support select lists, aliases, logical filtering, duplicate handling, ordering, limits, and the restriction on using output aliases in WHERE. PostgreSQL was researched, not executed; this page deliberately uses version 18 documentation rather than an unpinned current-version URL.
- PostgreSQL Global Development Group, [PostgreSQL 18: Lexical Structure](https://www.postgresql.org/docs/18/sql-syntax-lexical.html) and [Comparison Functions and Operators](https://www.postgresql.org/docs/18/functions-comparison.html), and [Pattern Matching](https://www.postgresql.org/docs/18/functions-matching.html#FUNCTIONS-LIKE). Support string/identifier syntax, operator priority, comparisons/ranges, LIKE patterns, and scalar NULL/IS NULL behavior under ordinary settings. PostgreSQL's optional transform_null_equals compatibility setting is not assumed.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). The placeholder, type-conversion, cursor, transaction-control, and connection sections support the runnable Python API and its binding/closure behavior. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance changes.
- SQLite project, [SELECT](https://www.sqlite.org/lang_select.html) and [LIKE expressions](https://www.sqlite.org/lang_expr.html#like). Support this experiment's filtering, duplicate, ordering, and LIMIT semantics, including SQLite's negative-limit behavior. Local engine tested: SQLite 3.45.1. The fixture tests provide evidence for the particular data and queries shown here.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the two rows shown. All 13 unittest methods passed, including seven invalid-input subcases within one method. Every one of the 13 fenced SQL examples was executed against the fixture and compared with its expected rows; additional experiments checked negative LIMIT, default ASCII LIKE case behavior, nullable counts, and rejection of a negative count. All primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior was verified through version 18 documentation, not server execution. Database-wide authorization, production data types/collations, concurrent-request consistency, execution plans, throughput, and byte-level response limits were not tested.

Verified on: 2026-12-10
