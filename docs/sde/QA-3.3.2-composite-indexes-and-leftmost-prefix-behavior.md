<a id="topic-3-3-2"></a>

# 3.3.2 Composite indexes and leftmost-prefix behavior

The document service can now find one token count efficiently. Its next screen asks a different question: “Show tenant 42 its three newest ready documents.” An index on tenant_id narrows the customer but leaves statuses and times mixed together. An index on status groups ready documents from every customer. Neither describes the requested route completely.

We need an order that first finds the right group, then places that group's newest documents at its beginning. Adding all the relevant column names is not enough: their positions decide which groups are adjacent and which results can be returned without sorting.

**Scope:** [3.3.2 Composite indexes and leftmost-prefix behavior](README.md#topic-3-3-2): lexicographic ordering, equality prefixes, range boundaries, later-column checks, gaps, ORDER BY and LIMIT, competing column orders, separate-index combinations, and PostgreSQL 18 skip scan. [3.3.3](README.md#topic-3-3-3) develops partial and covering indexes; [3.3.4](README.md#topic-3-3-4) develops plan interpretation more fully.

**Prerequisites and setup:** [3.3.1 B-tree indexes](QA-3.3.1-b-tree-indexes.md#topic-3-3-1), [3.1.1 SELECT and filtering](QA-3.1.1-select-and-where.md#topic-3-1-1), and [3.2.4 Multi-tenancy](QA-3.2.4-multi-tenancy-tenant-id-schema-per-tenant-and-rls.md#topic-3-2-4). Executed examples use CPython 3.13.11, PostgreSQL 18.1, and Python's standard library. Records and workloads are hypothetical. The SQL fixture omits authentication, row-level security, and deletion metadata to isolate ordering; tenant predicates are fixed authorized-looking fixture inputs, not a complete access boundary.

## 3.3.2.1 Give one entry several ordered components

A composite index has multiple key columns arranged in a declared sequence. A B-tree compares their combined keys lexicographically: compare the first component, then compare the second only when the first ties, and continue until a component differs. This resembles sorting names by surname and then given name, except that the columns can be numbers, timestamps, or other ordered values.

For the screen, consider `(tenant_id,status,created_seq DESC,doc_id DESC)`. created_seq is a fixture integer representing creation order, not a real timestamp. Descending order puts larger values first. doc_id breaks equal-time ties so the complete ORDER BY identifies a stable result within a tenant.

The small model has tenants 1 and 2, six documents each, and ready documents at creation positions 2 and 5. Its tenant-1 index entries appear in this order:

```text
tenant  status   created  doc_id
1       pending  6        6
1       pending  4        4
1       pending  3        3
1       pending  1        1
1       ready    5        5
1       ready    2        2
2       pending  6        6
... tenant 2 continues ...
```

The entire tenant-1 region is contiguous. Within it, each status has its own contiguous region. Within a status, creation order is descending. Notice that created 5 follows created 1 because the status comparison already decided their order. A later component cannot overrule an earlier one.

A composite primary or unique key also constrains the combined values, not each column independently. Our familiar `(tenant_id,doc_id)` primary key allows local ID 1 in two tenants. The search index here is non-unique; its purpose is an access order, while the primary key separately enforces document identity.

## 3.3.2.2 Fix the prefix before asking for the newest rows

For tenant 1's ready documents, the first two components are fixed: `(1,'ready')`. A leftmost prefix is a run of key components beginning at the first declared column. All entries sharing this prefix lie together.

The B-tree mechanism from 3.3.1 can descend to that region, then walk its leaf entries in creation-descending order. The first two matches are document 5 and document 2. Once two have been returned, a LIMIT of two can stop the scan without reading the rest of that region.

```text
(1, pending, ...)   skip this region
(1, ready, 5, 5)    first match
(1, ready, 2, 2)    second match; LIMIT reached
(2, pending, ...)   outside the prefix
```

Scale this reasoning to the SQL screen:

```sql
SELECT doc_id,created_seq,title FROM composite_lesson.documents
WHERE tenant_id=42 AND status='ready'
ORDER BY created_seq DESC,doc_id DESC LIMIT 3;
```

An index matching that route is:

```sql
CREATE INDEX by_state ON composite_lesson.documents
    (tenant_id,status,created_seq DESC,doc_id DESC);
```

With tenant and status fixed by equality, the remaining key order matches the requested ORDER BY. The full fixture will return IDs 1000, 900, and 800. The column order in the index matters; the textual order of the AND conditions in WHERE does not define the index order. Application code should bind the authorized tenant and other values rather than interpolate request strings.

This suggests a starting method for choosing keys: identify equality-fixed groups, then the required range or ordering within those groups, then any tie-breaker the result contract needs. It is a reasoning method, not a universal instruction to append every filtered column.

## 3.3.2.3 Move status to the end and follow the extra work

Now try `(tenant_id,created_seq DESC,doc_id DESC,status)`. A tenant's entries remain contiguous, but time comes before status. Tenant 1 begins:

```text
created  status
6        pending   reject
5        ready     keep
4        pending   reject
3        pending   reject
2        ready     keep; second match
1        pending
```

This order still produces ready documents in the required time order. It simply interleaves irrelevant statuses among the desired rows. The small model examines five candidates to return the same two documents that the status-first route finds after two candidates.

That does not mean a database must fetch every rejected candidate from the heap. A later indexed-column condition can be checked within the index and save table visits even when it does not tightly bound the contiguous index region. PostgreSQL can apply such checks, and its newer skip-scan behavior can sometimes reposition searches as well. The model counts its own logical candidates, not heap fetches or exact PostgreSQL entry inspections.

The important distinction is between using a condition to find a narrow starting/stopping region and using it to reject candidates encountered within a broader region. Both can be useful; they save different work. Seeing status in an Index Cond does not, by itself, prove that only the matching status region was traversed.

Now remove the status filter. The screen asks for tenant 42's newest documents of any status. The time-first order is immediately useful: tenant equality fixes the prefix, then time supplies the requested order. The status-first order groups pending and ready separately, so its physical stream is not globally newest-first. Stopping after three rows of the first status group could produce the wrong result.

The database must find another correct plan, perhaps filtering through another access path and sorting. There is no single column order that is automatically best for both screens. Their relative frequency and cost become part of the design decision.

## 3.3.2.4 Separate a range boundary from a missing equality

The ordinary B-tree rule follows from these ordered groups: equality constraints on leading columns, followed by inequalities on the first column not fixed by equality, establish a bounded index region. Conditions farther right can narrow returned candidates without necessarily shrinking that entire region.

For our time-first candidate, consider:

```sql
SELECT doc_id FROM composite_lesson.documents
WHERE tenant_id=42 AND created_seq>=800 AND status='ready'
ORDER BY doc_id;
```

Tenant equality confines the search to one customer. The creation range selects the newer part of that customer's sequence. Status then accepts only ready rows within it: IDs 800, 900, and 1000 in the fixture. Without a specialized repositioning strategy, ready rows remain interspersed among other statuses throughout that time range.

An omitted middle key creates a related issue. With `(tenant,status,time)`, asking for a tenant and a time range without fixing status describes a time range inside each status group. Those ranges are not generally one tight interval in the overall tuple order. The engine might scan more of the tenant region, perform repeated searches, choose another index, or scan the table. The correct choice depends on available paths, data, statistics, and engine version.

This is why “an index cannot be used unless every preceding column is present” is too strong. A leading condition can still limit part of the work; later conditions can still be useful; and PostgreSQL 18 can sometimes exploit omitted equality components with skip scan. What the missing component removes is the simple guarantee of one tightly bounded, directly ordered suffix search.

It is equally misleading to say “range means every column after it is useless.” The range may leave a broad envelope, but later predicates can reject entries inside it, and some implementations can skip between subgroups. Keep the tuple-order explanation separate from the database's chosen navigation strategy.

## 3.3.2.5 Trace both layouts in a runnable model

We will model sorted tuples, prefix positioning, later filtering, and LIMIT. We do not need to rebuild the page tree from 3.3.1 to expose the new issue: both layouts can use a B-tree, but they impose different ordered sequences.

Document stores tenant, status, creation sequence, and local ID. For a descending integer field, negating the value lets Python's ordinary ascending tuple comparison put larger original values first. The status-first key function returns:

```python
# Partial build_index key branch; row is a Document.
return (row.tenant, row.status, -row.created, -row.doc_id)
```

Thus document 5's key contains -5 and sorts before document 2's -2 inside the same tenant/status group. The time-first branch moves status after those numeric components. build_index sorts once, then keeps parallel key and row lists so a lookup does not rebuild all keys before searching. It also rejects duplicate `(tenant,doc_id)` identities.

prefix_scan uses bisect_left to find the insertion position of the prefix. Python compares tuples component by component; a shorter tuple sorts before a longer tuple that begins with all the same components. Consequently `(1,'ready')` positions before every full key in that group without needing a fabricated last timestamp.

The central loop is this guided fragment:

```python
# Partial prefix_scan loop; position already names the start.
while position < len(index.keys):
    if index.keys[position][:len(prefix)] != prefix:
        break
    row = index.rows[position]
    examined += 1
    if accepts(row):
        result.append(row)
        if limit is not None and len(result) == limit:
            break
    position += 1
```

The prefix comparison stops the scan when its group ends. examined increases for each in-prefix candidate before accepts checks a later condition. A rejected row still advances position; a match increases the result count. LIMIT stops on returned matches, not on rejected candidates. Replacing the result-count test with an examined-count test would stop the time-first search too early and return only document 5.

For the state-first layout we pass prefix `(1,'ready')`, with no additional filter. For the time-first layout we pass `(1,)` and an accepts function checking status. Both return IDs `[5,2]`; their examined counts are 2 and 5. The model supports fixed fixture types and already authorized-looking prefixes. It supplies neither PostgreSQL skip scan nor a general SQL planner, authentication system, or page-I/O model.

Save the complete code as composite_model.py:

```python file=composite_model.py
from bisect import bisect_left
from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    tenant: int
    status: str
    created: int
    doc_id: int


@dataclass
class OrderedIndex:
    keys: list[tuple]
    rows: list[Document]


def build_index(documents, state_first=True):
    documents = list(documents)
    identities = {(row.tenant, row.doc_id) for row in documents}
    if len(identities) != len(documents):
        raise ValueError('duplicate tenant/document identity')
    def key(row):
        if state_first:
            return (row.tenant, row.status, -row.created, -row.doc_id)
        return (row.tenant, -row.created, -row.doc_id, row.status)
    rows = sorted(documents, key=key)
    return OrderedIndex([key(row) for row in rows], rows)


def prefix_scan(index, prefix, accepts=lambda row: True, limit=None):
    if limit is not None and limit < 0:
        raise ValueError('limit must be nonnegative')
    if limit == 0:
        return [], 0
    position = bisect_left(index.keys, prefix)
    result = []
    examined = 0
    while position < len(index.keys):
        if index.keys[position][:len(prefix)] != prefix:
            break
        row = index.rows[position]
        examined += 1
        if accepts(row):
            result.append(row)
            if limit is not None and len(result) == limit:
                break
        position += 1
    return result, examined


DOCUMENTS = [Document(tenant, 'ready' if created in (2,5) else 'pending',
                      created, created)
             for tenant in (1,2) for created in range(1,7)]

if __name__ == '__main__':
    state_index = build_index(DOCUMENTS)
    time_index = build_index(DOCUMENTS, state_first=False)
    rows, examined = prefix_scan(state_index, (1,'ready'), limit=2)
    print('state first:', [row.doc_id for row in rows], 'examined:', examined)
    rows, examined = prefix_scan(time_index, (1,),
                                 accepts=lambda row: row.status=='ready', limit=2)
    print('time first:', [row.doc_id for row in rows], 'examined:', examined)
```

Run `python3.13 composite_model.py`. Its observed output was:

```text
state first: [5, 2] examined: 2
time first: [5, 2] examined: 5
```

The model also makes a useful negative prediction. Scan only tenant 1's prefix in the state-first index and its IDs are `[6,4,3,1,5,2]`. That is the actual tuple order, not the requested global time order. A SQL engine must not satisfy a newest-first LIMIT by blindly returning its first two entries.

## 3.3.2.6 Preserve the requested order, not just the filter

A B-tree's ordering can remove a sort when it matches the required stream. With tenant and status fixed, our descending suffix supports newest-first output. A backward scan reverses that suffix, supporting `created_seq ASC,doc_id ASC` instead. It does not independently reverse only one suffix column; mixed directions need a matching key order or another plan.

An IN condition is another reason to check the stream carefully. Asking for pending and ready together leaves two status groups, rather than one equality-fixed group. Each group can be time-ordered while their simple concatenation is not globally time-ordered. A planner may sort, merge ordered streams, or choose a different path. Correct membership in a result set is not sufficient to justify LIMIT on the physical index stream.

Could separate tenant and status indexes replace the composite index? PostgreSQL can combine candidate-row bitmaps with AND or OR, which can be useful for varied predicates. Bitmap heap access does not retain the source indexes' ordering, so an ordered result may still require a sort. Maintaining one joint access order and combining several independent access paths solve related but different problems.

Likewise, “put the most selective column first” is an incomplete rule. If tenant and status are both fixed by equality, either ordering can identify their joint group. The prefixes useful to other queries differ, however. Tenant-first supports tenant-only grouping; status-first supports status-led work across tenants. Choose from the actual workload, ordering needs, data distribution, and maintenance costs rather than a single cardinality slogan.

Tenant-first is not an authorization mechanism. The database can still execute a query requesting another tenant or omitting that predicate. Keep the context and policy boundaries from 3.2.4; a faster unauthorized lookup is still unauthorized.

## 3.3.2.7 Test a non-leading lookup without inventing a prohibition

PostgreSQL 18 documents B-tree skip scan. When a leading component has few distinct values, the engine can sometimes use repeated searches that supply those leading values internally and apply a later condition. This may avoid reading large irrelevant regions. Profitability depends on statistics and available alternatives; it is not guaranteed whenever a prefix is missing.

We give the same service a small lookup catalog partitioned logically into three processing lanes. Each lane has serials 1 through 30,000. An index on `(lane,serial)` orders serials separately inside each lane. The request asks for serial 17,000 across all lanes:

```sql
SELECT payload FROM composite_lesson.skip_demo WHERE serial=17000;
```

Without knowing one lane in advance, the serial matches are separated in tuple order. Conceptually the useful probes are:

```text
lane 1 -> serial 17000
lane 2 -> serial 17000
lane 3 -> serial 17000
```

In the executed PostgreSQL 18.1 fixture, the planner selected an Index Scan using skip_lane_serial. It returned three rows and reported five Index Searches and 19 shared-buffer operations. The multiple searches are evidence of repeated index navigation for this suffix-only predicate. The count is not a promise of exactly one search per lane, and a different installation can choose another plan.

The Python model's appendix exercise enumerates known tenant prefixes to demonstrate the idea of separate probes. It is not an implementation of PostgreSQL's dynamic skip-scan algorithm or its cost model. A suffix lookup remains a different access problem from one known contiguous prefix even when an engine has a good way to solve it.

With many distinct leading values, repeated probes can become unattractive. PostgreSQL may prefer a sequential scan or another index. Verify the engine/version and plan instead of inheriting either absolute claim: "missing prefix means unusable" or "skip scan makes key order irrelevant."

## 3.3.2.8 Compare both candidate orders on the same screen

The larger document fixture has 100 tenants and 1,000 documents per tenant. Each document's created_seq equals its local ID; every hundredth document is ready. Thus tenant 42 has ten ready documents, and its three newest are 1000, 900, and 800. This deliberately rare status makes interleaving visible; real status and time distributions can behave differently.

Save composite_setup.sql and load it once in an empty disposable database. The separate skip_demo table supports the catalog question; it does not change the document workload's distribution.

```sql file=composite_setup.sql
CREATE SCHEMA composite_lesson;
CREATE TABLE composite_lesson.documents (
    tenant_id integer NOT NULL,
    doc_id integer NOT NULL,
    status text NOT NULL CHECK (status IN ('pending','ready')),
    created_seq integer NOT NULL,
    title text NOT NULL,
    PRIMARY KEY (tenant_id,doc_id)
);
INSERT INTO composite_lesson.documents
SELECT tenant, sequence,
       CASE WHEN sequence%100=0 THEN 'ready' ELSE 'pending' END,
       sequence, 'Document '||tenant||'/'||sequence
FROM generate_series(1,100) AS tenant
CROSS JOIN generate_series(1,1000) AS sequence;
ANALYZE composite_lesson.documents;

CREATE TABLE composite_lesson.skip_demo (
    lane integer NOT NULL,
    serial integer NOT NULL,
    payload text NOT NULL
);
INSERT INTO composite_lesson.skip_demo
SELECT lane, serial, repeat('x',80)
FROM generate_series(1,3) AS lane
CROSS JOIN generate_series(1,30000) AS serial;
CREATE INDEX skip_lane_serial ON composite_lesson.skip_demo (lane,serial);
ANALYZE composite_lesson.skip_demo;
```

The experiment keeps the table's primary key and installs only one candidate search index at a time. It measures both the ready-only screen and the any-status screen for each candidate. It uses EXPLAIN ANALYZE on SELECT statements, so the queries actually execute; BUFFERS reports cache operations, and TIMING OFF avoids per-node timing instrumentation. ANALYZE refreshes distribution statistics after each index change. No scan method or planner cost setting is forced.

The driver sends fixed fixture SQL to psql with argument-list process execution and a thirty-second timeout. nodes walks the plan tree recursively: yield emits the current node, and yield from emits nodes from each child's recursive walk. summarize records the plan-node types, index names, reported search counts, top-level returned rows, and top-level shared hits plus reads. It does not add parent and child buffer totals together, which would count some work repeatedly.

The candidate definitions come from a fixed internal dictionary; they are not user-supplied SQL identifiers. The result comparison verifies that changing index order does not change the ready screen's answer. Full plans are saved beside the script as composite_plans.json for inspection. Save this driver as composite_experiment.py:

```python file=composite_experiment.py
import json
import os
from pathlib import Path
import subprocess

CONTAINER = os.environ.get('SDE_COMPOSITE_CONTAINER','sde-composite-lesson-332')
LATEST_READY = '''SELECT doc_id,created_seq,title FROM composite_lesson.documents
WHERE tenant_id=42 AND status='ready'
ORDER BY created_seq DESC,doc_id DESC LIMIT 3'''
LATEST_ANY = '''SELECT doc_id,created_seq,title FROM composite_lesson.documents
WHERE tenant_id=42 ORDER BY created_seq DESC,doc_id DESC LIMIT 3'''
SKIP_QUERY = 'SELECT payload FROM composite_lesson.skip_demo WHERE serial=17000'


def sql(statement):
    result = subprocess.run(
        ['docker','exec','-i',CONTAINER,'psql','-X','-qAt',
         '-v','ON_ERROR_STOP=1','-U','postgres','-d','postgres'],
        input=statement, text=True, capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout


def nodes(plan):
    yield plan
    for child in plan.get('Plans',[]):
        yield from nodes(child)


def measure(query):
    return json.loads(sql('EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) '
                          +query))[0]


def summarize(document):
    plan=document['Plan']
    return {
        'nodes':[node['Node Type'] for node in nodes(plan)],
        'indexes':[node['Index Name'] for node in nodes(plan) if 'Index Name' in node],
        'searches':[node['Index Searches'] for node in nodes(plan) if 'Index Searches' in node],
        'rows':plan['Actual Rows'],
        'shared_buffers':plan.get('Shared Hit Blocks',0)+plan.get('Shared Read Blocks',0)}


if __name__=='__main__':
    evidence={}
    orders={
        'by_state':'tenant_id,status,created_seq DESC,doc_id DESC',
        'by_time':'tenant_id,created_seq DESC,doc_id DESC,status'}
    baseline=None
    for name,columns in orders.items():
        sql('DROP INDEX IF EXISTS composite_lesson.by_state,composite_lesson.by_time;')
        sql(f'CREATE INDEX {name} ON composite_lesson.documents ({columns}); '
            'ANALYZE composite_lesson.documents;')
        result=sql(LATEST_READY)
        if baseline is None:
            baseline=result
        elif result!=baseline:
            raise AssertionError('index order changed query results')
        for label,query in (('ready',LATEST_READY),('any',LATEST_ANY)):
            key=name+'/'+label
            evidence[key]=measure(query)
            print(key+':',json.dumps(summarize(evidence[key]),sort_keys=True))
    evidence['skip']=measure(SKIP_QUERY)
    print('skip:',json.dumps(summarize(evidence['skip']),sort_keys=True))
    print('ready IDs:',[line.split('|')[0] for line in baseline.splitlines()])
    Path(__file__).with_name('composite_plans.json').write_text(
        json.dumps(evidence,indent=2))
```

The observed document results were:

| Available candidate | Request | Observed access path | Shared hits + reads |
| --- | --- | --- | --- |
| by_state | Latest ready | Limit over by_state Index Scan | 5 |
| by_time | Latest ready | Limit over by_time Index Scan | 9 |
| by_state | Latest any status | Primary-key bitmap access, then Sort and Limit | 17 |
| by_time | Latest any status | Limit over by_time Index Scan | 4 |

Every request returned three rows. The ready IDs were 1000, 900, and 800; the any-status IDs were 1000, 999, and 998. In the state-first any-status case, the planner chose the existing primary key's bitmap path rather than the candidate index, then sorted. That is a decision among real alternatives, not an experiment that compels use of its newly created index.

The 5-versus-9 difference supports the grouped ready route for this fixture, while the any-status request exposes its ordering limitation. These are top-level buffer-operation counts from one run, including heap and index work, not a count of scanned tuples or distinct tree pages. A shared read loads a block into PostgreSQL's shared cache and need not be a physical device read. Cache state, sampled statistics, row layout, and server settings can change both counters and plan choices.

The comparison does not establish a latency ratio or the best production index. A real decision must account for read frequency, tail latency, index size, write maintenance, status transitions, and tenant skew. Wider keys consume storage and can reduce page capacity. Updating status also changes where a document belongs in either candidate's index representation. Maintaining both candidates may be justified, but it is an extra write/storage cost rather than a free way to avoid choosing.

A longer index may serve a shorter leading-prefix query, yet that alone does not prove a shorter index is redundant. Its smaller size or a separate uniqueness requirement can still matter. In particular, a non-unique search index cannot replace the primary key's identity guarantee just because both begin with tenant_id.

## 3.3.2.9 Run the isolated experiment

Save the model, setup, driver, and appendix test file in one working directory. Start an empty disposable PostgreSQL 18 container:

```bash
# Use an unused name for this disposable database.
docker run --rm -d --network none \
  --name sde-composite-lesson-332 \
  --tmpfs /var/lib/postgresql \
  -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker exec sde-composite-lesson-332 pg_isready -U postgres
```

Repeat the readiness check until it reports accepting connections. The container publishes no ports, has no network access, and uses temporary database storage. Trust authentication is confined to the local fixture. The locally available postgres:18 image ran PostgreSQL 18.1; a mutable tag can resolve to another version later, so record the actual server version when reproducing the plans.

Load the setup once, then run the model and driver:

```bash
docker exec -i sde-composite-lesson-332 \
  psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres < composite_setup.sql
python3.13 composite_model.py
python3.13 composite_experiment.py
```

The psql options ignore startup customization, suppress routine messages, and stop on SQL failure. The Python driver additionally requests unaligned, heading-free output to decode JSON plans. It drops only the two named candidate indexes in the scratch schema; the final state has by_time installed, and the independent skip index remains present. Rerunning the driver replaces those candidates and can change cache observations. This ordinary index-build procedure is not a rollout plan for a busy service database.

## 3.3.2.10 Try changing the prefix or result contract

**Exercise 1.** In the model, remove the status filter and request tenant 1's two newest documents. Can the state-first stream simply stop after two entries? Identify the correct result and the incorrect shortcut's result.

**Solution.** The correct newest documents are 6 and 5. The state-first tenant stream begins with pending documents 6 and 4, so stopping there returns 6 and 4. The query needs a global time ordering across status groups, requiring an appropriate path, sort, or merge. A useful filter prefix does not automatically provide the requested suffix order when an intervening component varies.

**Exercise 2.** Swap the textual order of status and tenant conditions in the SQL WHERE clause. Does that reverse the composite index's leading columns? What change would actually reverse the declared key order?

**Solution.** Reordering AND-connected predicates preserves the logical condition and does not change the physical key order. A different CREATE INDEX declaration defines a different ordered key. If both fields are fixed by equality, either key order can identify their joint group, but their usefulness for tenant-only versus status-only requests differs.

**Exercise 3.** The request fixes tenant and status but wants creation descending and document ID ascending within equal creation times. Does scanning our descending/descending suffix backward solve it?

**Solution.** A backward scan reverses both components, giving ascending/ascending. It does not produce descending/ascending. Use a matching mixed-direction key or a correct sorting plan. The main SQL fixture has no creation-time ties, so it cannot by itself demonstrate a tie-direction error; the model includes an independent equal-time check.

**Exercise 4.** A team sees status='ready' under Index Cond on the time-first candidate and concludes that only ready entries were traversed. Explain the missing inference.

**Solution.** A condition evaluated from an index entry can avoid fetching rejected rows from the table without defining a tight contiguous index interval. Distinguish navigation bounds, index checks, and table filters. Inspect the complete plan and relevant counters under the actual engine version; later-key repositioning may help, but Index Cond alone is not a count of examined index entries.

**Exercise 5.** The three-lane catalog grows to a very large number of distinct lane values. Should its serial-only API rely indefinitely on skip scan? Propose the investigation.

**Solution.** Measure the actual suffix-only query under representative lane counts and distributions, refreshing statistics and comparing a serial-leading index with the existing composite index and table-scan alternative. Account for the new index's writes and storage as well as reads. Do not assume the planner will keep choosing repeated probes or that a threshold observed on one fixture generalizes. This growth/load experiment was not executed here.

## 3.3.2.11 Appendix: reproduce correctness separately from plan choices

Save test_composite.py beside the other files. Run it after the driver initializes its candidate index. Fourteen model tests check prefix boundaries, differing physical orders, duplicate scoped identities, empty/limited scans, tie-breaking, and 100 seeded comparisons with an independent filter-and-sort answer. Eight PostgreSQL tests check distribution, ready/any/range results, reordered predicates, the non-leading lookup, reversed suffix order, and an indexed status change in a rolled-back transaction.

The tests assert correct answers rather than freezing one optimizer plan or buffer count as a universal requirement. The driver separately saves the actual plan evidence. Its SQL function raises on any failed statement, so returned rows are not compared after a hidden SQL error.

```bash
python3.13 test_composite.py -q
```

```python file=test_composite.py
import random
import unittest
from composite_model import Document, build_index, prefix_scan, DOCUMENTS
from composite_experiment import sql, LATEST_READY, LATEST_ANY, SKIP_QUERY


class OrderingTests(unittest.TestCase):
    def test_grouped_prefix_finds_two_candidates(self):
        rows,n=prefix_scan(build_index(DOCUMENTS),(1,'ready'),limit=2)
        self.assertEqual([row.doc_id for row in rows],[5,2])
        self.assertEqual(n,2)

    def test_time_first_rejects_interleaved_states(self):
        rows,n=prefix_scan(build_index(DOCUMENTS,False),(1,),
                           lambda row:row.status=='ready',2)
        self.assertEqual([row.doc_id for row in rows],[5,2])
        self.assertEqual(n,5)

    def test_tenant_prefix_does_not_mean_global_time_order(self):
        rows,_=prefix_scan(build_index(DOCUMENTS),(1,))
        self.assertEqual([row.doc_id for row in rows],[6,4,3,1,5,2])

    def test_empty_index(self):
        self.assertEqual(prefix_scan(build_index([]),(1,)),([],0))

    def test_absent_tenant(self):
        self.assertEqual(prefix_scan(build_index(DOCUMENTS),(3,)),([],0))

    def test_absent_status(self):
        self.assertEqual(prefix_scan(build_index(DOCUMENTS),(1,'failed')),([],0))

    def test_zero_limit(self):
        self.assertEqual(prefix_scan(build_index(DOCUMENTS),(1,),limit=0),([],0))

    def test_negative_limit(self):
        with self.assertRaises(ValueError):
            prefix_scan(build_index(DOCUMENTS),(1,),limit=-1)

    def test_duplicate_scoped_identity(self):
        with self.assertRaises(ValueError):
            build_index([Document(1,'ready',1,7),Document(1,'pending',2,7)])

    def test_same_local_id_in_different_tenants(self):
        rows,_=prefix_scan(build_index([Document(1,'ready',1,7),Document(2,'ready',1,7)]),(2,))
        self.assertEqual([row.tenant for row in rows],[2])

    def test_document_id_breaks_equal_time_ties(self):
        rows,_=prefix_scan(build_index([Document(1,'ready',5,1),Document(1,'ready',5,2)]),(1,'ready'))
        self.assertEqual([row.doc_id for row in rows],[2,1])

    def test_later_filter_preserves_correct_results(self):
        rows,n=prefix_scan(build_index(DOCUMENTS),(1,'ready'),lambda row:row.created>=3)
        self.assertEqual([row.doc_id for row in rows],[5])
        self.assertEqual(n,2)

    def test_enumerated_prefix_probes_find_suffix_matches(self):
        index=build_index(DOCUMENTS)
        found=[]
        for tenant in (1,2):
            found.extend(prefix_scan(index,(tenant,'ready'))[0])
        self.assertEqual({(row.tenant,row.doc_id) for row in found},
                         {(1,2),(1,5),(2,2),(2,5)})

    def test_seeded_layouts_match_independent_filter_and_sort(self):
        rng=random.Random(332)
        for trial in range(100):
            docs=[Document(t,rng.choice(('pending','ready')),rng.randrange(5),i)
                  for t in (1,2,3) for i in range(1,10)]
            tenant=rng.choice((1,2,3));status=rng.choice(('pending','ready'))
            limit=rng.randrange(1,7)
            expected=sorted((row for row in docs if row.tenant==tenant and row.status==status),
                            key=lambda row:(-row.created,-row.doc_id))[:limit]
            with self.subTest(trial=trial):
                grouped,a=prefix_scan(build_index(docs),(tenant,status),limit=limit)
                timed,b=prefix_scan(build_index(docs,False),(tenant,),
                                    lambda row:row.status==status,limit)
                self.assertEqual(grouped,expected)
                self.assertEqual(timed,expected)
                self.assertLessEqual(a,b)


class PostgreSQLTests(unittest.TestCase):
    def test_fixture_distribution(self):
        self.assertEqual(sql("SELECT count(*),count(*) FILTER (WHERE status='ready'),count(DISTINCT tenant_id) FROM composite_lesson.documents").strip(),'100000|1000|100')

    def test_latest_ready(self):
        self.assertEqual([line.split('|')[0] for line in sql(LATEST_READY).splitlines()],['1000','900','800'])

    def test_latest_any(self):
        self.assertEqual([line.split('|')[0] for line in sql(LATEST_ANY).splitlines()],['1000','999','998'])

    def test_range_with_later_status(self):
        query="SELECT doc_id FROM composite_lesson.documents WHERE tenant_id=42 AND created_seq>=800 AND status='ready' ORDER BY doc_id"
        self.assertEqual(sql(query).splitlines(),['800','900','1000'])

    def test_predicate_text_order_does_not_change_results(self):
        other=LATEST_READY.replace("tenant_id=42 AND status='ready'","status='ready' AND tenant_id=42")
        self.assertEqual(sql(other),sql(LATEST_READY))

    def test_nonleading_predicate_returns_all_lanes(self):
        self.assertEqual(sql(SKIP_QUERY).splitlines(),['x'*80]*3)

    def test_indexed_status_update_is_maintained(self):
        query="BEGIN; UPDATE composite_lesson.documents SET status='ready' WHERE tenant_id=42 AND doc_id=999; "+LATEST_READY+'; ROLLBACK;'
        self.assertEqual([line.split('|')[0] for line in sql(query).splitlines()],['1000','999','900'])

    def test_reversed_suffix_order(self):
        query="SELECT doc_id FROM composite_lesson.documents WHERE tenant_id=42 AND status='ready' ORDER BY created_seq ASC,doc_id ASC LIMIT 3"
        self.assertEqual(sql(query).splitlines(),['100','200','300'])


if __name__=='__main__':
    unittest.main()
```

All 22 tests passed with CPython 3.13.11 and PostgreSQL 18.1. Standalone SQL examples were also checked, and the guided Python fragments were compared with the executed reference. Skip scan was observed in this version's dedicated low-cardinality fixture. No claim is made about another engine/version's behavior, concurrent load, production migrations, access authorization, or a universal fastest column order.

Stop the disposable database after the checks:

```bash
docker stop sde-composite-lesson-332
```

The startup --rm removes the container when it stops, and its temporary database storage is discarded. The verification container for this draft was stopped after checking the examples.

## 3.3.2.12 Closing thought

A composite index is one ordered route through combinations of values. Choose that route by following the query's fixed groups, remaining order, and stopping condition, then verify how much work the database actually avoids.

## Sources

- PostgreSQL 18, [Multicolumn Indexes](https://www.postgresql.org/docs/18/indexes-multicolumn.html) and [Unique Indexes](https://www.postgresql.org/docs/18/indexes-unique.html). Support leading equality/range behavior, later-column checks, version-specific skip scan, and uniqueness of combined key values. The document traces and lane experiment are this lesson's own fixtures.
- PostgreSQL 18, [Indexes and ORDER BY](https://www.postgresql.org/docs/18/indexes-ordering.html) and [Combining Multiple Indexes](https://www.postgresql.org/docs/18/indexes-bitmap-scans.html). Support forward/backward and mixed-direction ordering, ordered LIMIT access, and the ordering consequences of bitmap index combinations.
- PostgreSQL 18, [Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html), [CREATE INDEX](https://www.postgresql.org/docs/18/sql-createindex.html), and [ANALYZE](https://www.postgresql.org/docs/18/sql-analyze.html). Support measured query execution, buffer and Index Searches instrumentation, index declarations, and planner statistics. All reported counters were observed on PostgreSQL 18.1; the source discusses why search counts need not directly match predicate counts.
- Python 3.13, [bisect — Array bisection algorithm](https://docs.python.org/3.13/library/bisect.html) and [Built-in Types](https://docs.python.org/3.13/library/stdtypes.html). Support lower-bound insertion positions and lexicographic tuple comparison used by the original ordered-array model. The code and tests ran on CPython 3.13.11.
- PostgreSQL 18, [psql](https://www.postgresql.org/docs/18/app-psql.html), and the PostgreSQL Docker community's [PostgreSQL Docker Official Image documentation](https://github.com/docker-library/docs/blob/master/postgres/README.md). Support script/output options, error stopping, image initialization, local trust configuration, and the PostgreSQL 18 data-directory mount used by the disposable fixture.

Verified on: 2026-12-11
