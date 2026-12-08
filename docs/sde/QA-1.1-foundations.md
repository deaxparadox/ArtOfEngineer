<a id="topic-1-1"></a>

# 1.1 Foundations

A document-processing worker handles a hundred records comfortably. With ten thousand, it appears to stall. Each record still takes the same amount of useful work; the worker spends its growing budget checking whether it has seen a record before and removing the next record from a Python list. Two innocent-looking operations have become the workload.

Before adding machines, we need a way to predict how work grows, and a way to choose containers whose mechanisms fit that work. This lesson develops both. The same reasoning applies to request deduplication, background-job queues, and selecting a few high-scoring documents for a generative AI application.

**Scope:** [roadmap topic 1.1](README.md#topic-1-1), including study units 1.1.1–1.1.5. You need basic Python functions, loops, indexing, and assertions. New container concepts are introduced here; no later algorithm lesson is assumed. All engineering scenarios below are hypothetical.

**Execution assumptions:** the Python blocks are independent runnable examples using only the standard library and Python 3.13-compatible syntax. Copy a block into a file and run `python3 filename.py` without optimization flags, so its `assert` checks execute. Runtime claims are checked against Python 3.14 documentation and CPython v3.14.0 source. Implementation costs refer to CPython, the Python implementation written primarily in C, under the cost assumptions explained next. Other implementations can preserve behavior with different costs.

<a id="topic-1-1-1"></a>

## 1.1.1 Big-O time and space complexity

### Count the work before timing it

An **algorithm** is a procedure for producing an answer. Its time complexity describes how the amount of work grows with input size; its space complexity describes how memory requirements grow. Neither is a duration or a byte count by itself.

First name the input size. For a batch, `n` might mean records; for text processing, total characters may matter more. If a function compares `n` requests against `m` allowed identifiers, preserve both variables. Calling everything `n` hides which constraint is causing the cost.

A **cost model** states which operations we count as one unit. In initial analyses, reading a list slot, assigning a reference, and comparing bounded-size integers each cost constant time. A reference is a way to refer to an existing object without copying that object. These assumptions let us understand the container's work separately from its contents.

The assumptions have limits. Python integers can grow beyond machine-sized values; arithmetic on them is not generally constant time in their number of digits. Hashing a newly encountered long string or comparing strings with a long common prefix can depend on string length. A custom comparison method can do arbitrary work. If those costs grow with the input, include them in the model.

Consider looking for a missing identifier in a list. The algorithm must compare it against every candidate. If checking each candidate costs one unit, the work is proportional to `n`. Looking at `items[0]` needs one indexed access regardless of list length, provided the list is nonempty.

**Big-O**, written `O(f(n))`, gives an asymptotic upper bound: beyond some input size, the work is at most a constant multiple of `f(n)`. “Asymptotic” means concerned with growth as the input becomes large. Formally, there must be positive constants `c` and `n0` such that `T(n) <= c * f(n)` for every `n >= n0`.

For `T(n) = 3*n + 20`, choose `c = 4` and `n0 = 20` to obtain an `O(n)` bound. Constants and lower-order terms disappear from this growth description. They still matter when measuring real workloads.

**Big-Omega**, `Omega(f(n))`, gives a lower bound; **Big-Theta**, `Theta(f(n))`, gives matching upper and lower bounds. A full linear scan is `Theta(n)` under our model. It is also technically `O(n**2)`, but that looser upper bound is less informative. Use a tight bound when you can justify one.

The bound and the case are separate decisions. List search has a constant-time best case when the first item matches and a linear worst case when no item matches. An **average-case** claim averages across an explicitly assumed distribution of inputs. Big-O does not automatically mean worst case, and “average” does not mean whatever happened on your laptop.

| Growth | Mechanism | Effect of doubling a large input |
| --- | --- | --- |
| `Theta(1)` | One indexed list access | Roughly unchanged work |
| `Theta(log n)` | Repeatedly halve a search range | About one extra halving |
| `Theta(n)` | Inspect every item once | Roughly twice the work |
| `Theta(n log n)` | Typical comparison-sort bound | A little more than twice |
| `Theta(n**2)` | Compare every pair | Roughly four times |
| `Theta(2**n)` | Visit every subset with constant work per visit | Twice the work per added item |

Here `log` means logarithm: the number of repeated divisions needed to reach a fixed size. Logarithm bases differ only by a constant factor. The table predicts counted work, not measured execution time.

There are `2**n` subsets of `n` distinct items because each item is either included or excluded. Visiting those possibilities with constant work per visit differs from constructing a separate list for every subset. Each item appears in half the subsets, so those lists contain `n * 2**(n-1)` element references in total for `n >= 1`. Materializing all of them therefore takes `Theta(n * 2**n)` time and output space. Always include the work required to represent the answer.

### Compose costs from the actual operations

Two consecutive scans add: `Theta(n) + Theta(n) = Theta(n)`. A loop over `n` items containing a full scan of `m` items gives `Theta(n*m)`. Nested syntax alone does not prove quadratic work. If the inner loop always runs five times, the result is still linear. If one index advances only forward across the entire input, count its total advances rather than multiplying loop lengths mechanically.

For unordered pairs of distinct positions, the inner work decreases each time:

```text
first position 0 -> n - 1 later positions
first position 1 -> n - 2 later positions
...
first position n - 2 -> 1 later position

total = n * (n - 1) / 2
```

The sum is `Theta(n**2)`, even though we never compare a pair twice. Conversely, stopping early can improve a particular run without changing the worst-case bound.

Here are two ways to retain the first occurrence of every identifier. A **set** stores distinct values and supports membership tests; [1.1.3](#topic-1-1-3) explains its mechanism and assumptions.

```python
def unique_with_list(ids):
    result = []
    for item in ids:
        if item not in result:
            result.append(item)
    return result


def unique_with_set(ids):
    seen = set()
    result = []
    for item in ids:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


for values in ([], [7], [2, 2, 1, 2, 1], list(range(50))):
    assert unique_with_list(values) == unique_with_set(values)
assert unique_with_set([2, 2, 1, 2]) == [2, 1]
```

With all values distinct, the first function performs membership scans of lengths `0, 1, ..., n-1`, totaling `n*(n-1)/2` candidate comparisons. With all values equal, the result stays length one and its work is linear. The second function takes expected `Theta(n)` time for bounded-cost hashing and equality with well-distributed hashes, including amortized insertion costs. Its collision-heavy worst case can be quadratic. The functions are equivalent here only for values usable as set members; lists inside `ids` would work in the first function but fail in the second.

### Space means peak live storage

**Auxiliary space** is extra working storage beyond the input, commonly excluding the returned output; say whether you use that convention. With `u` distinct identifiers, the first function uses `O(1)` auxiliary space beyond its `Theta(u)` output list. The second also holds a `Theta(u)` set, so it uses `Theta(u)` auxiliary space and `Theta(u)` output space. Both have `O(n)` total additional space, but their retained objects and constants differ.

Measure peak storage that exists simultaneously. Allocating and discarding a temporary list in each iteration can create large cumulative allocation traffic without keeping all those lists alive at once. A recursive function also consumes call-stack space: each unfinished call retains its local state. A chain of `n` pending calls therefore uses `Theta(n)` stack space even when each call has only a few variables.

An iterator, an object that yields values incrementally, can avoid materializing an entire output. It cannot make an exact “have I ever seen this identifier?” set bounded for an unlimited stream of distinct identifiers. A retention window changes the requirement; a database moves storage elsewhere. Neither makes the original storage requirement vanish.

Complexity helps reject an unsuitable design before benchmarking it. Measurement then answers questions complexity cannot: actual constants, allocation pressure, and whether a database or external model call dominates elapsed time. A bound on local computation is not a guarantee about whole-request latency.

We have counted whole algorithms; next we need to explain why some individual operations are occasionally expensive even when their long-run cost is small.

<a id="topic-1-1-2"></a>

## 1.1.2 Amortized complexity

### Pay for a sequence, including its expensive steps

Suppose a list has room for eight references and already contains eight items. Appending a ninth may require a larger storage area and copying the existing references. That append can take linear time. Yet repeatedly appending `n` items to an initially empty CPython list takes linear total work under the usual allocation model.

**Amortized analysis** bounds the total cost of a sequence of operations and distributes that cost across the operations. It makes no assumption about randomly chosen inputs. An amortized constant bound permits occasional expensive operations; it does not promise constant time for each operation.

To see why the bound works, use an illustrative dynamic array, an array whose storage grows when necessary. Double its capacity whenever it fills. This is a teaching model, not CPython's exact growth policy.

```text
capacity 1: write A
capacity 2: copy A, write B
capacity 4: copy A B, write C; later write D
capacity 8: copy A B C D, write E; continue
```

For `n` appends, there are `n` writes of newly appended references. Growth copies `1 + 2 + 4 + ...` old references. The last copied power of two is less than `n`, so the geometric sum is less than `2*n`. Total writes plus copies are less than `3*n`: `Theta(n)` work for the sequence and `Theta(1)` amortized per append. A growth-triggering append still costs `Theta(n)` by itself.

The proof depends on proportional spare capacity. Adding exactly one slot at every growth would copy `1 + 2 + ... + (n-1)` references and produce quadratic total work. Growing by a fixed factor greater than one keeps the sum linear, though smaller growth factors can increase copying constants. CPython v3.14.0 overallocates proportionally with rounding and special handling for bulk growth; it does not simply double. The source explicitly connects this policy to linear amortized work for repeated appends.

We can reproduce the doubling proof using counters rather than noisy timings. This executable model counts hypothetical array operations; it does not measure Python's allocator or implement an actual dynamic array.

```python
def doubling_cost(n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    size = capacity = copies = 0
    for _ in range(n):
        if size == capacity:
            copies += size
            capacity = max(1, 2 * capacity)
        size += 1
    return copies, n  # old references copied, new values written


assert doubling_cost(9) == (15, 9)
for n in range(1, 1025):
    copies, writes = doubling_cost(n)
    assert copies < 2 * n
    assert copies + writes < 3 * n
assert doubling_cost(0) == (0, 0)
```

For nine appends, copying costs `1+2+4+8 = 15`, plus nine new writes. The assertions check the aggregate bound across growth boundaries, where a timing sample could otherwise mislead.

### Amortized, expected, and worst-case answer different questions

| Claim | What it describes | What it does not promise |
| --- | --- | --- |
| Worst-case `O(n)` for one append | A resize can move existing references | Every append costs linear time |
| Amortized `O(1)` append | Linear total work across repeated appends | A fixed per-operation deadline |
| Expected `O(1)` hash lookup | Few probes under hashing assumptions | Protection from every collision pattern |

A **probe** is an inspection of a candidate table location. Hash containers can require both kinds of qualification: lookups depend on hash distribution, while insertions also occasionally resize their storage. Expected and amortized are compatible, not interchangeable.

For a latency-sensitive service, an acceptable total processing cost can coexist with an unacceptable individual pause. Resizing also requires memory headroom; running out of memory is not ruled out by a complexity proof. A deque, introduced next, avoids moving the entire existing sequence for each endpoint growth, though it still needs allocations and provides no fixed execution deadline.

The next choice is therefore concrete: which operations should the container make cheap?

<a id="topic-1-1-3"></a>

## 1.1.3 Python list, dict, set, and deque

### Match the representation to the access pattern

A list is an ordered, mutable sequence, where mutable means its contents can change. In CPython it uses an array of references. Indexing jumps directly to a slot; inserting near the front moves later references to make room. The objects themselves need not move.

A **dictionary**, or `dict`, maps unique keys to values. A **hash function** converts a key into an integer used to locate candidate storage positions. A **hash table** uses those integers to organize entries. A **collision** occurs when different keys compete for the same candidate location; equality checks distinguish keys and probing finds other locations. CPython dictionaries and sets use hash tables, with different implementation details.

A value is **hashable** if it has a hash that stays stable during its lifetime and obeys the rule that equal values have equal hashes. Hashable values can be dictionary keys or set members. Strings and integers qualify. Lists and dictionaries do not. A tuple, an immutable sequence, qualifies only if all its elements are hashable. Immutability alone is not the full contract, particularly for user-defined classes.

A `set` keeps unique hashable members without associated values. Its iteration order is not a supported ordering contract. A dictionary preserves insertion order as a Python guarantee; updating an existing key does not reposition it, while deleting and reinserting puts it at the end. Ordering guarantees and lookup complexity are separate properties.

A **deque**, pronounced “deck,” is a double-ended queue: it supports adding and removing items at either end. CPython stores its references in linked blocks. End operations change an endpoint and sometimes acquire or release a block, rather than shifting all remaining entries.

```text
list front removal:
[A B C D] -> [B C D]
             shift B, C, D toward the front

deque front removal:
left -> [A B] -> [C D] <- right
remove A; advance left endpoint
```

These diagrams show the source of the cost difference, not exact memory layouts. Lists remain preferable when random indexed access is central; deque indexing must traverse blocks toward interior positions.

The table assumes `n` current items and bounded-cost hashing, equality, and comparisons. Average hash costs require well-distributed hashes; resizing costs are included through amortization. It describes container work, excluding arbitrary user callbacks and allocator delays.

| Operation | List | Dictionary / set | Deque |
| --- | --- | --- | --- |
| Indexed access | `O(1)` | Not positional containers | `O(1)` near ends; `O(n)` in middle |
| Membership by value/key | `O(n)` | Expected `O(1)`, worst `O(n)` | `O(n)` |
| Append at right | Amortized `O(1)`, worst `O(n)` | Insertion: expected amortized `O(1)`; see rebuild qualification below | `O(1)` endpoint work |
| Remove at left | `O(n)` | No queue semantics | `O(1)` endpoint work |
| Insert/remove in middle | `O(n)` | Delete by key: expected `O(1)`, worst `O(n)` | `O(n)` |
| Copy all items | `O(n)` | `O(n)` for ordinary compact tables | `O(n)` |

For dictionaries, `x in d` tests keys. Checking `x in d.values()` scans values and is generally linear. Dictionary deletion uses `del d[key]`; set removal uses `remove` or `discard`. Missing `remove` raises `KeyError`, whereas `discard` tolerates absence. Empty `list.pop()` and `deque.popleft()` raise `IndexError`; missing `d[key]` raises `KeyError`; `d.get(key, default)` returns the default without inserting it. These exceptions indicate invalid assumptions about current state and should be handled according to the application's requirements.

For a table of size proportional to its `n` current entries, a non-resizing insertion can take `O(n)` work under heavy collisions. An insertion that triggers a resize has a different worst case in CPython v3.14.0: rebuilding the table can itself take `O(n**2)` probing work. The dictionary rebuild reinserts stored hashes into a new index, and the set rebuild likewise searches for a free slot for each stored entry. If all hashes are identical, later entries repeatedly traverse positions occupied by earlier entries. For the dictionary's probe sequence, the occupied-slot checks total `0 + 1 + ... + (n-1)`. Thus expected amortized constant-time insertion does not establish a linear worst-case bound for every individual insertion.

Collision-heavy keys can also make one lookup linear and building a table through repeated insertions quadratic overall. String hash randomization is not a universal constant-time guarantee for arbitrary keys. Expensive custom hash and equality methods can dominate even without many collisions. When handling untrusted workloads, limit batch size and key length as well as choosing a suitable algorithm.

### Repair the worker's hidden quadratic costs

Return to the opening worker. Draining a list with repeated `pop(0)` moves approximately `(n-1) + (n-2) + ... + 1` references. That is quadratic work before accounting for useful processing. Replacing membership scans with a set addresses a separate quadratic source.

```python
from collections import deque


def accepted_ids(ids):
    pending = deque(ids)
    seen = set()
    accepted = []
    while pending:
        item = pending.popleft()
        if item in seen:
            continue
        seen.add(item)
        accepted.append(item)
    return accepted


assert accepted_ids([]) == []
assert accepted_ids([3, 1, 3, 2, 1]) == [3, 1, 2]

recent = deque(maxlen=2)
for item in (10, 20, 30):
    recent.append(item)
assert list(recent) == [20, 30]
```

The loop takes expected linear time under our hashing assumptions and retains linear space in the worst case. `deque(ids)` first materializes the pending queue. If work only moves forward once and never needs additional enqueues, iterating over `ids` directly is simpler and avoids that copy. A deque becomes useful when processing adds more pending work or requires explicit removal.

A bounded deque's `maxlen` silently discards from the opposite end when appending to a full deque, as the final assertion demonstrates. That is useful for recent history, but dangerous for accepted jobs that must not disappear. It does not make producers wait for space. For coordinated producer/consumer work, consider the synchronized queue interfaces in the standard library; for crash survival, choose persistent storage with explicit recovery semantics.

The function's `seen` set provides deduplication only within one invocation. It neither coordinates multiple processes nor survives a restart, and it does not enforce tenant permissions. A service handling multiple tenants, meaning independently authorized customer groups, must include tenant scope in its identity rules. Even within one process, a compound “check, then insert, then act” sequence needs its own concurrency design; individual container operations do not make the whole business operation indivisible.

We can now choose a container for order or membership. Sometimes we also need a container that maintains just enough order, or accumulates information as data arrives.

<a id="topic-1-1-4"></a>

## 1.1.4 Python heapq, Counter, and defaultdict

### A heap maintains the next answer, not a fully sorted sequence

Suppose a worker should run the lowest-numbered priority first. Sorting all pending jobs after every arrival maintains more order than retrieving one next job requires.

A **binary min-heap** is a tree-shaped ordering stored in a list. A tree has a root and parent/child relationships; “binary” permits at most two children per parent. A binary heap also has a **complete** shape: every level is full except possibly the last, which fills from left to right. The **heap invariant**, a condition that must remain true after each valid operation, requires every parent to be no greater than either child. Consequently, the root is a minimum. Siblings and unrelated subtrees need not be ordered.

```text
          2
        /   \
       5     3
      / \
     9   7

list storage: [2, 5, 3, 9, 7]
parent i -> children 2*i + 1 and 2*i + 2
```

The diagram's list has no gaps: successive slots fill the tree level by level, preserving the complete shape. Its **height** is the greatest number of parent-to-child steps from the root to any node. For `n >= 1`, a complete binary tree has height `floor(log2(n))`, where `floor` rounds down and `log2` is the base-two logarithm. A binary tree without the complete-shape requirement could instead be a chain of height `n-1`; the ordering invariant alone does not give logarithmic height.

`heapq` operates on an ordinary list. `heappush` adds an item and moves it upward until order is restored; `heappop` removes the root, moves a final item into its place, and restores order downward. Each repair follows a path whose length is bounded by that logarithmic height. Repairs cost `O(log n)` comparisons; pushes also inherit occasional list-resize work, giving amortized `O(log n)` total container work rather than a strict worst-case allocation bound. Reading `heap[0]` costs `O(1)`. Popping an empty heap raises `IndexError`.

`heapify` builds a heap in `O(n)` time by repairing parents from the bottom upward. Most nodes are close to the bottom and require little or no movement: at most about `n/2**(h+1)` nodes can have height `h`, so summing work proportional to `h` across heights is linear. Building via `n` separate pushes instead gives an `O(n log n)` upper bound on repair work.

Jobs with equal priority expose a practical flaw in `(priority, payload)` entries. Python compares tuples lexicographically: it compares the first components, then the second if the first tie. Two dictionary payloads cannot be ordered with `<`. Add a unique sequence number before the payload so ties never reach the dictionaries.

```python
import heapq
from itertools import count

sequence = count()  # yields 0, 1, 2, ...
pending = []
for priority, name in ((2, "later"), (1, "first"), (1, "second")):
    payload = {"name": name}
    heapq.heappush(pending, (priority, next(sequence), payload))

names = []
while pending:
    _, _, payload = heapq.heappop(pending)
    names.append(payload["name"])
assert names == ["first", "second", "later"]
```

The counter supplies arrival order among equal priorities and avoids comparing payloads. It is unique only within this counter's scope. The heap does not supply durability, coordination between workers, or fairness against an endless stream of higher-priority jobs. Mutating a stored priority does not automatically repair the heap; remove/rebuild or use a deliberate update scheme. Searching for an arbitrary payload remains linear without a separate index.

`heappushpop(heap, x)` returns the smaller of `x` and the old minimum while retaining the larger; on an empty heap it returns `x`. `heapreplace(heap, x)` always removes an old minimum and inserts `x`, and raises `IndexError` on an empty heap. Replacing unconditionally is wrong when a new candidate should be rejected.

For example, keep the largest `k` scores using a min-heap containing at most `k` values. The root is the weakest retained candidate, so it is exactly the one to discard when a stronger score arrives:

```python
import heapq
from itertools import product


def largest_scores(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    heap = []
    for score in scores:
        if len(heap) < k:
            heapq.heappush(heap, score)
        else:
            heapq.heappushpop(heap, score)
    return sorted(heap, reverse=True)


# An independent full-sort result is the test oracle.
for size in range(5):
    for scores in product((-1, 0, 2), repeat=size):
        for k in range(7):
            assert largest_scores(iter(scores), k) == sorted(
                scores, reverse=True
            )[:k]
try:
    largest_scores([1], -1)
except ValueError:
    pass
else:
    raise AssertionError("negative k must fail")
```

The **oracle** is a separate, straightforward way to compute the expected answer. These tests cover empty input, duplicates, negatives, `k=0`, and `k` larger than the input. Correctness follows by induction: after each score, the heap contains the largest `min(k, items_seen)` scores. Until it fills, all scores belong. Once full, discarding the minimum from the retained scores plus the new score preserves exactly that property. Equal scores are interchangeable because this function returns values, not identities.

For `n` scores and `r = min(n, k)`, with positive integer `k`, time is `O(n log(r+1) + r log(r+1))`, including the final sort, and retained space is `O(r)`. For `1 < k <= n`, this is commonly expressed as `O(n log k)` time and `O(k)` space. For `k=1`, the scan is linear; `k=0` returns without consuming the input. A full sort may be simpler and faster when most items are needed; `heapq.nlargest` is the standard-library alternative to maintaining this heap yourself. Python 3.14 also adds explicit max-heap functions; the examples deliberately use the older min-heap interface.

This function assumes comparable numeric scores with no floating-point NaN values. NaN means "not a number" and represents an undefined numeric result; it does not obey ordinary ordering. In a document-ranking service, score computation, authorization filtering, and tie rules must be designed separately. Selecting the largest scores does not establish relevance or permission to disclose documents.

### Count occurrences and group records without repetitive setup

A `Counter` is a dictionary subclass for counts. Reading a missing key returns zero without inserting it. `update` adds counts rather than replacing them; `subtract` can retain zero and negative counts. Setting a count to zero does not delete its key. This matters for memory growth and for interpreting how many distinct keys remain stored.

A `defaultdict` is a dictionary subclass whose factory creates a value on a missing `d[key]` lookup. A factory is a callable invoked with no arguments, such as `list` to create a new empty list. The new value is inserted before being returned. `get` does not invoke the factory, so a lookup that appears similar can have different effects.

```python
from collections import Counter, defaultdict

counts = Counter(["ok", "ok", "retry"])
assert counts["missing"] == 0
assert "missing" not in counts
counts.update(["retry"])
assert counts.most_common(1) == [("ok", 2)]
counts.subtract({"retry": 3})
assert counts["retry"] == -1
counts["unused"] = 0
assert "unused" in counts
assert +counts == Counter({"ok": 2})  # keep positive counts

groups = defaultdict(list)
for tenant, job in (("a", "j1"), ("b", "j2"), ("a", "j3")):
    groups[tenant].append(job)
assert dict(groups) == {"a": ["j1", "j3"], "b": ["j2"]}
assert groups.get("unknown") is None
assert "unknown" not in groups
assert groups["unknown"] == []
assert "unknown" in groups
```

Equal counts in `most_common` follow first-encounter order, explaining why `"ok"` wins the tie. `+counts` creates a new Counter containing positive entries; it does not mutate the original. Treat negative counts as meaningful only when the domain supports them, such as a difference between two inventories.

For `n` bounded-cost hashable observations and `u` distinct keys, counting takes expected `O(n)` time and `O(u)` space. Grouping takes expected `O(n)` time and stores `O(n)` references across the group lists plus `O(u)` keys. Streaming the input avoids an initial input list but does not bound those groups. A `defaultdict` must receive `list`, not `list()`, and a factory returning the same shared list each time would mix groups. On externally supplied group names, even reading `groups[name]` can grow memory.

`Counter.most_common()` sorts all `u` stored keys, giving `O(u log u)` worst-case comparison work. In CPython v3.14.0, requesting a small positive `k` delegates to `heapq.nlargest`: for `1 < k < u` the bound is `O(u log k)` including output ordering; `k=1` uses a linear scan. Requesting at least `u` entries can use a full sort. These implementation details explain costs; the documented result ordering is the behavior to depend on.

We have maintained partial order and accumulated groups. The final foundation is controlling full order and recognizing the copies that sequence syntax can conceal.

<a id="topic-1-1-5"></a>

## 1.1.5 Sorting with a key function and slicing

### Separate records from the values used to order them

A job record may contain a tenant, a score, and descriptive text. The desired order rarely matches a comparison of the entire record. A **key function** extracts the value used for sorting. Python's `sorted(iterable, key=...)` returns a new list; `items.sort(key=...)` rearranges an existing list and returns `None`.

Both are **stable**: records with equal keys retain their original relative order, including with `reverse=True`. This is a Python guarantee. It supports compound ordering without comparing unrelated payloads. A tuple key considers its fields in order; to sort score descending and name ascending, negate the numeric score alone. `reverse=True` on the whole tuple would reverse both fields.

```python
jobs = [
    {"name": "beta", "score": 8, "arrival": 0},
    {"name": "alpha", "score": 9, "arrival": 1},
    {"name": "alpha", "score": 9, "arrival": 2},
]
calls = []


def ranking_key(job):
    calls.append(job["arrival"])
    return (-job["score"], job["name"])


ranked = sorted(jobs, key=ranking_key)
assert [job["arrival"] for job in ranked] == [1, 2, 0]
assert len(calls) == len(jobs)
assert [job["arrival"] for job in jobs] == [0, 1, 2]
result = jobs.sort(key=lambda job: job["score"], reverse=True)
assert result is None
assert [job["arrival"] for job in jobs] == [1, 2, 0]
```

The key is evaluated once per input item during a successful sort. It is not recomputed for every comparison. Keep it deterministic and free of external effects in application code; the `calls` list above only makes evaluation count observable. Missing fields raise `KeyError`; incompatible key types can raise `TypeError`. Validate records before sorting and do not assume a failed in-place sort leaves the original order intact. Mutating the list during sorting violates its operating assumptions.

Under bounded-cost keys and comparisons, CPython sorting has `O(n log n)` worst-case time and can exploit existing runs, meaning consecutive already-ordered portions, to do linear work on suitable inputs. If each key extraction costs `K`, include `O(n*K)`; if a key comparison can cost `C`, a conservative bound is `O(n*K + n log n*C)`. A small-looking `lambda` can therefore hide the dominant cost.

“In place” describes which list receives the result; it does not promise constant auxiliary space. CPython's stable adaptive merge-based sort can need `O(n)` temporary reference storage, and key extraction also retains keys. `sorted` additionally creates a new output list. Neither operation recursively copies the record objects. For deeper sorting internals, continue later with [roadmap 1.6.5](README.md#topic-1-6-5); the API reasoning here does not require that later material.

### A list slice creates a container, not a view

`items[start:stop:step]` selects positions from `start` toward, but excluding, `stop`, advancing by `step`. Omitted endpoints depend on the step direction. Negative indices count from the end. Out-of-range endpoints are clipped; a zero step raises `ValueError`.

For a list, a slice containing `k` elements takes `Theta(k)` reference-copy work and `Theta(k)` new storage for growing `k`, with constant overhead for an empty slice. It is a **shallow copy**: the new outer list shares its element objects with the original. A **view**, by contrast, would expose existing storage without making that new outer list.

```python
items = [0, 1, 2, 3, 4]
assert items[1:4] == [1, 2, 3]
assert items[-2:] == [3, 4]
assert items[::2] == [0, 2, 4]
assert items[::-1] == [4, 3, 2, 1, 0]
assert items[100:200] == []
assert items[-1:-1:-1] == []  # explicit -1 differs from omitted stop

original = [[1], [2]]
copy = original[:]
copy.append([3])
assert len(original) == 2
copy[0].append(99)
assert original == [[1, 99], [2]]

try:
    items[::0]
except ValueError:
    pass
else:
    raise AssertionError("zero step must fail")
```

Appending changes only the copied outer list. Mutating its first inner list affects both containers because that inner list is shared. This is a correctness issue when a supposedly independent request snapshot contains mutable records.

Repeated slicing can also undo a good algorithm. If a loop creates `items[i:]` for every `i`, the slices copy `n + (n-1) + ... + 1` references: quadratic cumulative work. If each slice is consumed and discarded before the next is created, peak extra slice storage is linear, not quadratic. Retaining all slices makes peak storage quadratic as well.

For incremental traversal, `itertools.islice` yields selected items without building a result list, but advancing to a start position consumes earlier iterator values. It is not random access and does not accept negative indices or a negative step. `reversed(items)` avoids a reverse copy when only reverse traversal is needed. These alternatives save materialization only when subsequent code does not immediately turn the iterator back into a list.

List slice assignment is a different operation: `items[a:b] = values` mutates the original list, can change its length, and may move the tail. Do not apply the slice-copy cost blindly to assignment; include removed items, inserted items, and any shifted tail. Extended slice assignment, using a step other than one, requires the replacement length to match the number of selected positions.

### Try it yourself: defend a batch-processing design

A hypothetical service receives a finite iterable of `(tenant, job_id, score)` tuples. Tenant and job identifiers are strings; scores are bounded-size integers. Return the first occurrence of every `(tenant, job_id)` identity, keeping at most the three highest-scoring accepted jobs for each tenant. Present each tenant's result in descending score order, preserving arrival order for ties.

Before reading the solution, decide which storage grows with all accepted identities, which storage can remain bounded per tenant, and why a three-item heap does not bound the whole algorithm's memory. Predict what happens if the same job identifier appears under two tenants or a duplicate arrives with a larger score. The required first-occurrence policy means the later score must be ignored.

**Solution and reasoning.** Use a set of scoped identities and a separate min-heap per tenant. Assign each accepted arrival a position. A heap entry `(score, -position, job_id)` ranks a later tie as weaker, so the minimum is the job to discard. Unique positions prevent comparison from reaching `job_id` in ties. Final sorting reverses score order but restores increasing position for tied scores.

```python
import heapq
from collections import defaultdict
from itertools import product


def best_three(records):
    seen = set()
    heaps = defaultdict(list)
    for position, (tenant, job_id, score) in enumerate(records):
        identity = (tenant, job_id)
        if identity in seen:
            continue
        seen.add(identity)
        entry = (score, -position, job_id)
        heap = heaps[tenant]
        if len(heap) < 3:
            heapq.heappush(heap, entry)
        else:
            heapq.heappushpop(heap, entry)
    return {
        tenant: [(job_id, score) for score, _, job_id in sorted(
            heap, key=lambda entry: (-entry[0], -entry[1])
        )]
        for tenant, heap in heaps.items()
    }


def reference(records):
    # Full grouping and stable sorting: simpler, higher storage.
    seen = set()
    groups = defaultdict(list)
    for tenant, job_id, score in records:
        identity = (tenant, job_id)
        if identity not in seen:
            seen.add(identity)
            groups[tenant].append((job_id, score))
    return {
        tenant: sorted(jobs, key=lambda pair: pair[1], reverse=True)[:3]
        for tenant, jobs in groups.items()
    }


records = [
    ("a", "x", 5), ("a", "x", 99), ("b", "x", 9),
    ("a", "y", 5), ("a", "z", 7), ("a", "w", 5),
]
assert best_three(records) == {
    "a": [("z", 7), ("x", 5), ("y", 5)],
    "b": [("x", 9)],
}
assert best_three([]) == {}
candidates = [("a", "x", 0), ("a", "x", 2),
              ("a", "y", 1), ("a", "z", 1),
              ("a", "w", 1), ("b", "x", -1)]
for size in range(6):
    for batch in product(candidates, repeat=size):
        assert best_three(iter(batch)) == reference(batch)
```

The explicit case checks tenant scope, a later duplicate with a higher score, and more than three accepted jobs including ties. The exhaustive small cases compare against the independent full-sort strategy over sequences containing duplicates, negative scores, and equal scores. The heap invariant is the same one established earlier: retain the strongest three entries seen for each tenant. The first-occurrence set decides which entries are eligible before ranking begins.

Let `n` be input records, `u` unique scoped identities, and `t` tenants with accepted jobs. For bounded identifier lengths and well-distributed hashes, expected processing time is `O(n)` because each heap has at most three entries. Final ordering costs `O(t)`, and retained storage is `O(u + t)`, including the set and heaps. The returned output holds at most `3*t` jobs. If retaining `k` replaces retaining three, heap work becomes `O(n log(k+1))`, plus final ordering of retained entries. Exact deduplication still needs `O(u)` identities; bounded heaps do not change that.

The function supplies neither input validation nor persistent, concurrent deduplication. Its tenant field scopes identity but does not authenticate the caller or authorize access. A restart loses the set; a retry through another process gets a different set. Those are application and storage guarantees to design explicitly, not properties gained by selecting faster containers.

### Closing thought

Every container makes some work cheap by arranging storage around a particular promise. Good complexity reasoning names that promise, counts the work it leaves behind, and states the assumptions that make the count meaningful. That habit carries from a ten-line Python loop to a backend whose failures and costs you must defend.

## Sources

Behavioral references below target Python 3.14; implementation references are pinned to CPython v3.14.0. Additional source files are included because API documentation alone does not establish every implementation cost used here.

- [Python: Built-in Types](https://docs.python.org/3.14/library/stdtypes.html) — sequence slicing, shallow list copies, hashable keys and set members, dictionary insertion order, tuple comparison, and list sorting behavior.
- [Python: collections — Container datatypes](https://docs.python.org/3.14/library/collections.html) — deque endpoints and bounded eviction, Counter missing counts and tie ordering, and defaultdict factory behavior.
- [Python: heapq — Heap queue algorithm](https://docs.python.org/3.14/library/heapq.html) — heap invariant, linear heapify, combined push/pop operations, priority tie handling, selection helpers, and max-heap APIs added in 3.14.
- [Python: Sorting Techniques](https://docs.python.org/3.14/howto/sorting.html) — key extraction once per record, stability, reverse ordering, and compound keys.
- [Python: itertools.islice](https://docs.python.org/3.14/library/itertools.html#itertools.islice) — incremental selection, skipped input consumption, and restrictions on negative slice arguments.
- [Python Data Model: object.__hash__](https://docs.python.org/3.14/reference/datamodel.html#object.__hash__) — hash/equality contracts, string hash randomization, and collision-driven worst-case behavior.
- [CPython v3.14.0: Objects/listobject.c](https://github.com/python/cpython/blob/v3.14.0/Objects/listobject.c) — proportional list overallocation, indexed storage, slicing, reference movement, and key-based sorting implementation.
- [CPython v3.14.0: Objects/dictobject.c](https://github.com/python/cpython/blob/v3.14.0/Objects/dictobject.c#L1937) and [Objects/setobject.c](https://github.com/python/cpython/blob/v3.14.0/Objects/setobject.c#L254) — hash probing, collision handling, and table growth, including collision-heavy reinsertion during rebuilds.
- [CPython v3.14.0: Modules/_collectionsmodule.c](https://github.com/python/cpython/blob/v3.14.0/Modules/_collectionsmodule.c) — deque block representation, endpoint operations, indexed traversal, and defaultdict missing-key handling.
- [CPython v3.14.0: Objects/listsort.txt](https://github.com/python/cpython/blob/v3.14.0/Objects/listsort.txt) — adaptive stable sorting and temporary storage requirements.
- [CPython v3.14.0: Lib/collections/__init__.py](https://github.com/python/cpython/blob/v3.14.0/Lib/collections/__init__.py) and [Lib/heapq.py](https://github.com/python/cpython/blob/v3.14.0/Lib/heapq.py) — Counter selection delegation, heap selection special cases, and their implementation costs.

Verification evidence: all nine Python blocks were executed independently with assertions enabled on CPython 3.13.11. Their assertions passed, including the exhaustive small-input comparisons against full-sort reference results. Study-unit IDs, relative-link anchors, ASCII diagram widths, and source URL accessibility were checked. Python 3.14 behavior was checked through documentation and pinned implementation source; these examples were not executed on a Python 3.14 interpreter. No timing or memory benchmarks are claimed.

Verified on: 2026-12-08
