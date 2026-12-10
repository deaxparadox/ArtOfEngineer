<a id="topic-3-1-2"></a>

# 3.1.2 GROUP BY and HAVING

The document list works. Now the customer wants a dashboard: how many documents are ready, pending, or failed, and how much measured text does each status contain? Returning every document and counting in the browser would work for our tiny fixture. As the import grows, it transfers detail the dashboard does not need and makes every consumer rebuild the same summary logic.

The database already holds the rows. We can ask it to combine related rows into a smaller result, but first we must decide what one dashboard row means. A ready-status row represents several documents; its count, total, and average need not describe the same population when some measurements are missing.

**Scope:** [3.1.2 GROUP BY and HAVING](README.md#topic-3-1-2): aggregation, group identity and granularity, input versus group filtering, counts/totals/means, absent measurements, empty input, distinct and conditional counts, and a parameterized status summary. Joins and subqueries continue in [3.1.3](README.md#topic-3-1-3) and [3.1.4](README.md#topic-3-1-4). This separate file preserves the study-unit ID; writing it does not demonstrate mastery.

**Prerequisite and setup:** [3.1.1 SELECT and WHERE](QA-3.1.1-select-and-where.md#topic-3-1-1), especially row predicates, tenant filtering, NULL, output columns, and bound values. Runnable code uses CPython 3.13.11 with standard-library sqlite3, locally linked to SQLite 3.45.1. PostgreSQL semantics are researched against version 18 documentation, not executed on a PostgreSQL server. The hypothetical document fixture is unchanged from 3.1.1; no model or remote service is contacted.

## 3.1.2.1 Let one result describe several documents

For tenant acme, our original table contains these five documents:

| doc_id | title | state | tokens |
| --- | --- | --- | --- |
| 1 | Guide | ready | 120 |
| 2 | Draft | pending | 0 |
| 4 | Retry | failed | 80 |
| 5 | Notes | ready | NULL |
| 6 | Guide | ready | 200 |

The full fixture also contains other tenants' documents. Keep the tenant WHERE condition before building any customer summary. A total that includes another tenant is still a data leak even if it reveals counts rather than titles.

Begin with one question: how many rows belong to acme?

```sql
SELECT COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme';
```

The result is one row containing 5. `COUNT` is an aggregate function: it combines multiple input rows into a single result. In `COUNT(*)`, the star means count input rows, not return all their columns. Each of our five document rows contributes one, including document 5 whose token count is unknown.

We have changed the result's level of detail. The input has one row per document; this result has one row for all qualifying documents together. That level is often called the result's granularity or grain. Before adding more columns, ask whether their values can describe that entire group.

One overall count is useful, but the dashboard needs separate statuses. We could issue three separate queries with different state filters. That repeats the statement shape and requires another code edit whenever the set of states changes. The missing decision is a rule for placing each row into its status's group.

## 3.1.2.2 Build the status groups before counting them

`GROUP BY state` places rows with the same state value together. An aggregate in the select list then operates on each group independently:

```sql
SELECT state, COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
ORDER BY state;
```

Trace the membership, rather than treating GROUP BY as a command that magically produces a count:

```text
acme rows: 1 2 4 5 6
             |
             v
state=failed  -> [4]     -> COUNT(*) = 1
state=pending -> [2]     -> COUNT(*) = 1
state=ready   -> [1,5,6] -> COUNT(*) = 3
```

Document 1 starts the ready group. Document 2 belongs to another group, pending. Document 4 starts failed. When documents 5 and 6 arrive in this conceptual trace, they join ready rather than creating new ready groups. Membership, not adjacency in the table, determines the result. This is a model for reasoning about the answer, not a promise that the engine uses a Python dictionary or visits rows in ID order.

Our output has three rows: `(failed, 1)`, `(pending, 1)`, and `(ready, 3)`. `state` names a property shared by every row in its group; COUNT describes the group's size. ORDER BY supplies the requested display order. GROUP BY alone does not promise to sort its output.

The counts add to five because every filtered document belongs to exactly one state group here. That gives a useful consistency check. It would count attempts instead of documents if the input table contained one row per processing attempt. An aggregate counts the rows you actually feed it; a label such as “documents” cannot correct the wrong input grain.

**Try it:** add `doc_id` to GROUP BY alongside state. Would ready still have a count of three?

**Answer:** no. Each distinct `(state, doc_id)` pair becomes a group. Our unique IDs separate the ready documents into three one-row groups. Adding a grouping column changes the question, even when the SQL remains valid.

## 3.1.2.3 Add totals without hiding the missing measurement

The next dashboard column is token volume. For ready documents, the values are 120, NULL, and 200. Their known sum is 320. We also need to expose that only two of the three documents have measurements:

```sql
SELECT state,
       COUNT(*) AS documents,
       COUNT(tokens) AS measured,
       SUM(tokens) AS known_tokens,
       AVG(tokens) AS mean_measured_tokens
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
ORDER BY state;
```

The local result is:

| state | documents | measured | known_tokens | mean_measured_tokens |
| --- | --- | --- | --- | --- |
| failed | 1 | 1 | 80 | 80.0 |
| pending | 1 | 1 | 0 | 0.0 |
| ready | 3 | 2 | 320 | 160.0 |

`COUNT(tokens)` counts non-NULL token values. It counts the pending document's zero, because zero is present. `SUM(tokens)` adds the present values, and `AVG(tokens)` computes their arithmetic mean: ready's 320 divided by two measured documents is 160. `MIN(tokens)` and `MAX(tokens)` similarly give the smallest and largest present counts, 120 and 200 for ready.

The three-document count and two-measurement count are not contradictory. They answer different questions. Calling 320 “all ready tokens” without qualification would hide an unknown contribution; we name it known_tokens. Because fixture counts are nonnegative, it is a lower bound on total volume if the missing measurement later becomes a valid count. It is not a complete billing figure.

A tempting replacement for AVG is SUM divided by COUNT(*). That gives an average per document only if the policy treats missing measurements as zero; it does not reproduce the average of measured documents. Even arithmetic representation needs care: SQLite integer division can truncate, so raw `320 / 3` is not a portable way to request a fractional mean. Use the aggregate whose population matches the question and verify numeric types for the production engine.

**Try it:** another ready document arrives with a missing count. Predict the five ready-summary values.

**Answer:** ready now has four documents, two measured, known sum 320, and measured mean 160. Adding an unmeasured document changes the document count but adds no numeric observation to SUM or AVG. The dashboard should expose that worsening measurement coverage rather than invent a zero.

## 3.1.2.4 Filter groups only after their size exists

The customer wants to hide statuses represented by fewer than two documents. That rule depends on a group's count. Trying to place it in WHERE creates a circular question: which rows should enter the count, based on the count that has not yet been formed?

This is deliberately invalid in our SQL engines:

```sql
SELECT state, COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme' AND COUNT(*) >= 2
GROUP BY state;
```

The same query level's aggregate cannot be used in its WHERE predicate. SQLite rejects this with an OperationalError; PostgreSQL also disallows this aggregate placement. A separate inner query can compute a value used by an outer WHERE, but that is a different structure taught in 3.1.4.

`HAVING` supplies the stage we need: it filters the grouped result according to each group's properties.

```sql
SELECT state, COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
HAVING COUNT(*) >= 2
ORDER BY state;
```

Only `(ready, 3)` remains. WHERE first excludes the other tenant's rows. GROUP BY forms failed, pending, and ready groups. HAVING rejects the two size-one groups and retains the size-three group. It does not remove individual ready documents; all three ready rows still contribute to the group's count and other aggregates.

```text
FROM documents -> all seven fixture rows
       |
       v
WHERE acme -> five rows
       |
       v
GROUP BY state -> three groups
       |
       v
HAVING count >= 2 -> one group: ready
       |
       v
SELECT summaries -> ORDER BY -> response
```

A HAVING condition need not contain an aggregate: a condition on a group key can also be valid. The important distinction is what it filters. Put ordinary input restrictions such as the tenant in WHERE so the intended input population is explicit. Do not assume the clause order forces a particular physical execution plan.

## 3.1.2.5 See why moving a condition changes the answer

Suppose the customer asks about statuses with at least 150 known tokens. Two plausible queries differ by one clause, but their meanings diverge:

```sql
SELECT state, COUNT(*) AS documents, SUM(tokens) AS known_tokens
FROM documents
WHERE tenant_id = 'acme' AND tokens >= 150
GROUP BY state
ORDER BY state;
```

This first query retains only document 6 before grouping. The result is `(ready, 1, 200)`. It answers “summarize documents individually large enough to pass 150,” not “find statuses whose combined volume reaches 150.” Document 1's 120 was removed, even though it should contribute to the ready group's total in the second question.

```sql
SELECT state, COUNT(*) AS documents, SUM(tokens) AS known_tokens
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
HAVING SUM(tokens) >= 150
ORDER BY state;
```

Now ready produces `(ready, 3, 320)`. Its combined known volume reaches the threshold, so its complete group survives. Failed's 80 and pending's zero do not reach it. This small fixture gives us a counterexample to the belief that WHERE and HAVING are interchangeable filters.

If the dashboard instead requires complete measurements, add a group condition `COUNT(tokens) = COUNT(*)`. That checks whether every member contributed a measured value. In our fixture it rejects ready, while failed and pending pass. Combine that condition with a volume threshold only if both are part of the product requirement; hiding incomplete groups also hides work the operator may need to investigate.

## 3.1.2.6 Keep labels consistent with the group identity

The dashboard designer asks for a title next to each status count. Which title should label ready: Guide or Notes? Returning a plain title alongside a status-level count has no unambiguous meaning because that group's documents have different titles.

For this query, PostgreSQL rejects a selected title that is neither grouped nor aggregated; state alone does not determine title. SQLite permits a bare column, a selected input column outside those categories, and may choose an input value for it. That permissiveness is not a portable or meaningful status-label policy. Adding ORDER BY title afterward does not make it choose the title you intended from inside the group.

One repair is to change the dashboard to one row per status and title:

```sql
SELECT state, title, COUNT(*) AS documents
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state, title
ORDER BY state, title;
```

The output is failed/Retry/1, pending/Draft/1, ready/Guide/2, and ready/Notes/1. This query is valid, but it changes ready from one summary row to two. Adding every complained-about column to GROUP BY can repair syntax while silently changing the report's grain. If the product needs one row per status, keep its label at that level instead.

The same issue appears across tenants. An internal operator report may group by `(tenant_id, state)` to keep customer/status pairs separate. Grouping by state alone over the full table would merge acme's ready documents with other's ready document. The paired key is one combined identity, not “first group by tenant, then forget it while grouping by state.” Such a cross-tenant report requires its own authorization; this lesson's customer-facing function stays restricted to one trusted tenant.

The operator query makes the paired key explicit:

```sql
SELECT tenant_id, state, COUNT(*) AS documents
FROM documents
GROUP BY tenant_id, state
ORDER BY tenant_id, state;
```

For this fixture the counts are acme/failed/1, acme/pending/1, acme/ready/3, other/failed/1, and other/ready/1. It has five customer/status groups, compared with the three customer-restricted groups in our dashboard. The customer function does not expose this operator query.

If a grouping column can be NULL, rows with NULL in that key position group together; they do not disappear as they would under an ordinary `= NULL` filter. For example, two documents with missing token counts form one two-row group when grouping those rows by tokens. Our state key is NOT NULL, so the dashboard does not need an unknown-state category. The difference between grouping NULLs and comparing them is developed further in [3.1.6](README.md#topic-3-1-6).

`COUNT(DISTINCT title)` answers yet another question. Ready has three documents but two distinct non-NULL title values, Guide and Notes. It does not recover a document count if duplicate input rows appeared by mistake. Repeated labels are legitimate here; [3.1.3](README.md#topic-3-1-3) will explain how joining tables can multiply rows before they reach an aggregate.

## 3.1.2.7 Distinguish absent groups from absent measurements

A status group containing only document 5 exists: one document, zero measured counts, and no known numeric values to total or average.

```sql
SELECT COUNT(*) AS documents, COUNT(tokens) AS measured,
       SUM(tokens) AS known_tokens, AVG(tokens) AS mean_measured_tokens
FROM documents
WHERE doc_id = 5;
```

Its result is `(1, 0, NULL, NULL)`. SUM over no present values is NULL, not zero; AVG also has no numeric observations. A known zero, like pending's measurement, instead gives sum zero and mean zero. Missing and empty input need to remain distinguishable from measured emptiness.

Now query a tenant with no rows, without GROUP BY:

```sql
SELECT COUNT(*) AS documents, COUNT(tokens) AS measured,
       SUM(tokens) AS known_tokens, AVG(tokens) AS mean_measured_tokens
FROM documents
WHERE tenant_id = 'missing';
```

This aggregate query still produces one summary row: `(0, 0, NULL, NULL)`. Without grouping keys, the aggregate summarizes the whole filtered input, even when that input is empty. With `GROUP BY state`, the missing tenant produces no rows because there are no state groups to report. HAVING can also eliminate the single implicit group in an ungrouped aggregate query if its condition is not true.

A dashboard that always needs a ready, pending, and failed row cannot assume GROUP BY manufactures zero-count states. It needs a separately defined list of expected statuses and a way to combine it with observed counts, or application code that fills missing categories deliberately. Joining such a list is a natural next lesson; merely replacing a NULL total does not create a missing group.

For an overall tenant card, we may also want several counts over different subsets without losing the total. The aggregate FILTER clause restricts one aggregate's inputs while leaving the other aggregates' populations intact:

```sql
SELECT COUNT(*) AS all_documents,
       COUNT(*) FILTER (WHERE state = 'ready') AS ready_documents,
       COUNT(*) FILTER (WHERE tokens IS NULL) AS unmeasured_documents
FROM documents
WHERE tenant_id = 'acme';
```

The result is `(5, 3, 1)`. WHERE determines the shared five-row population. The first COUNT sees all five, the second only the three ready rows, and the third only document 5. Moving state = ready to the outer WHERE would turn the first count into three and destroy the intended denominator. FILTER is supported by the tested SQLite version and documented PostgreSQL version; other engines may use different conditional-aggregation syntax.

## 3.1.2.8 Build the callable summary from the derived query

We now have the full status-summary rule: filter one trusted tenant, group by state, compute document count and measurement coverage, then retain groups meeting a caller-supplied minimum size. The function's bound values should be the tenant and minimum group size, in that order. Grouping columns and SQL operators remain fixed.

The partial call is small because the SQL already expresses the mechanism:

```python
# Partial fragment; SUMMARY and the function appear below.
return connection.execute(SUMMARY, (tenant_id, min_documents)).fetchall()
```

`fetchall` collects one tuple per surviving group. A threshold of two gives `[('ready', 3, 2, 320, 160.0)]` in our SQLite experiment. The five positions mean state, document count, measured-document count, sum of known counts, and mean of known counts. Returning these together prevents a consumer from having to guess whether the total covers the whole group.

Save `group_lesson.py`. It is self-contained: its setup repeats the unchanged seven-row fixture so no earlier Python file is required. `create_fixture` opens a private in-memory database, defines the columns, binds the insert values, commits setup, and closes the connection if setup raises. The reverse option remains available for experiments, not as a production API requirement.

```python file=group_lesson.py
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

SUMMARY = """
SELECT state,
       COUNT(*) AS documents,
       COUNT(tokens) AS measured,
       SUM(tokens) AS known_tokens,
       AVG(tokens) AS mean_measured_tokens
FROM documents
WHERE tenant_id = ?
GROUP BY state
HAVING COUNT(*) >= ?
ORDER BY state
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


def status_summary(connection, tenant_id, min_documents=1):
    if not isinstance(tenant_id, str) or not tenant_id:
        raise ValueError("tenant_id must be a nonempty string")
    if type(min_documents) is not int or not 1 <= min_documents <= 1_000_000:
        raise ValueError("min_documents must be an integer from 1 through 1000000")
    return connection.execute(SUMMARY, (tenant_id, min_documents)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        for row in status_summary(database, "acme", min_documents=2):
            print(*row, sep=" | ")
```

The tenant shape check prevents blank/nonstring identifiers; it does not authorize access. The caller must supply an authorized tenant rather than trusting an arbitrary request field. The minimum-size check admits integers from one through one million and excludes booleans; this explicit teaching policy also prevents unsupported unbounded Python integers reaching the SQLite binding. Binding prevents these values from becoming SQL instructions. It does not repair an incorrect grouping key.

The demo's `closing` releases the connection when the block ends. It is not the transaction boundary; setup commits explicitly. SQL NULL becomes Python None, and the local mean is a Python float. PostgreSQL's AVG over integer input has a numeric result type, so a production adapter must define its Python/JSON serialization rather than assume this SQLite float representation. Numeric precision, sum overflow, and aggregate return types depend on the engine and input types; this small fixture is not a money-handling design.

Run with Python 3.13 and no installed packages:

```bash
python3.13 group_lesson.py
```

Expected output:

```text
ready | 3 | 2 | 320 | 160.0
```

The minimum of two rejects failed and pending after their summaries are computed. Raising it to three keeps ready; raising it to four removes it. A small grouped result does not imply little work: the engine may need to inspect many source rows and maintain many groups. Hash aggregation stores group state in a lookup structure; sort-based aggregation organizes rows by key first. The chosen plan, memory use, and any disk spill, where intermediate data is written to temporary files, depend on the database and workload. We have not measured these on the seven-row fixture. [3.3.4](README.md#topic-3-3-4) develops plan inspection; materializing summaries also introduces freshness and maintenance decisions beyond this query.

## 3.1.2.9 Appendix: verify populations, not just formatted output

Save `test_group_lesson.py` beside the module. The suite exercises a real SQLite engine with a fresh fixture per test and closes each connection through unittest's cleanup registration. Its intentionally invalid WHERE query must raise; a silent empty result would not be acceptable failure behavior. Six invalid-argument variations use subTest within one test method, so the suite has seventeen methods, not twenty-two separately discovered tests.

The main tests check exact row membership and all returned metrics. Smaller queries isolate the reasons for those results: distinct titles differ from document IDs, grouped empty input differs from an ungrouped aggregate, and FILTER retains the overall denominator. Other-tenant rows are present specifically so tenant mixing cannot hide behind a one-customer fixture.

```python file=test_group_lesson.py
import sqlite3
import unittest
from group_lesson import create_fixture, status_summary


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.database = create_fixture()
        self.addCleanup(self.database.close)

    def query(self, sql, values=()):
        return self.database.execute(sql, values).fetchall()

    def test_all_statuses(self):
        self.assertEqual(status_summary(self.database, "acme"), [
            ("failed", 1, 1, 80, 80.0),
            ("pending", 1, 1, 0, 0.0),
            ("ready", 3, 2, 320, 160.0),
        ])

    def test_having_keeps_large_group(self):
        self.assertEqual(status_summary(self.database, "acme", 2),
                         [("ready", 3, 2, 320, 160.0)])

    def test_group_threshold_boundary(self):
        self.assertEqual(len(status_summary(self.database, "acme", 3)), 1)
        self.assertEqual(status_summary(self.database, "acme", 4), [])

    def test_tenant_filter_precedes_grouping(self):
        self.assertEqual(status_summary(self.database, "other"), [
            ("failed", 1, 1, 5, 5.0), ("ready", 1, 1, 40, 40.0)])
        self.assertEqual(status_summary(self.database, "other", 2), [])

    def test_bound_tenant_cannot_inject_sql(self):
        self.assertEqual(status_summary(self.database, "acme' OR 1=1 --"), [])

    def test_measured_values_and_extremes(self):
        self.assertEqual(self.query("""
            SELECT COUNT(*), COUNT(tokens), SUM(tokens), AVG(tokens),
                   MIN(tokens), MAX(tokens)
            FROM documents WHERE tenant_id='acme' AND state='ready'
        """), [(3, 2, 320, 160.0, 120, 200)])

    def test_all_unknown_is_not_zero(self):
        self.assertEqual(self.query("""
            SELECT COUNT(*), COUNT(tokens), SUM(tokens), AVG(tokens)
            FROM documents WHERE doc_id=5
        """), [(1, 0, None, None)])

    def test_empty_ungrouped_input_still_has_summary_row(self):
        self.assertEqual(self.query("""
            SELECT COUNT(*), COUNT(tokens), SUM(tokens), AVG(tokens)
            FROM documents WHERE tenant_id='missing'
        """), [(0, 0, None, None)])

    def test_empty_grouped_input_has_no_groups(self):
        self.assertEqual(status_summary(self.database, "missing"), [])

    def test_where_and_having_change_different_populations(self):
        self.assertEqual(self.query("""
            SELECT state, COUNT(*), SUM(tokens) FROM documents
            WHERE tenant_id='acme' AND tokens >= 150
            GROUP BY state ORDER BY state
        """), [("ready", 1, 200)])
        self.assertEqual(self.query("""
            SELECT state, COUNT(*), SUM(tokens) FROM documents
            WHERE tenant_id='acme' GROUP BY state
            HAVING SUM(tokens) >= 150 ORDER BY state
        """), [("ready", 3, 320)])

    def test_distinct_titles_are_not_document_count(self):
        self.assertEqual(self.query("""
            SELECT COUNT(*), COUNT(DISTINCT title) FROM documents
            WHERE tenant_id='acme' AND state='ready'
        """), [(3, 2)])

    def test_composite_group_key_separates_tenants(self):
        self.assertEqual(self.query("""
            SELECT tenant_id, state, COUNT(*) FROM documents
            GROUP BY tenant_id, state ORDER BY tenant_id, state
        """), [("acme", "failed", 1), ("acme", "pending", 1),
               ("acme", "ready", 3), ("other", "failed", 1),
               ("other", "ready", 1)])

    def test_aggregate_filter_keeps_other_denominators(self):
        self.assertEqual(self.query("""
            SELECT COUNT(*), COUNT(*) FILTER (WHERE state='ready'),
                   COUNT(*) FILTER (WHERE tokens IS NULL)
            FROM documents WHERE tenant_id='acme'
        """), [(5, 3, 1)])

    def test_same_query_aggregate_is_invalid_in_where(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.query("""
                SELECT state, COUNT(*) FROM documents
                WHERE tenant_id='acme' AND COUNT(*) >= 2 GROUP BY state
            """)

    def test_adding_title_changes_group_granularity(self):
        self.assertEqual(self.query("""
            SELECT state, title, COUNT(*) FROM documents
            WHERE tenant_id='acme' GROUP BY state, title ORDER BY state, title
        """), [("failed", "Retry", 1), ("pending", "Draft", 1),
               ("ready", "Guide", 2), ("ready", "Notes", 1)])

    def test_null_group_keys_share_one_group(self):
        self.database.execute(
            "INSERT INTO documents VALUES (8, 'acme', 'New', 'ready', NULL)"
        )
        self.assertEqual(self.query("""
            SELECT tokens, COUNT(*) FROM documents
            WHERE tokens IS NULL GROUP BY tokens
        """), [(None, 2)])

    def test_invalid_summary_arguments(self):
        for options in ({"min_documents": 0}, {"min_documents": -1},
                        {"min_documents": True}, {"min_documents": 1_000_001},
                        {"tenant_id": ""}, {"tenant_id": None}):
            with self.subTest(options=options):
                with self.assertRaises(ValueError):
                    status_summary(self.database, **{"tenant_id": "acme", **options})


if __name__ == "__main__":
    unittest.main()
```

```bash
python3.13 -m unittest -v test_group_lesson
```

Expected result: seventeen passing test methods. These checks establish the reported SQLite behavior and application query policy. They do not establish PostgreSQL execution, deployment authorization, concurrent-request consistency, or large-table cost.

## 3.1.2.10 Reason through the next dashboard request

First change only one condition: return acme statuses with at least two documents and at least one missing measurement. Predict the result before writing SQL.

**Solution:**

```sql
SELECT state, COUNT(*) AS documents, COUNT(tokens) AS measured
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
HAVING COUNT(*) >= 2 AND COUNT(tokens) < COUNT(*)
ORDER BY state;
```

Only `(ready, 3, 2)` qualifies. Every known measurement contributes to COUNT(tokens); the document with NULL contributes only to COUNT(*). Their difference is one missing measurement. Pending's known zero does not create a measurement gap.

For a second exercise, the report now requires every document in a displayed group to be measured and the known group total to be at least 50. Which status survives, and which clause expresses each requirement?

**Solution:**

```sql
SELECT state, COUNT(*) AS documents, SUM(tokens) AS known_tokens
FROM documents
WHERE tenant_id = 'acme'
GROUP BY state
HAVING COUNT(tokens) = COUNT(*) AND SUM(tokens) >= 50
ORDER BY state;
```

Failed survives as `(failed, 1, 80)`. Ready reaches the volume threshold but fails completeness; pending has complete measurement but only zero known tokens. Moving `tokens IS NOT NULL` into WHERE would delete missing documents before counting and make ready look complete by changing its population. That would answer another question.

Finally, compute one measured mean for all of acme. A developer averages the three status means: `(80 + 0 + 160) / 3 = 80`. Is that the overall document-level mean?

**Solution:** no. The ready mean represents two measured documents; each other mean represents one. Give them those weights: `(80 * 1 + 0 * 1 + 160 * 2) / (1 + 1 + 2) = 100`. Equivalently, add the known sums and divide by the measured counts: `(80 + 0 + 320) / 4`. A direct ungrouped AVG(tokens) over acme's rows returns 100 in this fixture. Do not weight by all five documents, because one has no measurement. Combining summaries requires carrying the denominator that gives each mean its meaning; averaging already-rounded displayed means can also lose accuracy.

A grouped report is a deliberate change in what one row represents. Keep that identity, the input population, and each metric's denominator visible, and WHERE and HAVING become precise tools for expressing the report rather than interchangeable places to put a condition.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Aggregate Functions tutorial](https://www.postgresql.org/docs/18/tutorial-agg.html) and [Table Expressions: GROUP BY and HAVING](https://www.postgresql.org/docs/18/queries-table-expressions.html#QUERIES-GROUP). Support row-to-group reasoning, group granularity, grouped select-list rules, and WHERE versus HAVING. PostgreSQL semantics were researched against version 18; no PostgreSQL server was executed.
- PostgreSQL Global Development Group, [PostgreSQL 18: Aggregate Functions reference](https://www.postgresql.org/docs/18/functions-aggregate.html). Supports COUNT, SUM, AVG, MIN/MAX, NULL/empty-input behavior, and PostgreSQL's aggregate result types. Weighted recombination of means is derived from this lesson's concrete counts and sums.
- SQLite project, [Built-in Aggregate Functions](https://www.sqlite.org/lang_aggfunc.html) and [SELECT](https://www.sqlite.org/lang_select.html). Support the tested COUNT/DISTINCT/FILTER behavior, NULL treatment, grouped versus ungrouped results, SQLite's bare-column extension, and aggregate numeric limitations. Local engine tested: SQLite 3.45.1; no recent optional aggregate functions are required.
- PostgreSQL Global Development Group, [PostgreSQL 18: work_mem](https://www.postgresql.org/docs/18/runtime-config-resource.html#GUC-WORK-MEM) and [Hash aggregation planning](https://www.postgresql.org/docs/18/runtime-config-query.html#GUC-ENABLE-HASHAGG). Support the brief discussion of aggregation plans, operation memory, and temporary-file use; no plan or resource benchmark was run.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). Supports parameter binding, cursor results, SQL NULL conversion, and connection/transaction behavior used in the runnable experiment. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the displayed ready summary. All 17 unittest methods passed, including six invalid-argument subcases within one method. All 14 fenced SQL examples were checked: 13 matched expected results and the deliberately invalid same-level WHERE aggregate was rejected as expected. Additional experiments checked integer division, the overall weighted mean, HAVING on an implicit empty-input group, and the effect of another unmeasured ready document. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior was verified through version 18 documentation, not server execution. Production authorization, concurrent-request consistency, large-table plans, memory/disk usage, throughput, numeric overflow boundaries, and adapter serialization were not tested.

Verified on: 2026-12-10
