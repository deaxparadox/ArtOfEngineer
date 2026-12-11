<a id="topic-3-3-1"></a>

# 3.3.1 B-tree indexes

The document service lets an operator find documents with a particular token count before running a processing experiment. At a few hundred documents, reading every row feels instant. At a hundred thousand, the service repeats the same work for a lookup that returns only ten documents: inspect a row, reject it, inspect the next.

Keeping a second, ordered route to the rows can avoid most of that inspection. But an ordered Python list still leaves us with a question: how do we search when the ordered entries span many storage pages, and how do we continue once the first match is found? That question leads to a B-tree index.

**Scope:** [3.3.1 B-tree indexes](README.md#topic-3-3-1): ordered search, pages and fanout, balanced routing, leaf traversal, duplicates, heap references, equality/range/ordered access, page splits, maintenance costs, and a measured PostgreSQL plan comparison. [3.3.2](README.md#topic-3-3-2) develops composite index ordering, [3.3.3](README.md#topic-3-3-3) develops partial and covering indexes, and [3.3.4](README.md#topic-3-3-4) develops plan interpretation in depth.

**Prerequisites and setup:** [3.1.1 SELECT and filtering](QA-3.1.1-select-and-where.md#topic-3-1-1), [3.2.1 Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1), and [3.2.5 Soft deletes](QA-3.2.5-soft-deletes-and-audit-columns.md#topic-3-2-5). The examples were executed with CPython 3.13.11 and PostgreSQL 18.1. Python uses only the standard library. Both datasets are hypothetical. The SQL fixture represents one authorized tenant's numerical search workload; it omits tenant routing, deletion metadata, and RLS to isolate access-path behavior, and is not a production document schema.

## 3.3.1.1 Turn repeated rejection into an ordered search

Suppose the operator asks for token_count=120. Without a useful access path, an ordinary table scan examines all rows to find every match, including rows at the end. One match cannot justify stopping because another matching document might appear later.

Now keep compact entries containing a token count and a way to locate the document. Sort those entries by count. All entries with count 120 are together; counts smaller than 120 lie before them, and larger counts lie after them. Search can discard whole ranges instead of rejecting documents one at a time.

An index is this separately maintained access structure. It is not a cache of one query's result: it can answer many predicates compatible with its ordering. PostgreSQL maintains it as table data changes, and its planner chooses whether using it appears worthwhile for a particular query.

For the small Python model, an entry is `(token_count,document_id)`. Document IDs are unique, nonnegative integers, so they also break ties between equal counts. This logical ID is a convenient stand-in for a row reference. PostgreSQL's B-tree leaf entries refer to physical table tuples, not generally to an application's document ID. A tuple is a row version in this context, and its table locator is commonly called a TID, a tuple identifier.

Begin with these ordered entries, grouped into pages of three:

```text
L0: (80,2)   (120,1)  (120,6)
L1: (160,3)  (200,4)  (240,5)
L2: (280,7)  (320,8)  (360,9)
L3: (400,10) (440,11) (480,12)
L4: (520,13) (560,14) (600,15)
```

Guide and Sibling have equal count 120 but remain separate entries. An ordinary non-unique index does not discard one just because its search key equals another's. A unique index is an additional rule about which key repetitions are legal.

## 3.3.1.2 Give each page a route to the next level

A page is a unit of storage or buffering containing several entries. If we merely keep five sorted leaf pages, we still need a way to choose the page containing the lower bound. Give a parent page separator keys and child references. A separator tells us the first key belonging to the child on its right in this model.

We allow three separators and therefore four child references per internal page. The number of children a page can direct us to is its fanout. Five leaves need two internal parents and then a root:

```text
                  root: (520,13)
                  /            \
                 v              v
P0: (160,3) (280,7) (400,10)    P1: no separator
       |     |      |     |          |
       v     v      v     v          v
       L0 -> L1 --> L2 --> L3 ------> L4
```

P0's four children cover keys before (160,3), from (160,3) up to (280,7), from (280,7) up to (400,10), and the remaining keys in its subtree. P1 has only its last leaf in this compact static example. The root sends keys beginning at (520,13) to P1 and earlier keys to P0.

Every root-to-leaf path has the same number of levels. That balance prevents a long chain from forming merely because input arrived in sorted order. A B-tree is a multiway balanced search tree, unlike a binary search tree whose node has at most two children. Database leaf-oriented variants commonly called B+ trees keep row references at the leaves and routing information above them. The linked-leaf model here follows that shape; PostgreSQL calls its access method B-tree and implements additional page links and machinery beyond this diagram.

Consider an illustrative million entries with 200 entries per leaf and fanout 200. They need about 5,000 leaf pages, 25 parents, and one root: a lookup descends three pages before any additional leaf scan or table fetch. These are capacity assumptions for reasoning, not a measurement of PostgreSQL's physical layout. Real key widths, page overhead, free space, duplicates, and occupancy change those counts.

More generally, let N be the entry count, L the useful leaf capacity, and F the useful internal fanout. There are roughly N/L leaves; each higher level reduces the page count by a factor near F. This gives logarithmic descent in the number of pages, written O(log_F N) when capacities are treated as fixed. Comparing within each page still costs CPU work, and emitting K matches takes at least work proportional to K. A logarithmic route does not make a million-row result logarithmically cheap.

## 3.3.1.3 Find the first candidate, then follow the leaves

The operator now requests counts from 120 through 200 inclusive. Use `(120,-1)` as the lower-bound probe: -1 is smaller than every permitted document ID, so it sorts before all entries whose count is 120.

At the root, that probe is before (520,13), so choose P0. At P0 it is before (160,3), so choose L0. Inside L0, skip (80,2) and start at (120,1). Emit both 120 entries, follow the leaf link to L1, then emit (160,3) and (200,4). The next entry, (240,5), exceeds the upper bound. Sorted order proves every later entry is too large, so stop.

The result is four entries after visiting two internal pages and two leaves. We did not visit the other three leaves. For equality on 120, the same operation uses lower=upper=120. For a missing count, routing still finds the place where it would begin, then discovers no qualifying entries.

Duplicate counts can span pages. Routing only by a later equal-key separator can skip earlier duplicates, which is why this model uses the full ordered pair and the -1 probe. It may descend into a page immediately before the first match, then follow the leaf link. That extra boundary page is correct work; skipping earlier matches is not an acceptable optimization.

A broad range changes the cost. After finding its lower bound, it may visit every leaf and fetch many table rows. Under approximately full fixed-size pages, the index traversal is often described as descent plus roughly K/L leaf pages, with an additional boundary page possible. Table access, visibility checks, CPU work, and returning the result are additional costs. The useful property is the ability to skip irrelevant regions, not a universal promise of fewer physical reads.

## 3.3.1.4 Build a small model the reader can trace

We will bulk-build an read-only search structure from the fifteen entries. Bulk-building means sorting all supplied entries and grouping them into levels, rather than inserting one item into a mutable tree at a time. This lets us test routing and leaf traversal without pretending to implement a database's update, recovery, or concurrency machinery.

The Page object holds keys, an optional list of child pages, and a next_leaf reference. No children means a leaf. A separate default list is created for every Page so unrelated pages do not accidentally share a mutable children list.

The first step sorts entries and packs slices into leaves. This guided fragment is part of build_index:

```python
# Partial build_index fragment; ordered is already sorted.
level = [Page(ordered[i:i+capacity])
         for i in range(0, len(ordered), capacity)]
for left, right in zip(level, level[1:]):
    left.next_leaf = right
```

The range advances i by capacity, making starts 0, 3, 6, 9, and 12 for our fixture. Each slice keeps up to three entries. zip pairs each leaf with its successor; assigning next_leaf creates the chain the range scan follows. The final leaf keeps its default None, meaning there is no successor.

Build a parent from up to capacity+1 children. first_key descends a child's leftmost path to find its smallest entry. The parent's separators are the first keys of all children except its first:

```python
# Partial build_index fragment; children is the current group.
separators = [first_key(child) for child in children[1:]]
parents.append(Page(separators, children))
```

For P0, those are (160,3), (280,7), and (400,10). Repeat the grouping until only a root remains. This static packing can leave a one-child branch on the right edge, as P1 shows. It preserves equal leaf depth but does not implement the minimum occupancy rules or rebalancing of a mutable B+ tree. Its build cost includes sorting the input; it is not a demonstration of logarithmic insertion.

The search chooses a child using bisect_right, Python's binary-search insertion-position helper. It returns how many separator keys are less than or equal to the probe, precisely the child slot required by our right-child boundary convention:

```python
# Partial range_scan descent; page starts at root.
while page.children:
    counts['branch_pages'] += 1
    child_index = bisect_right(page.keys, probe)
    page = page.children[child_index]
```

For probe (120,-1), the root and P0 both return child_index=0. Once in a leaf, bisect_left finds the first entry not less than the probe, giving offset=1 in L0. Using a linear scan from position zero would preserve correctness but waste comparisons before the lower bound.

The remaining loop follows next_leaf. It emits entries until one count exceeds upper, then returns immediately. After changing pages, offset must become zero: retaining L0's offset of one would skip (160,3), the first entry in L1. This is the small state change that makes a multi-page range scan different from filtering one array slice.

Save the complete reference as btree_model.py. It accepts integer pairs with nonnegative keys and distinct nonnegative document IDs; it is not an arbitrary payload validator. Empty input produces an empty leaf, and reversed range bounds return an empty result without visiting pages. The counters record Python Page visits, not bytes, cache misses, or PostgreSQL buffer operations.

```python file=btree_model.py
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field


@dataclass
class Page:
    # Leaf keys are (token_count, document_id); branches carry separators.
    keys: list[tuple[int, int]]
    children: list['Page'] = field(default_factory=list)
    next_leaf: 'Page | None' = None


def first_key(page):
    while page.children:
        page = page.children[0]
    return page.keys[0]


def build_index(entries, capacity=3):
    if capacity < 2:
        raise ValueError('capacity must be at least two')
    ordered = sorted(entries)
    if any(tokens < 0 or doc_id < 0 for tokens, doc_id in ordered):
        raise ValueError('keys and IDs must be nonnegative')
    if len({doc_id for _, doc_id in ordered}) != len(ordered):
        raise ValueError('each document must occur once')
    if not ordered:
        return Page([])
    level = [Page(ordered[i:i+capacity])
             for i in range(0, len(ordered), capacity)]
    for left, right in zip(level, level[1:]):
        left.next_leaf = right
    while len(level) > 1:
        parents = []
        for i in range(0, len(level), capacity+1):
            children = level[i:i+capacity+1]
            separators = [first_key(child) for child in children[1:]]
            parents.append(Page(separators, children))
        level = parents
    return level[0]


def range_scan(root, lower, upper):
    if lower > upper:
        return [], {'branch_pages': 0, 'leaf_pages': 0}
    probe = (lower, -1)
    page = root
    counts = {'branch_pages': 0, 'leaf_pages': 0}
    while page.children:
        counts['branch_pages'] += 1
        child_index = bisect_right(page.keys, probe)
        page = page.children[child_index]
    offset = bisect_left(page.keys, probe)
    result = []
    while page is not None:
        counts['leaf_pages'] += 1
        for entry in page.keys[offset:]:
            if entry[0] > upper:
                return result, counts
            result.append(entry)
        page = page.next_leaf
        offset = 0
    return result, counts


ENTRIES = [(80,2),(120,1),(120,6),(160,3),(200,4),(240,5),
           (280,7),(320,8),(360,9),(400,10),(440,11),(480,12),
           (520,13),(560,14),(600,15)]

if __name__ == '__main__':
    root = build_index(ENTRIES)
    rows, counts = range_scan(root, 120, 200)
    print('matches:', rows)
    print('visited:', counts)
```

Run `python3.13 btree_model.py`. Observed output:

```text
matches: [(120, 1), (120, 6), (160, 3), (200, 4)]
visited: {'branch_pages': 2, 'leaf_pages': 2}
```

The fifteen-entry result can be checked against a plain sorted filter. The appendix also compares 200 seeded randomized cases against that independent baseline, including duplicates crossing page boundaries. Passing those checks supports this read-only model; it does not validate a mutable database index implementation.

## 3.3.1.5 Pay for the route when documents change

The operator inserts a 220-token document. Its entry belongs between 200 and 240. A single giant sorted array would need to move entries to make room. A paged tree limits that movement to a leaf while it has space. When the target leaf is full, a split creates room and adds a parent route to the new page.

```text
before: [160, 200, 240]
insert: 220

left:   [160, 200] ---> right: [220, 240]
parent gains a separator for the new right page
```

This is a conceptual split, not an operation implemented by our read-only model. A full parent can also split. A full root can split and gain a new root above it, increasing the tree's height for every path together. PostgreSQL documents this upward cascade. Real page occupancy and split choices depend on its implementation; the equal-looking halves here teach the mechanism without claiming an exact split policy.

The saved read work therefore has a maintenance cost. Inserts add index entries, changes to indexed values need an index representation of the new value, and old row versions and entries require cleanup. More indexes mean more stored structures and potentially more work per write. Wider entries can fit fewer keys on a page, reducing fanout or increasing leaf count. Hot pages under concurrent writes can become another source of contention; the experiment below does not measure it.

Do not turn that observation into "every update rewrites every index in the same way." PostgreSQL can avoid new ordinary index entries for some updates that leave indexed columns unchanged and meet its heap-page-space conditions. That optimization is called a heap-only tuple update, or HOT update. Indexing another frequently changed field can affect those opportunities. The costs depend on the actual write path, not just the number of reads made faster.

Duplicate search keys have physical costs too. PostgreSQL can compact some equal-key entries into posting lists containing multiple tuple references. This reduces repeated key storage; it does not remove matching document rows from a query. Our model keeps one explicit pair per document and does not simulate that representation.

The tombstones from 3.2.5 also remain relevant. Adding a full index on token_count does not make it an active-only index or an authorization check. A query still needs its tenant and lifecycle rules. The next two study units develop composite ordering and partial predicates; index design cannot silently discard those requirements to produce a quicker search.

## 3.3.1.6 Follow an index entry back to the document

The operator wants titles, not merely token counts. PostgreSQL stores its indexes separately from the table's main data area, called the heap. An ordinary index lookup finds candidate tuple references and then visits the table to obtain the required row data and check which row version the query may see.

```text
index root -> internal pages -> matching leaf entries
                                      |
                                      v
                              heap row versions
                                      |
                                      v
                              visible query results
```

Nearby leaf entries need not point to nearby heap rows. If a query returns a large portion of the table, jumping through many references can cost more than reading the heap in sequence. Matching fraction matters: the fraction of rows satisfying the condition is its selectivity, with a small fraction often described as a highly selective predicate.

PostgreSQL has several possible plans. An index scan follows index matches to heap rows. A bitmap heap scan first collects matching row locations using an index, then visits heap pages in a more organized order. A sequential scan reads the table directly. The planner estimates their relative costs using statistics and configuration; an index's existence does not force its use.

An index-only scan is another possibility when the index can supply the query's needed values and PostgreSQL can establish visibility appropriately. Even then some heap visits may be required. Covering indexes and visibility details belong to 3.3.3; the presence of token_count in this index does not by itself make a title lookup index-only.

Ordering provides another benefit. B-tree can deliver compatible ordered results, including backward traversal. A matching `ORDER BY ... LIMIT` may stop after enough entries instead of finding and sorting every candidate. Still write ORDER BY when order is part of the contract; a query without it has no guaranteed order. Equal token counts also do not promise a particular logical document-ID order from PostgreSQL's single-column token index. Our Python tie-breaker is a model choice, not that SQL guarantee.

B-tree is useful because comparisons such as equality and bounded ranges align with its ordering. It is not a universal accelerator for arbitrary expressions, substring searches, or semantic similarity. The comparison semantics must match the indexed representation. An index on a plain value should not be assumed to accelerate an unrelated transformation of that value; investigate the actual predicate and plan.

## 3.3.1.7 Change one access structure and observe the same query

We now test the document lookup with 100,000 hypothetical rows. The fixture gives document n a count `(n*37)%10000`, where `%` is the remainder operator. Since 37 and 10,000 have no common divisor greater than one, each block of 10,000 IDs covers all counts from 0 through 9,999 once. Across the fixture, every count appears ten times.

The primary key already creates an index on doc_id. That index does not provide the ordered route by token_count we are investigating. The experiment adds one non-unique B-tree on token_count and leaves the lookup predicate unchanged.

Save this setup as btree_setup.sql and load it once in an empty disposable database:

```sql file=btree_setup.sql
CREATE SCHEMA btree_lesson;
CREATE TABLE btree_lesson.documents (
    doc_id integer PRIMARY KEY,
    token_count integer NOT NULL CHECK (token_count >= 0),
    title text NOT NULL
);
INSERT INTO btree_lesson.documents
SELECT n, (n*37)%10000, 'Document '||n
FROM generate_series(1,100000) AS n;
ANALYZE btree_lesson.documents;
```

ANALYZE collects data-distribution statistics for the planner. It is different from EXPLAIN ANALYZE: that command executes a particular query and reports what its plan did. We use it on SELECT statements here, so measurement does not modify document contents. Detailed estimates and plan-node interpretation will be developed in 3.3.4.

The index declaration, executed by the experiment script, is:

```sql
CREATE INDEX documents_token_count ON btree_lesson.documents
USING btree (token_count);
```

The script first measures this unchanged ten-row lookup without that secondary index:

```sql
SELECT doc_id,title FROM btree_lesson.documents WHERE token_count=1234;
```

It then creates the index, refreshes statistics, and measures the same lookup. Finally it asks for every document using token_count>=0. The experiment changes the available access path; it does not force a scan method or change cost settings to manufacture an index win.

Save btree_experiment.py beside the other files. sql invokes psql with an argument list, passes fixed fixture SQL through standard input, checks its exit status, and captures output. measure decodes PostgreSQL's JSON-format EXPLAIN result and reads the top execution node's row and buffer counters. Those top-level counters include work reported by the node's descendants; summing every node would count some work repeatedly. The driver uses a thirty-second timeout and only the standard library.

```python file=btree_experiment.py
import json
import os
from pathlib import Path
import subprocess

CONTAINER = os.environ.get('SDE_BTREE_CONTAINER', 'sde-btree-lesson-331')
NARROW = 'SELECT doc_id,title FROM btree_lesson.documents WHERE token_count=1234'
BROAD = 'SELECT doc_id,title FROM btree_lesson.documents WHERE token_count>=0'


def sql(statement):
    result = subprocess.run(
        ['docker','exec','-i',CONTAINER,'psql','-X','-qAt',
         '-v','ON_ERROR_STOP=1','-U','postgres','-d','postgres'],
        input=statement, text=True, capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout


def measure(query):
    plan = json.loads(sql('EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) '
                          + query))[0]['Plan']
    return {
        'plan': plan['Node Type'], 'rows': plan['Actual Rows'],
        'shared_hit': plan.get('Shared Hit Blocks', 0),
        'shared_read': plan.get('Shared Read Blocks', 0)}


if __name__ == '__main__':
    sql('DROP INDEX IF EXISTS btree_lesson.documents_token_count;')
    print('before:', json.dumps(measure(NARROW), sort_keys=True))
    sql('CREATE INDEX documents_token_count ON btree_lesson.documents '
        'USING btree (token_count); ANALYZE btree_lesson.documents;')
    print('after:', json.dumps(measure(NARROW), sort_keys=True))
    print('broad:', json.dumps(measure(BROAD), sort_keys=True))
    print('index bytes:', sql("SELECT pg_relation_size('btree_lesson.documents_token_count')").strip())
```

The observed results on PostgreSQL 18.1 were:

| Case | Top plan node | Returned rows | Shared hits | Shared reads |
| --- | --- | --- | --- | --- |
| Equality before token index | Seq Scan | 10 | 637 | 0 |
| Same equality after token index | Bitmap Heap Scan | 10 | 10 | 2 |
| All rows after token index | Seq Scan | 100,000 | 637 | 0 |

The new index occupied 958,464 bytes in that run. These numbers describe this generated data, server, and execution sequence. They are observations, not expected constants for another PostgreSQL installation or proof of an optimal index portfolio.

A shared hit means PostgreSQL found a requested buffer in its shared buffer cache. A shared read means it brought a block into that cache; the operating system might already have held the data, so it is not proof of a physical device read. These are buffer operations rather than a count of uniquely visited logical tree pages. The first scan was already served from shared buffers, so the experiment does not establish a cold-storage speedup.

For the narrow lookup, the bitmap plan avoided scanning most heap pages while still returning the same ten rows. For the broad lookup, the planner retained the sequential path. The index created a useful option, not an obligation. No latency ratio is reported, and the experiment does not measure sustained concurrent traffic, write throughput, or the effect of larger-than-memory data.

## 3.3.1.8 Reproduce the experiment without touching a service database

Use an empty disposable PostgreSQL container. The example publishes no ports, has no container network, and puts database storage in temporary memory-backed storage. Trust authentication is confined to this local fixture. The locally available postgres:18 image ran version 18.1; a mutable tag can resolve differently later, so record the actual server version when reproducing the results.

```bash
# Use this name only for the disposable lesson container.
docker run --rm -d --network none \
  --name sde-btree-lesson-331 \
  --tmpfs /var/lib/postgresql \
  -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18
docker exec sde-btree-lesson-331 pg_isready -U postgres
```

Repeat the readiness check until it reports accepting connections. Save the files from this page in a working directory, then load the schema and run the two programs:

```bash
docker exec -i sde-btree-lesson-331 \
  psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres < btree_setup.sql
python3.13 btree_model.py
python3.13 btree_experiment.py
```

The psql flags ignore startup customization, suppress routine command messages, and stop on SQL failure. The experiment itself also uses unaligned, heading-free output so Python can decode the JSON result. Its DROP INDEX and CREATE INDEX operate only on the named secondary index in this scratch schema. This setup and ordinary index build are not a migration procedure for a busy production table; live index creation requires separate locking and rollout decisions, covered in the migration curriculum.

The model prints its four matches and page counters. The database program prints one JSON summary per measured query, followed by index bytes. Rerunning it can change the hit/read balance because the earlier run changed cache state. Recheck result correctness rather than treating a repeated plan or buffer count as guaranteed output.

## 3.3.1.9 Try changing the search before adding another index

**Exercise 1.** Give the model capacity=2 and entries `(100,0)`, `(100,1)`, `(100,2)`, `(100,3)`, `(101,4)`. Predict an equality lookup on 100. Why might it visit a leaf that contributes no result?

**Solution.** All four count-100 entries must return, even though they span two leaves. The scan reaches a third leaf containing 101 and stops there. Visiting that boundary page establishes that the equal-key run has ended. Returning one document per count or starting after a later equal-key separator would miss valid rows.

**Exercise 2.** In the main model's range scan, leave offset unchanged when moving from L0 to L1. Which result disappears, and why?

**Solution.** The first leaf starts at offset 1 to skip (80,2). Reusing that offset on L1 skips its first entry, (160,3). A position within one page is not a position within every subsequent page; reset it to zero after following the link.

**Exercise 3.** The operator changes the request from ten matching rows to every document, including its title. Explain why the same B-tree can be useful for the former and unattractive for the latter without being broken.

**Solution.** The narrow request can skip most table pages. The broad request needs all titles, so following many references adds index work while retaining substantial heap work. A sequential scan can read the heap directly. The planner's observed broad scan is consistent with that trade-off; a different layout, query projection, ordering requirement, or workload could change the decision.

**Exercise 4.** Every new processing run updates token_count, while the indexed lookup is used once a day. What evidence should determine whether this index is worth keeping? Does fast tree descent settle the question?

**Solution.** Measure the important read's frequency and cost alongside write throughput/latency, index size, maintenance, and contention under representative load. Changing an indexed value adds index maintenance and can affect HOT eligibility. Descent complexity explains one mechanism but does not assign business value to those costs or predict the whole workload's behavior. This lesson has not run that load experiment.

## 3.3.1.10 Appendix: reproduce model and database correctness checks

Save the following as test_btree.py beside the model and experiment files. Run it after btree_experiment.py has created the secondary index. Fourteen tests check routing, equal leaf depth, separators, duplicate boundaries, invalid input, and range correctness, including 200 seeded comparisons with a sorted linear filter. Eight PostgreSQL tests check distribution, equality/range/ordered results, the index access method, and visible insert/update/delete behavior inside rolled-back transactions.

```bash
python3.13 test_btree.py -q
```

```python file=test_btree.py
import json
import random
import unittest
from btree_model import build_index, range_scan, first_key, ENTRIES
from btree_experiment import sql, NARROW


class PageModelTests(unittest.TestCase):
    def test_guided_trace(self):
        rows,counts=range_scan(build_index(ENTRIES),120,200)
        self.assertEqual(rows,[(120,1),(120,6),(160,3),(200,4)])
        self.assertEqual(counts,{'branch_pages':2,'leaf_pages':2})

    def test_empty_tree(self):
        self.assertEqual(range_scan(build_index([]),0,9),
                         ([],{'branch_pages':0,'leaf_pages':1}))

    def test_reversed_range_does_no_work(self):
        self.assertEqual(range_scan(build_index(ENTRIES),9,0),
                         ([],{'branch_pages':0,'leaf_pages':0}))

    def test_one_leaf_includes_both_endpoints(self):
        self.assertEqual(range_scan(build_index([(1,1),(2,2)]),1,2)[0],[(1,1),(2,2)])

    def test_duplicates_cross_leaf_boundaries(self):
        root=build_index([(100,i) for i in range(4)]+[(101,4)],capacity=2)
        rows,counts=range_scan(root,100,100)
        self.assertEqual(rows,[(100,i) for i in range(4)])
        self.assertEqual(counts['leaf_pages'],3)

    def test_lower_than_minimum(self):
        self.assertEqual(range_scan(build_index(ENTRIES),0,79)[0],[])

    def test_higher_than_maximum(self):
        self.assertEqual(range_scan(build_index(ENTRIES),601,999)[0],[])

    def test_full_range_preserves_every_entry(self):
        self.assertEqual(range_scan(build_index(ENTRIES),0,999)[0],sorted(ENTRIES))

    def test_range_crosses_root_separator(self):
        self.assertEqual(range_scan(build_index(ENTRIES),480,560)[0],
                         [(480,12),(520,13),(560,14)])

    def test_leaves_have_equal_depth_and_correct_separators(self):
        root=build_index([(i,i) for i in range(123)],capacity=2)
        depths=[]
        def visit(page,depth):
            if not page.children:
                depths.append(depth)
                self.assertLessEqual(len(page.keys),2)
                return
            self.assertLessEqual(len(page.children),3)
            self.assertEqual(page.keys,[first_key(child) for child in page.children[1:]])
            for child in page.children:
                visit(child,depth+1)
        visit(root,0)
        self.assertEqual(len(set(depths)),1)

    def test_invalid_capacity(self):
        with self.assertRaises(ValueError):
            build_index([],capacity=1)

    def test_negative_key_or_document_id(self):
        for entries in ([(-1,0)],[(0,-1)]):
            with self.subTest(entries=entries):
                with self.assertRaises(ValueError):
                    build_index(entries)

    def test_duplicate_document_identity_rejected(self):
        with self.assertRaises(ValueError):
            build_index([(1,7),(2,7)])

    def test_seeded_ranges_match_linear_filter(self):
        rng=random.Random(331)
        for trial in range(200):
            entries=[(rng.randrange(21),i) for i in range(rng.randrange(120))]
            rng.shuffle(entries)
            lo,hi=rng.randrange(-2,24),rng.randrange(-2,24)
            root=build_index(entries,capacity=rng.randrange(2,6))
            expected=sorted(entry for entry in entries if lo<=entry[0]<=hi)
            with self.subTest(trial=trial):
                self.assertEqual(range_scan(root,lo,hi)[0],expected)


class PostgreSQLTests(unittest.TestCase):
    def test_fixture_distribution(self):
        self.assertEqual(sql('SELECT count(*),min(token_count),max(token_count),count(DISTINCT token_count) FROM btree_lesson.documents').strip(),
                         '100000|0|9999|10000')

    def test_equality_finds_all_duplicates(self):
        self.assertEqual(len(sql(NARROW).splitlines()),10)

    def test_range_returns_thirty_rows(self):
        self.assertEqual(sql('SELECT count(*) FROM btree_lesson.documents WHERE token_count BETWEEN 1234 AND 1236').strip(),'30')

    def test_ordered_limit(self):
        self.assertEqual(sql('SELECT token_count FROM btree_lesson.documents ORDER BY token_count LIMIT 5').splitlines(),['0']*5)

    def test_indexed_value_update_is_maintained(self):
        query='''BEGIN;
        UPDATE btree_lesson.documents SET token_count=1234 WHERE doc_id=1;
        SELECT count(*) FROM btree_lesson.documents WHERE token_count=1234 AND doc_id=1;
        SELECT count(*) FROM btree_lesson.documents WHERE token_count=37 AND doc_id=1;
        ROLLBACK;'''
        self.assertEqual(sql(query).splitlines(),['1','0'])

    def test_insert_visible_to_indexed_predicate(self):
        query="""BEGIN; INSERT INTO btree_lesson.documents VALUES (100001,1234,'New');
        SELECT count(*) FROM btree_lesson.documents WHERE token_count=1234; ROLLBACK;"""
        self.assertEqual(sql(query).strip(),'11')

    def test_delete_changes_result(self):
        query='''BEGIN; DELETE FROM btree_lesson.documents WHERE doc_id IN
        (SELECT min(doc_id) FROM btree_lesson.documents WHERE token_count=1234);
        SELECT count(*) FROM btree_lesson.documents WHERE token_count=1234; ROLLBACK;'''
        self.assertEqual(sql(query).strip(),'9')

    def test_index_uses_btree_access_method(self):
        query="""SELECT a.amname FROM pg_class c JOIN pg_am a ON a.oid=c.relam
        WHERE c.oid='btree_lesson.documents_token_count'::regclass"""
        self.assertEqual(sql(query).strip(),'btree')


if __name__=='__main__':
    unittest.main()
```

All 22 tests passed with CPython 3.13.11 and PostgreSQL 18.1. The standalone SQL examples were also executed, and the guided Python fragments were checked against the complete runnable model. These checks establish model range correctness and the fixture's query results; they do not prove database split, crash-recovery, concurrency, or performance guarantees. The read-only Python model intentionally implements none of those subsystems.

Stop the disposable database after the checks:

```bash
docker stop sde-btree-lesson-331
```

The startup --rm removes the container on exit, and temporary database storage is discarded. The verification container for this draft was stopped after checking the examples.

## 3.3.1.11 Closing thought

A B-tree earns its read advantage by maintaining an order that lets a query skip irrelevant regions and continue through the region it needs. Judge an index by how that saved work compares with row retrieval, write maintenance, and the actual question the service asks.

## Sources

- PostgreSQL 18, [Index Types](https://www.postgresql.org/docs/18/indexes-types.html), [Introduction to Indexes](https://www.postgresql.org/docs/18/indexes-intro.html), and [Indexes and ORDER BY](https://www.postgresql.org/docs/18/indexes-ordering.html). Support compatible comparisons, maintained access paths, planner choice, ordered traversal, and the interaction with LIMIT.
- PostgreSQL 18, [B-Tree Indexes](https://www.postgresql.org/docs/18/btree.html), particularly Implementation, and the PostgreSQL source's [B-tree implementation README](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/access/nbtree/README), REL_18_STABLE. Support internal/leaf page roles, tuple references, splits propagating upward, balanced routing, and duplicate representation. The Python packing model is an original simplification, not copied PostgreSQL storage code.
- PostgreSQL 18, [Index-Only Scans and Covering Indexes](https://www.postgresql.org/docs/18/indexes-index-only-scans.html) and [Heap-Only Tuples](https://www.postgresql.org/docs/18/storage-hot.html). Support separate index/heap storage, visibility-related heap access, and conditions permitting some updates to avoid new ordinary index entries.
- PostgreSQL 18, [Using EXPLAIN](https://www.postgresql.org/docs/18/using-explain.html), [CREATE INDEX](https://www.postgresql.org/docs/18/sql-createindex.html), and [ANALYZE](https://www.postgresql.org/docs/18/sql-analyze.html). Support plan instrumentation, bitmap/ordinary/sequential access choices, build syntax, and planner statistics. All numerical results in this lesson came from its own executed fixture.
- Python 3.13, [bisect — Array bisection algorithm](https://docs.python.org/3.13/library/bisect.html). Supports the left/right insertion-position semantics used for lower bounds and separator routing. The reference and tests ran on CPython 3.13.11.
- PostgreSQL 18, [psql](https://www.postgresql.org/docs/18/app-psql.html), and the PostgreSQL Docker community's [PostgreSQL Docker Official Image documentation](https://github.com/docker-library/docs/blob/master/postgres/README.md). Support script/output flags, error stopping, image initialization, local trust configuration, and the PostgreSQL 18 data-directory mount used by the disposable experiment.

Verified on: 2026-12-11
