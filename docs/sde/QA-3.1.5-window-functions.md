<a id="topic-3-1-5"></a>

# 3.1.5 Window functions

The document dashboard has correct totals, but the next request needs both the details and their context: show every document beside its customer's total, mark the largest documents, and show how measured volume accumulates through the list. GROUP BY gives the total by collapsing documents into a summary row. Joining the summary back would work, but it becomes cumbersome as the page adds ranks, previous values, and moving averages.

We need calculations that can look beyond the current document while keeping that document's row. The difficult part is deciding which other rows each calculation may see. A missing tenant boundary, a tied score, or an unnoticed default frame can produce a plausible answer to the wrong question.

**Scope:** [3.1.5 Window functions](README.md#topic-3-1-5): OVER and partitions, ranking and ties, filtering window results, ordered frames, running/moving aggregates, ROWS/RANGE/GROUPS, LAG/LEAD, frame-sensitive value functions, named windows, and input-grain correctness. Missing-value logic is developed further in [3.1.6](README.md#topic-3-1-6). This separate study-unit file preserves the roadmap ID and does not establish mastery.

**Prerequisites and setup:** [3.1.2 Aggregation](QA-3.1.2-group-by-and-having.md#topic-3-1-2), [3.1.3 Join multiplicity](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3), and [3.1.4 CTE staging](QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4). Executable examples use CPython 3.13.11, standard-library sqlite3, and SQLite 3.45.1 on Linux. PostgreSQL behavior is researched against version 18 documentation, not server-tested. All data is hypothetical local document-service data.

## 3.1.5.1 Keep the document and add its group's context

Retain the tenant-local document/job fixture from 3.1.4 and add Sibling 12, another acme document with 40 tokens and parent 5. This intentional tie will expose several choices that unique values would hide. Acme now has six documents:

| doc_id | title | tokens |
| --- | --- | --- |
| 1 | Guide | 120 |
| 2 | Draft | 0 |
| 5 | Notes | NULL |
| 8 | Revision | 40 |
| 11 | Appendix | 20 |
| 12 | Sibling | 40 |

Their known token total is 220; five counts are measured. Other still has Private 1 with 900 tokens and Secret 9 with 50. Document IDs are unique only within a tenant. Counts are supplied by the fixture, not measured by a tokenizer in this lesson.

An ordinary aggregate produces one row per tenant:

```sql
SELECT tenant_id, SUM(tokens) AS known_tokens
FROM documents
GROUP BY tenant_id
ORDER BY tenant_id;
```

It returns `(acme,220)` and `(other,950)`. That is the correct grain for a summary, but the document titles and IDs are gone. Adding OVER changes how SUM is used:

```sql
SELECT tenant_id, doc_id, tokens,
       SUM(tokens) OVER (PARTITION BY tenant_id) AS tenant_known_tokens
FROM documents
ORDER BY tenant_id, doc_id;
```

The result still contains eight document rows. Each acme row carries 220 in the last column; each other row carries 950. The NULL token value for Notes stays NULL even though the neighboring summary is known. We have added context without replacing individual records with a group row.

A window function calculates using rows related to the current result row. OVER introduces that relationship. PARTITION BY divides the input into independent partitions, sets of rows sharing the specified key. Here a tenant's rows form one partition. No row in acme's partition contributes to other's sum.

This is not a promise to restore original table identity after every query. A window preserves the rows it receives at this query level. If FROM already produced duplicated join rows, those duplicates remain; if GROUP BY already produced summary rows, the window operates on those summaries. We will investigate both cases after establishing the basic mechanism.

## 3.1.5.2 Give ordering a purpose and make ties explicit

The customer wants the largest documents first. ROW_NUMBER assigns a distinct sequence number within a partition's order. For a one-tenant query, WHERE selects that tenant, so an explicit partition clause is unnecessary:

```sql
SELECT doc_id, tokens,
       ROW_NUMBER() OVER (
           ORDER BY tokens DESC NULLS LAST, doc_id
       ) AS position,
       RANK() OVER (ORDER BY tokens DESC NULLS LAST) AS score_rank,
       DENSE_RANK() OVER (ORDER BY tokens DESC NULLS LAST) AS score_group
FROM documents
WHERE tenant_id = 'acme'
ORDER BY tokens DESC NULLS LAST, doc_id;
```

DESC orders largest counts first. NULLS LAST deliberately places unknown measurements after measured counts. The ID supplies a stable tie-breaker for ROW_NUMBER because it is unique inside this tenant. RANK and DENSE_RANK intentionally omit that ID so equal measured counts retain the same business rank.

| doc_id | tokens | position | score_rank | score_group |
| --- | --- | --- | --- | --- |
| 1 | 120 | 1 | 1 | 1 |
| 8 | 40 | 2 | 2 | 2 |
| 12 | 40 | 3 | 2 | 2 |
| 11 | 20 | 4 | 4 | 3 |
| 2 | 0 | 5 | 5 | 4 |
| 5 | NULL | 6 | 6 | 5 |

Read the tie row by row. Guide consumes position one. Revision and Sibling occupy positions two and three but share rank two. RANK then gives Appendix rank four because three rows precede it. DENSE_RANK gives Appendix three because only two distinct ordered value groups precede it. Rows equal under a window's ordering expressions are peers; the two 40-token documents are peers for score_rank, but their different IDs distinguish them for position.

A unique tie-breaker is useful for selecting a fixed number of rows. Adding it to RANK as well would destroy the score tie. Choose the ordering columns according to the requested meaning, not a rule that every window must use exactly the same list.

The ORDER BY inside OVER defines the calculation order. The final ORDER BY defines display order. Displaying this result by doc_id would rearrange rows without changing their assigned positions. Without a final ordering request, a window's order does not guarantee how the result is presented. IDs in this fixture are also not timestamps; an ID-ordered report is not a documented chronology of ingestion.

**Try it:** a page promises exactly two documents. Another promises every document in the two highest token-value groups. Which IDs belong on each page?

**Answer:** the exact two are 1 and 8 under our ID tie-breaker. The two highest groups include 1, 8, and 12. ROW_NUMBER <= 2 and DENSE_RANK <= 2 implement different products, even though both might be called “top two.”

## 3.1.5.3 Filter the rank at the query level where it exists

The tenant WHERE condition determines the rows available before window calculations. The same query level cannot use its ROW_NUMBER calculation in WHERE. Put the calculation in a CTE, then let an outer query filter its named result:

```sql
WITH numbered AS (
    SELECT doc_id, title, tokens,
           ROW_NUMBER() OVER (
               ORDER BY tokens DESC NULLS LAST, doc_id
           ) AS position
    FROM documents WHERE tenant_id = 'acme'
)
SELECT doc_id, title, tokens, position
FROM numbered
WHERE position <= 2
ORDER BY position;
```

The inner stage assigns six positions; the outer stage retains `(1,Guide,120,1)` and `(8,Revision,40,2)`. This uses the stage construction from 3.1.4. No same-level WHERE alias trick is needed, and the desired input population remains visible.

Filter placement also changes a statistic's meaning. If `tokens >= 40` is inside the window's input WHERE and we number by doc_id, only IDs 1, 8, and 12 exist for that calculation. Their positions are 1, 2, and 3. If we number all six acme documents first and then apply the same token filter outside, the remaining positions are 1, 4, and 6. The first numbers qualifying documents; the second preserves positions in the complete tenant list.

For an authorized operator query spanning tenants, use `PARTITION BY tenant_id` to restart ranking independently. Otherwise Private's 900 tokens would compete with acme's documents. Partitioning separates calculations; it does not authorize the caller to retrieve all partitions. The runnable customer functions filter their bound tenant before computing any window.

```text
FROM and joins -> WHERE chooses input rows
                         |
                         v
               GROUP BY / HAVING, if present
                         |
                         v
                 window calculations
                         |
                         v
              outer query can filter results
                         |
                         v
                   display ordering
```

This is a reasoning diagram for the query levels, not a guarantee of physical execution order. A planner can choose a different implementation while preserving the requested result.

## 3.1.5.4 Let the frame grow one row at a time

A partition identifies the broad set of related rows. A window frame identifies the portion used for the current row's frame-sensitive calculation. For a running known-token total, we want the beginning of the tenant's ID order through the current document:

```sql
SELECT doc_id, tokens,
       SUM(tokens) OVER (
           ORDER BY doc_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS known_so_far
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

ROWS describes positions in the window's logical order, not physical disk locations. UNBOUNDED PRECEDING starts at the partition's beginning; CURRENT ROW ends at the current position. The frame grows as that position advances:

| doc_id | frame's IDs | known_so_far |
| --- | --- | --- |
| 1 | 1 | 120 |
| 2 | 1, 2 | 120 |
| 5 | 1, 2, 5 | 120 |
| 8 | 1, 2, 5, 8 | 160 |
| 11 | 1, 2, 5, 8, 11 | 180 |
| 12 | 1, 2, 5, 8, 11, 12 | 220 |

Draft adds a known zero. Notes adds no measured number, so SUM's treatment of NULL leaves the known total unchanged. That does not establish Notes' true token count is zero; the column remains a cumulative known amount. If the initial frame contained only unknown values, SUM would be NULL until a measurement appeared.

An unordered `SUM(tokens) OVER (...)` covering the whole partition supplies the same total on each row. Adding an ordered frame deliberately turns it into an evolving total. Do not add ORDER BY merely as decoration when you intend a partition-wide aggregate.

## 3.1.5.5 Let ties expose the default frame

The running total above used an explicit ROWS frame and a unique order. An ordered aggregate without a frame uses a different default: RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW, including the current row's peers. Watch the two 40-token documents:

```sql
SELECT doc_id, tokens,
       SUM(tokens) OVER (
           ORDER BY tokens ASC NULLS LAST
       ) AS through_current_peers
FROM documents
WHERE tenant_id = 'acme'
ORDER BY tokens ASC NULLS LAST, doc_id;
```

The result in ascending token order is `(2,0,0)`, `(11,20,20)`, `(8,40,100)`, `(12,40,100)`, `(1,120,220)`, `(5,NULL,220)`. When the current value is 40, the frame contains both 40-token peers, plus the earlier 0 and 20. Both peer rows therefore show 100.

For a deterministic row-by-row accumulation in that value order, specify a ROWS frame and break the tie:

```sql
SELECT doc_id,
       SUM(tokens) OVER (
           ORDER BY tokens ASC NULLS LAST, doc_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS rowwise_total
FROM documents
WHERE tenant_id = 'acme'
ORDER BY tokens ASC NULLS LAST, doc_id;
```

Now Revision shows 60 and Sibling shows 100. The frame stops at each distinct ordered row. Without a tie-breaker, ROWS would still count positions, but which 40-token document occupied the earlier position would not be specified. Adding doc_id to a RANGE ordering would also change its peer definition; it is not a neutral fix when the product wants equal-score groups.

Three frame modes describe different boundaries:

| Mode | Meaning of an offset | Example question |
| --- | --- | --- |
| ROWS | ordered row positions | current and two preceding records |
| RANGE | ordering-value range | records within a supported value-distance band |
| GROUPS | peer-group positions | current and preceding equal-score groups |

For example, GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW with ORDER BY tokens considers the current peer group and the preceding peer group. At value 40 that includes the 20 group and both 40 rows, for sum 100. At value 120 it includes the 40 group and 120, for sum 200. Offset RANGE has engine/type restrictions; it is not a synonym for ROWS with another spelling.

A three-row frame does not mean three seconds, three calendar days, or three distinct scores. A time-window requirement needs a real time column, ordering and units appropriate to its engine, and a tested time-range expression. No elapsed-time window is implemented by this ID-ordered fixture.

## 3.1.5.6 Slide a small frame and keep its denominator visible

The operator next wants a local moving mean over the current document and the two preceding document rows. Use a bounded ROWS frame, then expose COUNT(tokens) over the same frame so the mean's population is explicit:

```sql
SELECT doc_id,
       AVG(tokens) OVER (
           ORDER BY doc_id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       ) AS recent_mean,
       COUNT(tokens) OVER (
           ORDER BY doc_id ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       ) AS measured_in_frame
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

At Guide, only one row exists in the frame, so the mean is 120 and the measured count is one. At Draft the mean is 60 over 120 and zero. At Notes, the frame has three document rows but only two measured values, so the mean remains 60.

Follow the frame as it moves beyond those first rows:

```text
current 8:   [2:0, 5:NULL, 8:40]   -> mean 20, measured 2
current 11:  [5:NULL, 8:40, 11:20] -> mean 30, measured 2
current 12:  [8:40, 11:20, 12:40]  -> mean 100/3, measured 3
```

The current row is included, making the full frame up to three positions rather than two. AVG ignores NULL measurements; it does not demand three observations before returning a result. A product that requires three measured observations must check that count explicitly. Comparing COUNT(*) with COUNT(tokens) distinguishes a full three-row frame from a fully measured one.

We use a mean over document measurements as an explanatory metric, not a production quality score. The last mean is a floating approximation in SQLite; the tests compare it with a tolerance rather than relying on a particular display rounding. PostgreSQL's aggregate return types can differ and need their own adapter/serialization policy.

## 3.1.5.7 Compare neighboring rows without confusing NULL with absence

LAG reads a value from a preceding ordered row, and LEAD reads a value from a following ordered row. Their default offset is one. An optional third argument supplies the value when that row does not exist:

```sql
SELECT doc_id, tokens,
       LAG(tokens, 1, -1) OVER (ORDER BY doc_id) AS previous_tokens,
       LEAD(tokens, 1, -1) OVER (ORDER BY doc_id) AS next_tokens
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

Here -1 is an illustrative boundary marker, not a valid count in the fixture. Guide has no preceding document, so its previous value is -1. Draft's next row is Notes, whose measurement is NULL; its next value remains NULL, not -1. Revision's previous value is likewise NULL because the preceding row exists but its stored count is missing. Sibling has no next row and receives -1.

Without that third argument, the no-row default is also NULL. To distinguish a missing neighbor from an existing unmeasured neighbor in a real response, carry its non-NULL document ID through another LAG/LEAD or expose an explicit boundary field. Replacing all NULL results with zero would hide both distinctions.

LAG and LEAD navigate the ordered partition, not the aggregate frame. Shrinking a ROWS frame to the current row does not stop LAG from seeing the preceding row. Ranking functions likewise do not use a running SUM frame to redefine their rank. Know which part of the window definition each function uses.

A difference such as current tokens minus LAG(tokens) describes adjacent documents in the chosen order. It is not an event-time rate, and a missing count makes that arithmetic unknown. Changing the ordering changes the neighbor and therefore the interpretation.

## 3.1.5.8 Make LAST_VALUE look as far as the question requires

The page also asks for the last document's measured count next to every document. LAST_VALUE sounds sufficient, but it reads the last value of the current frame, not automatically the end of the entire partition:

```sql
SELECT doc_id,
       LAST_VALUE(tokens) OVER (ORDER BY doc_id) AS default_last,
       LAST_VALUE(tokens) OVER (
           ORDER BY doc_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
       ) AS partition_last
FROM documents
WHERE tenant_id = 'acme'
ORDER BY doc_id;
```

With our unique ID order, the default frame ends at the current document. default_last is therefore that row's own tokens: 120, 0, NULL, 40, 20, 40. The explicit full frame reaches the partition's end, so partition_last is 40 on every row, Sibling's value. It is not MAX(tokens), which would be 120. The final ordered document and the largest measurement are different concepts.

FIRST_VALUE chooses the first value in the frame. NTH_VALUE(value,n) chooses its nth position and returns NULL when that position is absent. These also depend on frame boundaries. If the final row's measurement is NULL, LAST_VALUE over the full frame returns NULL; our query has not requested the last non-NULL measurement. Define that separate requirement before replacing it with an apparently similar function call.

## 3.1.5.9 Apply windows to the right input grain

A window sees the result after this query level's WHERE, grouping, and HAVING. We can deliberately put a window over grouped summaries:

```sql
SELECT tenant_id, SUM(tokens) AS tenant_known_tokens,
       SUM(SUM(tokens)) OVER () AS all_tenants_known_tokens
FROM documents
GROUP BY tenant_id
ORDER BY tenant_id;
```

The ordinary SUM produces two tenant rows, 220 and 950. The outer SUM with OVER () adds those two summary values, yielding 1170 on each row. Empty parentheses mean one partition without an ordering restriction. This is an aggregate feeding a later window, not an arbitrary permission to nest one window function inside another at the same query level.

The opposite input mistake remains possible. Joining documents directly to raw jobs first repeats Guide's 120 once per matching job. SUM(d.tokens) OVER () then computes 340 across the seven acme join rows. It faithfully preserves and sums the duplicated input; it cannot infer that the product intended six document identities and 220 known tokens. Use the pre-aggregation from 3.1.4 before windowing a document-level report.

Likewise, filtering a subset before computing a total changes its denominator. Keep the intended tenant/document population in one stage, compute the window values there, and apply later presentation filters in an outer stage when that is the required meaning. Partitioning, grouping, ordering, and filtering each make a separate decision.

## 3.1.5.10 Run the exact-top selection and progress report

Save `window_lesson.py`. It repeats the constrained document/job setup from 3.1.4 and adds Sibling 12. No earlier Python file is required. The TOP_K query implements an exact, tie-broken row count; the PROGRESS query computes the cumulative total, previous measurement, recent mean, and measured count we traced.

PROGRESS names its window definitions with WINDOW. ordered defines the common ID order. cumulative extends that order with a running ROWS frame; recent extends it with the three-position frame. A named window avoids repeating definition text; it is not a result cache or a promise of one physical sort. The base order has no frame so the derived definitions can add their own.

```python file=window_lesson.py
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
TOP_K = """
WITH numbered AS (
    SELECT doc_id, title, tokens,
           ROW_NUMBER() OVER (ORDER BY tokens DESC NULLS LAST, doc_id) AS position
    FROM documents WHERE tenant_id = ?
)
SELECT doc_id, title, tokens, position
FROM numbered WHERE position <= ? ORDER BY position
"""
PROGRESS = """
SELECT doc_id, tokens,
       SUM(tokens) OVER cumulative AS known_so_far,
       LAG(tokens) OVER ordered AS previous_tokens,
       AVG(tokens) OVER recent AS recent_mean,
       COUNT(tokens) OVER recent AS recent_measured
FROM documents WHERE tenant_id = ?
WINDOW ordered AS (ORDER BY doc_id),
       cumulative AS (ordered ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
       recent AS (ordered ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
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


def top_documents(connection, tenant_id, k=2):
    validate_tenant(tenant_id)
    if type(k) is not int or not 1 <= k <= 100:
        raise ValueError("k must be an integer from 1 through 100")
    return connection.execute(TOP_K, (tenant_id, k)).fetchall()


def progress_report(connection, tenant_id):
    validate_tenant(tenant_id)
    return connection.execute(PROGRESS, (tenant_id,)).fetchall()


if __name__ == "__main__":
    with closing(create_fixture()) as database:
        print("top:", top_documents(database, "acme"))
        print("progress:")
        for row in progress_report(database, "acme"):
            print(row)
```

The query receives a bound tenant; the selection also receives a bound k. Validation requires a nonempty tenant string and an integer k from one through 100, excluding booleans. Those checks enforce the function's input policy, not access rights. The caller still supplies an authorized tenant. A rank-based tie-inclusive endpoint would need its own response policy because one score group can contain many documents.

Run with Python 3.13 and no installed packages:

```bash
python3.13 window_lesson.py
```

The top list contains `(1, 'Guide', 120, 1)` and `(8, 'Revision', 40, 2)`. The progress rows have six fields: doc_id, tokens, known_so_far, previous_tokens, recent_mean, and recent_measured. Their expected values are:

| doc_id | tokens | known_so_far | previous_tokens | recent_mean | recent_measured |
| --- | --- | --- | --- | --- | --- |
| 1 | 120 | 120 | NULL | 120 | 1 |
| 2 | 0 | 120 | 120 | 60 | 2 |
| 5 | NULL | 120 | 0 | 60 | 2 |
| 8 | 40 | 160 | NULL | 20 | 2 |
| 11 | 20 | 180 | 40 | 30 | 2 |
| 12 | 40 | 220 | 20 | about 33.3333 | 3 |

The demo prints Python tuples, including None for SQL NULL and floating representations for the means. It closes the connection when the block exits; fixture setup commits explicitly. The progress function returns every tenant row, so it is not a bounded response API.

A small final top-k result does not establish that only k rows were processed. Ranking can require sorting the qualifying input, and a full-partition frame may require the partition's remaining rows before an answer is available. Different windows can need different orders. Investigate the production execution plan, memory behavior, and spill to temporary files with realistic data; no throughput or resource measurement is inferred from this fixture. [3.3.4](README.md#topic-3-3-4) develops plan inspection.

The ID tie-breaker stabilizes selection for a fixed dataset. Inserts, updates, or changed measurements can change ranks between requests, so these positions are not durable pagination cursors or persisted processing priorities. [3.3.6](README.md#topic-3-3-6) develops pagination decisions. Unknown measurements and empty partitions also need a product policy rather than a cosmetic display substitution.

## 3.1.5.11 Appendix: verify ties, frames, and input populations

Save `test_window_lesson.py` beside the module. It uses a fresh real SQLite fixture for each test and closes each connection through unittest cleanup. The tie test checks all three ranking columns; the frame tests check the two 40-token peers, explicit rowwise accumulation, and GROUPS behavior. Tests also distinguish an absent neighbor from an existing NULL measurement and check LAST_VALUE's default versus full frame.

The mean assertion uses assertAlmostEqual for the fractional value. The where-placement test checks both populations rather than asserting that one query is universally correct. The join test deliberately reproduces fanout so window syntax is not mistaken for deduplication. The invalid same-level WHERE query must raise, making the need for the outer stage reproducible.

```python file=test_window_lesson.py
import sqlite3
import unittest
from window_lesson import create_fixture, top_documents, progress_report


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.database = create_fixture()
        self.addCleanup(self.database.close)

    def query(self, sql, values=()):
        return self.database.execute(sql, values).fetchall()

    def test_partition_total_keeps_individual_rows(self):
        rows = self.query('''
            SELECT tenant_id,doc_id,SUM(tokens) OVER (PARTITION BY tenant_id)
            FROM documents ORDER BY tenant_id,doc_id
        ''')
        self.assertEqual(rows, [('acme',d,220) for d in (1,2,5,8,11,12)] +
                               [('other',d,950) for d in (1,9)])

    def test_ranking_ties_are_not_arbitrary_row_numbers(self):
        self.assertEqual(self.query('''
            SELECT doc_id,
                   ROW_NUMBER() OVER (ORDER BY tokens DESC NULLS LAST,doc_id),
                   RANK() OVER (ORDER BY tokens DESC NULLS LAST),
                   DENSE_RANK() OVER (ORDER BY tokens DESC NULLS LAST)
            FROM documents WHERE tenant_id='acme'
            ORDER BY tokens DESC NULLS LAST,doc_id
        '''), [(1,1,1,1),(8,2,2,2),(12,3,2,2),(11,4,4,3),(2,5,5,4),(5,6,6,5)])

    def test_exact_top_k_and_tied_threshold(self):
        self.assertEqual(top_documents(self.database,'acme'),
                         [(1,'Guide',120,1),(8,'Revision',40,2)])
        self.assertEqual(self.query('''
            WITH ranked AS (
                SELECT doc_id,DENSE_RANK() OVER (ORDER BY tokens DESC NULLS LAST) AS r
                FROM documents WHERE tenant_id='acme'
            ) SELECT doc_id FROM ranked WHERE r<=2 ORDER BY r,doc_id
        '''), [(1,),(8,),(12,)])

    def test_ranking_each_tenant_restarts(self):
        self.assertEqual(self.query('''
            WITH ranked AS (
                SELECT tenant_id,doc_id,ROW_NUMBER() OVER (
                    PARTITION BY tenant_id ORDER BY tokens DESC NULLS LAST,doc_id) AS p
                FROM documents
            ) SELECT tenant_id,doc_id FROM ranked WHERE p=1 ORDER BY tenant_id
        '''), [('acme',1),('other',1)])

    def test_running_sum_and_moving_measurement_population(self):
        report=progress_report(self.database,'acme')
        expected=[(1,120,120,None,120.0,1),(2,0,120,120,60.0,2),
                  (5,None,120,0,60.0,2),(8,40,160,None,20.0,2),
                  (11,20,180,40,30.0,2),(12,40,220,20,100/3,3)]
        for row,wanted in zip(report,expected):
            self.assertEqual(row[:4],wanted[:4])
            self.assertAlmostEqual(row[4],wanted[4])
            self.assertEqual(row[5],wanted[5])
        self.assertEqual(len(report),6)

    def test_range_default_keeps_equal_value_peers_together(self):
        self.assertEqual(self.query('''
            SELECT doc_id,SUM(tokens) OVER (ORDER BY tokens ASC NULLS LAST)
            FROM documents WHERE tenant_id='acme'
            ORDER BY tokens ASC NULLS LAST,doc_id
        '''), [(2,0),(11,20),(8,100),(12,100),(1,220),(5,220)])

    def test_rows_frame_uses_unique_order(self):
        self.assertEqual(self.query('''
            SELECT doc_id,SUM(tokens) OVER (
                ORDER BY tokens ASC NULLS LAST,doc_id
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            FROM documents WHERE tenant_id='acme'
            ORDER BY tokens ASC NULLS LAST,doc_id
        '''), [(2,0),(11,20),(8,60),(12,100),(1,220),(5,220)])

    def test_groups_frame_counts_peer_groups(self):
        self.assertEqual(self.query('''
            SELECT doc_id,SUM(tokens) OVER (
                ORDER BY tokens ASC NULLS LAST GROUPS BETWEEN 1 PRECEDING AND CURRENT ROW)
            FROM documents WHERE tenant_id='acme'
            ORDER BY tokens ASC NULLS LAST,doc_id
        '''), [(2,0),(11,20),(8,100),(12,100),(1,200),(5,120)])

    def test_last_value_requires_a_full_frame_for_partition_end(self):
        self.assertEqual(self.query('''
            SELECT doc_id,LAST_VALUE(tokens) OVER (ORDER BY doc_id),
                LAST_VALUE(tokens) OVER (ORDER BY doc_id ROWS BETWEEN
                    UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
            FROM documents WHERE tenant_id='acme' ORDER BY doc_id
        '''), [(1,120,40),(2,0,40),(5,None,40),(8,40,40),(11,20,40),(12,40,40)])

    def test_lag_lead_default_only_for_absent_row(self):
        self.assertEqual(self.query('''
            SELECT doc_id,LAG(tokens,1,-1) OVER (ORDER BY doc_id),
                          LEAD(tokens,1,-1) OVER (ORDER BY doc_id)
            FROM documents WHERE tenant_id='acme' ORDER BY doc_id
        '''), [(1,-1,0),(2,120,None),(5,0,40),(8,None,20),(11,40,40),(12,20,-1)])

    def test_lag_ignores_current_only_frame(self):
        self.assertEqual(self.query('''
            SELECT doc_id,LAG(tokens) OVER (ORDER BY doc_id ROWS CURRENT ROW)
            FROM documents WHERE tenant_id='acme' ORDER BY doc_id
        '''), [(1,None),(2,120),(5,0),(8,None),(11,40),(12,20)])

    def test_where_population_differs_from_outer_filter(self):
        inside=self.query('''
            SELECT doc_id,ROW_NUMBER() OVER (ORDER BY doc_id)
            FROM documents WHERE tenant_id='acme' AND tokens>=40 ORDER BY doc_id
        ''')
        outside=self.query('''
            WITH numbered AS (
                SELECT doc_id,tokens,ROW_NUMBER() OVER (ORDER BY doc_id) AS p
                FROM documents WHERE tenant_id='acme'
            ) SELECT doc_id,p FROM numbered WHERE tokens>=40 ORDER BY doc_id
        ''')
        self.assertEqual(inside,[(1,1),(8,2),(12,3)])
        self.assertEqual(outside,[(1,1),(8,4),(12,6)])

    def test_window_not_allowed_in_same_level_where(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.query('''SELECT doc_id FROM documents WHERE tenant_id='acme'
                          AND ROW_NUMBER() OVER (ORDER BY doc_id)<=2''')

    def test_window_sees_grouped_rows_when_grouping_is_present(self):
        self.assertEqual(self.query('''
            SELECT tenant_id,SUM(tokens),SUM(SUM(tokens)) OVER ()
            FROM documents GROUP BY tenant_id ORDER BY tenant_id
        '''), [('acme',220,1170),('other',950,1170)])

    def test_window_does_not_repair_join_fanout(self):
        rows=self.query('''
            SELECT d.doc_id,SUM(d.tokens) OVER () FROM documents AS d
            LEFT JOIN jobs AS j ON j.tenant_id=d.tenant_id AND j.doc_id=d.doc_id
            WHERE d.tenant_id='acme' ORDER BY d.doc_id,j.job_id
        ''')
        self.assertEqual(len(rows),7)
        self.assertEqual({r[1] for r in rows},{340})

    def test_unknown_count_and_absent_tenant(self):
        self.assertEqual(top_documents(self.database,'acme',100)[-1],(5,'Notes',None,6))
        self.assertEqual(top_documents(self.database,'missing'),[])
        self.assertEqual(progress_report(self.database,'missing'),[])

    def test_bound_tenant_and_partition_isolation(self):
        self.assertEqual(top_documents(self.database,"acme' OR 1=1 --"),[])
        self.assertEqual(top_documents(self.database,'other',1),[(1,'Private',900,1)])
        self.assertEqual([r[2] for r in progress_report(self.database,'other')],[900,950])

    def test_invalid_arguments(self):
        for values in ({'k':0},{'k':101},{'k':True},{'tenant_id':''},{'tenant_id':None}):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    top_documents(self.database,**{'tenant_id':'acme',**values})


if __name__=='__main__':
    unittest.main()
```

```bash
python3.13 -m unittest -v test_window_lesson
```

Expected result: eighteen passing test methods. Five invalid argument variations are subTest cases within one method. PostgreSQL syntax/semantics are documentation-verified; local SQLite checks do not prove PostgreSQL plans, numeric serialization, or production security boundaries.

## 3.1.5.12 Reconstruct the next window yourself

First build an operator report returning every tenant's two highest token-value groups, preserving ties. Predict the fixture's result before writing the query.

**Solution:**

```sql
WITH ranked AS (
    SELECT tenant_id, doc_id, tokens,
           DENSE_RANK() OVER (
               PARTITION BY tenant_id ORDER BY tokens DESC NULLS LAST
           ) AS score_group
    FROM documents
)
SELECT tenant_id, doc_id, tokens
FROM ranked
WHERE score_group <= 2
ORDER BY tenant_id, score_group, doc_id;
```

Acme contributes `(acme,1,120)`, `(acme,8,40)`, `(acme,12,40)`; other contributes `(other,1,900)` and `(other,9,50)`. The complete operator scope must be authorized separately from a customer endpoint. Adding doc_id to the DENSE_RANK order would turn the two 40-token documents into different peer groups and violate the intended tie policy.

Next require the three-row moving mean only after three measured values exist in its frame. Which acme rows qualify?

**Solution:** only Sibling 12 qualifies: its frame contains measured values 40, 20, and 40. The first rows have too few positions, and every earlier complete three-position frame contains Notes' NULL. Compute AVG(tokens) and COUNT(tokens) over the recent frame in a CTE and filter recent_measured = 3 outside. COUNT(*) = 3 would only establish three document rows, not three measurements.

For another variation, make Sibling's token count NULL and ask for LAST_VALUE over the full ID-ordered partition. What result should every acme row receive, and how does this differ from a known-token total?

**Solution:** LAST_VALUE receives NULL from the final row and returns NULL everywhere. SUM continues to add the other known values and becomes 180. Selecting a row's value and aggregating present measurements have different semantics. “Last measured value” would need a separate query policy rather than assuming LAST_VALUE skips NULLs.

Finally, the page displays only documents with at least 40 tokens but wants each document's position in the full ID-ordered tenant list. Place the filter so the result preserves that position.

**Solution:**

```sql
WITH numbered AS (
    SELECT doc_id, tokens,
           ROW_NUMBER() OVER (ORDER BY doc_id) AS position
    FROM documents WHERE tenant_id = 'acme'
)
SELECT doc_id, position
FROM numbered
WHERE tokens >= 40
ORDER BY doc_id;
```

The answer is `(1,1)`, `(8,4)`, `(12,6)`. Moving the token predicate into the CTE would renumber them 1, 2, and 3. Both queries are valid; only one matches this request.

A window calculation becomes understandable when you can name its input rows, partition, ordering, and frame. Keep those decisions separate, and a rank, running total, or neighboring value becomes a result you can derive rather than a number you merely accept.

## Sources

- PostgreSQL Global Development Group, [PostgreSQL 18: Window Functions tutorial](https://www.postgresql.org/docs/18/tutorial-window.html) and [Window Functions reference](https://www.postgresql.org/docs/18/functions-window.html). Support row-preserving calculations, ranking and peers, neighboring/value functions, NULL handling, and query-stage ordering. PostgreSQL was researched against version 18, not server-executed.
- PostgreSQL Global Development Group, [PostgreSQL 18: Window Function Calls](https://www.postgresql.org/docs/18/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS). Supports partition/order/frame syntax, default framing, ROWS/RANGE/GROUPS boundaries, and window-call restrictions.
- SQLite project, [Window Functions](https://www.sqlite.org/windowfunctions.html). Supports the tested ranking/frame/neighbor behavior, named windows and chaining, and SQLite's restrictions on window placement. Local engine tested: SQLite 3.45.1; no recent optional function is required.
- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html), and SQLite project, [Foreign Key Support](https://www.sqlite.org/foreignkeys.html). Support the bound-parameter interface, connection lifecycle, and constrained fixture setup. Tested runtime: CPython 3.13.11; online 3.13 documentation can include later maintenance updates.

Verification: executed on Linux with CPython 3.13.11 and SQLite 3.45.1 using only standard-library dependencies. The demo produced the exact-top list and six progress rows described above. All 18 unittest methods passed, including five invalid-argument subcases within one method. All 13 fenced SQL examples matched expected results; fractional means were compared with a tolerance. Additional experiments checked FIRST_VALUE/NTH_VALUE, the fully measured three-position frame exercise, and a NULL final measurement versus the known-token total. Tests covered partition isolation, peer ranking, exact versus tie-inclusive selection, ROWS/RANGE/GROUPS behavior, LAG/LEAD defaults, LAST_VALUE framing, named windows, filter placement, grouped input, and join fanout. Primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact runnable-code extraction, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. PostgreSQL behavior was verified through version 18 documentation, not server execution. Production authorization, plans/sorts/spills, latency, memory, byte limits, event-time windows, cross-request stability, and PostgreSQL numeric serialization were not tested.

Verified on: 2026-12-11
