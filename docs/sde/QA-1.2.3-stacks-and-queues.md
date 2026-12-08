<a id="topic-1-2-3"></a>

# 1.2.3 Stack/queue: monotonic stack, parentheses, BFS queue

A validator accepts `([)]` because it counts equal numbers of opening and closing brackets. A metrics processor repeatedly scans later samples to find the next higher value. A dependency explorer revisits the same service through several routes and grows its pending-work list unnecessarily. These failures share a question: which unfinished item should be considered next?

The answer depends on the relationship between items. Nested structures require the latest unfinished opener. A next-greater query keeps candidates whose answers are still unknown. Exploring by distance requires the oldest discovered work next. A stack or queue makes that order explicit; the correctness argument explains why it is the right order.

**Scope:** only [study unit 1.2.3](README.md#topic-1-2-3). Prerequisites are [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2), [1.1.3 List and deque operations](QA-1.1-foundations.md#topic-1-1-3), and [1.2.2 Hash-based membership](QA-1.2.2-hashing.md#topic-1-2-2). The graph vocabulary needed for a breadth-first queue is introduced here; the broader graph algorithms in roadmap 1.2.6 are not prerequisites. All service scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Copy the Python blocks in order into one file and run `python3 filename.py` without optimization flags so assertions execute. Numeric examples use integers and bounded-cost comparisons. Graph complexity assumes bounded-cost hashing and equality with well-distributed hashes, under the qualifications established in 1.1.3. Auxiliary space excludes input and returned output. These are single-threaded algorithms unless a synchronized queue is explicitly named.

## Stack and queue describe removal order

A **stack** removes the item added most recently: last in, first out, abbreviated LIFO. Add an item by pushing it and remove it by popping. In a Python list, `append(item)` pushes at the right end and `pop()` removes from that same end. A **queue** removes the oldest item: first in, first out, abbreviated FIFO. Enqueue adds at the back; dequeue removes from the front. A deque implements those operations using `append(item)` and `popleft()`.

```text
stack: push A, B, C -> remove C, then B, then A
queue: add  A, B, C -> remove A, then B, then C
```

These are behavioral contracts, not particular memory layouts. A deque can implement either order, while a list used carelessly can implement FIFO with avoidable shifting. As explained in 1.1.3, repeatedly calling `list.pop(0)` can make draining `n` pending items quadratic. The structures here need endpoint operations, not middle indexing or searching.

| Requirement | Pending item to remove next | Suitable structure |
| --- | --- | --- |
| Close the latest unfinished bracket | Most recent opener | Stack |
| Resolve the latest smaller candidates | Top unresolved candidates | Monotonic stack |
| Explore in increasing number of links | Oldest discovered vertex | FIFO queue |

Popping an empty list or deque raises `IndexError`. The algorithms guard that operation because an empty pending structure can be meaningful state: a closer has no opener, or a search has no remaining work. Choosing the exception policy belongs to the algorithm's contract rather than to the container alone.

## Parentheses: the stack is the unfinished nesting

For one bracket type, such as `(` and `)`, a running balance can validate a string: increment on an opener, decrement on a closer, reject any negative prefix, and require a final balance of zero. Final counts alone do not suffice; `)(` has equal totals but an invalid first prefix.

Multiple bracket types require remembering order as well as count. In `([)]`, the third character cannot close the first opener while the second opener remains unfinished. The next closer must match the top of the stack. After every valid prefix, the stack contains exactly the unmatched openers in their opening order. That is the invariant we maintain.

```text
input prefix    stack, bottom -> top
(               (
([              ( [
([)             mismatch: ')' needs '('; top is '['
```

For a matching closer, removing the top opener leaves exactly the unmatched enclosing structures. A closer with an empty stack is invalid immediately. At the end, an empty stack means every opener closed in the right order; leftover entries mean an incomplete structure.

The function below accepts only bracket characters. It checks that input contract before validating nesting, so even an invalid character after an early nesting error is reported consistently as `ValueError`. A well-formed bracket alphabet with bad nesting returns `False` instead.

```python
def balanced_brackets(text):
    matching = {")": "(", "]": "[", "}": "{"}
    opening = set(matching.values())
    allowed = opening | set(matching)
    if any(char not in allowed for char in text):
        raise ValueError("only bracket characters are accepted")

    stack = []
    for char in text:
        if char in opening:
            stack.append(char)
        elif not stack or stack.pop() != matching[char]:
            return False
    return not stack


assert balanced_brackets("")
assert balanced_brackets("([]{})")
assert balanced_brackets("[({})]")
assert not balanced_brackets("([)]")
assert not balanced_brackets(")(")
assert not balanced_brackets("((")
for invalid in ("a", ")a", "( )"):
    try:
        balanced_brackets(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("non-bracket input must fail validation")
```

This function expects a string. Validation and nesting analysis each scan at most `n` characters, so total time is `O(n)`. Auxiliary space is `O(d)`, where `d` is the maximum number of simultaneously unmatched openers encountered, and at most `O(n)`. For one bracket type, the balance-only alternative needs `O(1)` auxiliary state under the bounded-cost arithmetic model; several types need the nesting information represented here.

A real language parser must distinguish brackets inside string literals, comments, and escaped text. A **parser** interprets input according to a language's grammar, its rules for valid structure. This bracket recognizer does not perform that job and should not be treated as a validator for arbitrary Python, SQL, or JSON. For externally supplied input, a length or nesting-depth limit may also be a requirement: linear-time processing can still retain an unacceptably large stack.

## Monotonic stacks: keep candidates until their answer arrives

Suppose each integer sample needs the index of the next strictly greater sample to its right. “Next” means the smallest later index with a greater value, not the greatest value anywhere later. A separate scan from every position can inspect `O(n**2)` pairs when values are decreasing.

A **monotonic stack** maintains values in one ordered direction. Here the stack stores indices of unresolved samples, and their values are nonincreasing from bottom to top. Indices are retained because the answer concerns positions; duplicate values at different positions remain distinct candidates.

When a new sample is greater than the top candidate's value, it resolves that candidate. Pop the candidate and record the current index. Continue while the new sample also resolves the next candidate, then push the current index as another unresolved position.

```text
values: [2, 2, 1, 3]

before index 3: pending indices [0, 1, 2]
                pending values [2, 2, 1]
new value 3:    pop 2 -> answer[2] = 3
                pop 1 -> answer[1] = 3
                pop 0 -> answer[0] = 3
                push 3
```

Why is the current position the first greater one for every popped candidate? If a greater value had arrived earlier, that candidate would already have been popped when it arrived. Every still-pending candidate therefore has no intervening greater value. The new value resolves it at the earliest possible position.

```python
def next_greater_indices(values):
    answer = [None] * len(values)
    pending = []
    for index, value in enumerate(values):
        while pending and values[pending[-1]] < value:
            answer[pending.pop()] = index
        pending.append(index)
    return answer


assert next_greater_indices([]) == []
assert next_greater_indices([7]) == [None]
assert next_greater_indices([2, 2, 1, 3]) == [3, 3, 3, None]
assert next_greater_indices([1, 2, 3]) == [1, 2, None]
assert next_greater_indices([3, 2, 1]) == [None, None, None]
assert next_greater_indices([3, 3]) == [None, None]
```

The function requires a finite indexed sequence of comparable integers. `None` means no qualifying later index exists. Remaining stack entries receive that result without an additional pass because the output was initialized with `None`.

Each index is pushed once and popped at most once. Summing across the whole run bounds stack removals by `n`; the comparisons that terminate each iteration's `while` add only linear work. Including list growth, the total is `O(n)` amortized time, with `O(n)` auxiliary stack space and `O(n)` output space. The nested loop is not quadratic because no popped candidate can return. A single large new value can still cause many pops in one iteration, so the aggregate bound is not a constant per-sample latency guarantee.

The strict inequality is consequential. Equal values remain pending because they do not answer a strictly-greater query. Changing the question to “next greater or equal” changes which candidates can be resolved and therefore changes the comparison. A reverse-direction scan can solve the same problem while maintaining a different invariant; copying its comparison rule into this forward scan without understanding that invariant is an easy way to mishandle duplicates.

In a hypothetical metrics investigation, converting the returned position to a waiting distance is subtraction: if `j` is the answer for `i`, the delay in samples is `j - i`. It is not elapsed time unless samples have a known timing relationship. The algorithm also needs access to values at pending positions; an unbounded streaming variant must account for storing unresolved values and their eventual answers rather than assuming constant memory.

## Breadth-first search: the queue preserves distance order

A **graph** represents entities as vertices and relationships as edges. A directed edge `u -> v` permits moving from `u` to `v`; it does not imply the reverse move. A **path** is a sequence of such moves. An adjacency list stores each vertex's outgoing neighbors. This is enough vocabulary to study the queue; other graph algorithms are covered separately in [roadmap 1.2.6](README.md#topic-1-2-6).

**Breadth-first search**, abbreviated BFS, explores vertices in increasing number of edges from a chosen start. The start has distance zero. Its neighbors have distance one; newly discovered neighbors of those vertices have distance two, and so on. These distance groups are called levels.

```text
s -> a -> goal
 \-> b -> goal

queue, front -> back:
[s] -> [a, b] -> [b, goal] -> [goal] -> []
```

Both `a` and `b` lead to `goal`. Once `a` discovers it, record its distance before enqueuing it. When `b` later encounters `goal`, that record shows it is already discovered, even though it may not have been processed yet. Discovery means a vertex has entered the search; processing means its outgoing edges have been examined. They are different events.

The queue contains vertices in nondecreasing distance order. Processing a distance-`d` vertex appends newly discovered distance-`d+1` vertices behind the remaining distance-`d` vertices. Consequently, first discovery assigns the shortest edge-count distance: any shorter predecessor path would have been explored from an earlier level already. Marking at enqueue time also ensures each vertex is enqueued at most once.

```python
from collections import deque


def bfs_distances(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    distance = {start: 0}
    pending = deque([start])
    while pending:
        node = pending.popleft()
        for neighbor in graph[node]:
            if neighbor not in graph:
                raise ValueError("every reachable neighbor must be a vertex")
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                pending.append(neighbor)
    return distance


graph = {
    "s": ["a", "b"],
    "a": ["goal"],
    "b": ["goal", "s"],
    "goal": [],
    "isolated": [],
}
assert bfs_distances(graph, "s") == {
    "s": 0, "a": 1, "b": 1, "goal": 2
}
assert bfs_distances({"x": ["x", "x"]}, "x") == {"x": 0}
assert bfs_distances({"s": ["t", "t"], "t": []}, "s") == {"s": 0, "t": 1}
for malformed, start in (({}, "s"), ({"s": ["missing"]}, "s")):
    try:
        bfs_distances(malformed, start)
    except ValueError:
        pass
    else:
        raise AssertionError("missing reachable vertices must fail")
```

The input must be a finite dictionary from hashable vertex labels to finite neighbor sequences. The graph must remain stable during traversal. All vertices, including those with no outgoing edges, should have dictionary entries. The function checks missing neighbors only in the reachable region; it does not validate unreachable graph data. Cycles, self-edges, and repeated neighbor entries are permitted. Unreachable vertices are omitted from the returned distance map.

Let `V_r` be the number of vertices reachable from the start and `E_r` the number of outgoing adjacency entries scanned for those vertices, including repeated entries. Each vertex enters and leaves the queue once, and each such adjacency entry is inspected once. Expected time is `O(V_r + E_r)`, returned storage is `O(V_r)`, and worst-case auxiliary queue storage is `O(V_r)`. Using the distance dictionary for both discovery membership and output avoids a second set, but it does not eliminate the output's retained memory.

Replacing `popleft()` with `pop()` removes the FIFO ordering guarantee. Exploring a branch first can discover a vertex through a longer path before a shorter branch is examined; keeping that first distance then gives a wrong shortest-path result. Delaying discovery marking until removal is another separate change: duplicates can accumulate in the queue. A removal-time design with duplicate suppression can still be correct, but it no longer inherits this implementation's one-enqueue-per-vertex argument. Without suppression, cycles can cause endless repeated work.

BFS minimizes the number of edges, not arbitrary costs. If `s -> goal` costs 100 units while `s -> a -> goal` costs two units in total, the one-edge route is shortest by edge count and more expensive. A queue's FIFO behavior does not resolve that changed optimization problem. In a service map, following links also does not establish execution readiness: a job with several prerequisites cannot run merely because one route reached it. Reachability, shortest paths, and dependency scheduling require different conditions.

## An algorithm queue is not a durable job system

The examples run within one invocation and keep pending work in memory. If the process stops, these functions provide no saved frontier, no recovery record, and no guarantee that an external effect occurs once. A BFS over a static in-memory map makes a narrower claim than a crawler or job processor whose neighbors arrive through network calls.

A deque with `maxlen` is not a safe way to cap accepted pending work when dropping items is forbidden. Appending to a full bounded deque evicts from the opposite end. For BFS, that can discard a discovered vertex before its outgoing edges are processed, silently making some reachable vertices disappear from the result.

A synchronized `queue.Queue` serves a different need: safely exchanging work between threads. A positive `maxsize` bounds queued item count; a nonblocking enqueue raises `Full` when no slot is available. Blocking enqueue can instead wait for a consumer to free capacity. This can support **backpressure**, meaning producers are slowed or refused when consumers cannot keep up. It still does not persist work across a crash.

```python
from collections import deque
from queue import Empty, Full, Queue

recent = deque(["a", "b"], maxlen=2)
recent.append("c")
assert list(recent) == ["b", "c"]  # oldest item was evicted

pending_jobs = Queue(maxsize=2)
pending_jobs.put_nowait("a")
pending_jobs.put_nowait("b")
try:
    pending_jobs.put_nowait("c")
except Full:
    pass
else:
    raise AssertionError("full queue must reject nonblocking insertion")
assert pending_jobs.get_nowait() == "a"
assert pending_jobs.get_nowait() == "b"
try:
    pending_jobs.get_nowait()
except Empty:
    pass
else:
    raise AssertionError("empty queue must reject nonblocking removal")
```

These checks exercise queue capacity and FIFO removal without creating threads or depending on timing. An item-count bound is not a bound on bytes if each item can retain a large payload. Waiting inside the same thread that must also consume work can also prevent progress: blocking is a coordination choice, not an automatic fix for unlimited growth.

Individual thread-safe container operations do not make a compound check-then-remove sequence atomic. For example, another consumer can remove the final item between an emptiness check and a removal. Synchronized queue methods report availability through their blocking behavior or exceptions; application-level processing, acknowledgment, retries, and authorization remain separate responsibilities.

## Try it yourself: change the comparison, then defend the invariant

Change `next_greater_indices` to return the next **greater-or-equal** index. For `[2, 2, 1, 3]`, predict every returned position before editing the code. Explain which comparison changes, whether equal values may remain together on the stack, and whether the linear aggregate cost still holds.

As a second reasoning check, consider a BFS with `deque(maxlen=1)` on the earlier diamond-shaped graph. If `s` enqueues `a` followed by `b`, which vertex is evicted? If only `a` has an edge to a new vertex `only_a`, can recording `a` as discovered repair the missing exploration?

### Solution and reasoning

For greater-or-equal, a new value resolves a pending candidate when `candidate <= new_value`. Equal values are therefore popped instead of remaining together, leaving strictly decreasing values on the pending stack. The answers are `[1, 3, 3, None]`. Every index is still pushed once and popped at most once, so time remains `O(n)` amortized with `O(n)` auxiliary and output storage.

```python
def next_greater_or_equal_indices(values):
    answer = [None] * len(values)
    pending = []
    for index, value in enumerate(values):
        while pending and values[pending[-1]] <= value:
            answer[pending.pop()] = index
        pending.append(index)
    return answer


assert next_greater_or_equal_indices([2, 2, 1, 3]) == [1, 3, 3, None]
assert next_greater_or_equal_indices([3, 3]) == [1, None]
assert next_greater_or_equal_indices([]) == []
```

With `maxlen=1`, appending `b` evicts `a`. The distance map may still contain `a`, but no queued item remains to expand its outgoing edges. A discovery record is not a substitute for unfinished work. If dropping is forbidden, the capacity policy must reject, pause, or safely store work rather than silently remove it.

## Verify with independent small cases

A **test oracle** supplies expected answers by a separate method. For bracket strings, repeatedly remove adjacent matching pairs: every valid nonempty nested structure contains an innermost matching pair, and removing one preserves validity. A string that reduces to empty is valid; a nonempty string with no removable pair is not. This is deliberately a small-input oracle, not the efficient implementation.

For next-greater results, directly scan later positions. For BFS, the oracle below repeatedly extends known paths by one edge from a snapshot of earlier distances, rather than using a queue. A shortest path in a three-vertex graph needs at most two edges: a longer shortest path would repeat a vertex, whose intervening cycle could be removed. Two extension rounds therefore suffice for these test graphs.

```python
from itertools import product


def brackets_by_reduction(text):
    while True:
        reduced = text.replace("()", "").replace("[]", "").replace("{}", "")
        if reduced == text:
            return text == ""
        text = reduced


for length in range(7):
    for chars in product("()[]{}", repeat=length):
        text = "".join(chars)
        assert balanced_brackets(text) == brackets_by_reduction(text)

for length in range(7):
    for values in product((-1, 0, 2), repeat=length):
        strict, inclusive = [], []
        for i, value in enumerate(values):
            strict.append(next(
                (j for j in range(i + 1, length) if values[j] > value), None
            ))
            inclusive.append(next(
                (j for j in range(i + 1, length) if values[j] >= value), None
            ))
        assert next_greater_indices(values) == strict
        assert next_greater_or_equal_indices(values) == inclusive

# Every directed graph on three labeled vertices, including self-edges.
nodes = (0, 1, 2)
edges = [(u, v) for u in nodes for v in nodes]
for present in product((False, True), repeat=len(edges)):
    graph = {node: [] for node in nodes}
    for enabled, (u, v) in zip(present, edges):
        if enabled:
            graph[u].append(v)
    for start in nodes:
        expected = {start: 0}
        for _ in range(len(nodes) - 1):
            previous = dict(expected)
            for node, distance in previous.items():
                for neighbor in graph[node]:
                    candidate = distance + 1
                    expected[neighbor] = min(
                        expected.get(neighbor, len(nodes) + 1), candidate
                    )
        assert bfs_distances(graph, start) == expected
```

The bracket search covers missing openers, missing closers, mixed nesting, and crossed types. The stack search includes equality and decreasing runs, where unresolved state is largest. The graph search covers cycles, self-edges, unreachable vertices, and competing routes. Separate examples check repeated edges, invalid input, and queue-capacity failures. These finite experiments complement the invariants; they are not benchmarks or proofs about concurrent execution.

## Closing thought

A pending-work structure is part of the algorithm's reasoning: its removal order decides which information becomes usable next. Keep that order, the discovery rule, and the capacity policy explicit, and a small stack or queue becomes something you can explain and defend rather than merely recognize.

## Sources

- [Python 3.13 Tutorial: Using Lists as Stacks](https://docs.python.org/3.13/tutorial/datastructures.html#using-lists-as-stacks) — LIFO operations and, in the following queue section, why FIFO front removal from a list is unsuitable for repeated use.
- [Python 3.13: collections.deque](https://docs.python.org/3.13/library/collections.html#collections.deque) — endpoint operations, empty-removal exceptions, bounded-deque eviction, and the documented scope of thread-safe append/pop behavior.
- [MIT 6.006, Lecture 13: Breadth-First Search](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/1208e162775f6f5cedfbb9f2b694ede0_MIT6_006F11_lec13.pdf) — Fall 2011 lecture notes, especially pages 4–6, supporting level discovery, adjacency-list traversal costs, and shortest paths measured in edges.
- [Python 3.13: queue — A Synchronized Queue Class](https://docs.python.org/3.13/library/queue.html) — bounded queue capacity, blocking and nonblocking operations, `Full`/`Empty`, and thread coordination.

Verification evidence: all six Python blocks were executed in order with assertions enabled on CPython 3.13.11. They passed, including 55,987 bracket strings checked by pair reduction, 1,093 numeric sequences checked by direct scans for both monotonic-stack variants, and 1,536 directed-graph/start combinations checked by independent path extension. Explicit cases also checked invalid bracket characters, missing reachable vertices, repeated edges, bounded-deque eviction, and synchronized queue capacity failures. Relative links, roadmap ID, ASCII diagram widths, and all four source documents were checked. No concurrency, timing, or memory benchmark is claimed; no unresolved factual verification gap was identified within the stated scope.

Verified on: 2026-12-08
