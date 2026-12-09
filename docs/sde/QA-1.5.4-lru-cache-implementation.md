<a id="topic-1-5-4"></a>

# 1.5.4 LRU-cache implementation

Your cache returns the right values in a demonstration, yet a later request evicts the entry that was just read. The test itself may have hidden the error: checking every cached value through `get` changed their order before the eviction assertion. A cache read can be a state change, so even observing the implementation requires a deliberate contract.

There is another way to pass the first few examples and still be wrong. A dictionary can retain a key whose linked node was evicted, or a backward link can still point through a removed node. Values and recency order must agree after every operation, including deletion and repeated updates.

**Scope:** only [study unit 1.5.4](README.md#topic-1-5-4): reconstructing, completing, and verifying an explicit least-recently-used cache as a machine-coding exercise. [1.3.1 LRU design](QA-1.3.1-lru-cache.md#topic-1-3-1) already teaches the list baseline, dictionary-plus-node construction, and standard-library alternatives. Here we use that mechanism to deliver a tested object, adding non-promoting inspection and explicit deletion for invalidation. The complete reference is repeated so this implementation can run independently; the earlier lesson remains the detailed design prerequisite.

**Prerequisites:** [1.3.1](QA-1.3.1-lru-cache.md#topic-1-3-1), especially its linked-node helpers; [1.5.1 Incremental implementation and testing](QA-1.5.1-code-a-small-system-in-60-90-minutes.md#topic-1-5-1). Python classes, dictionaries, object identity, exceptions, and `unittest` are assumed. All backend and GenAI scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Partial fragments use `text` fences. The complete reference runs independently; the appendix depends only on its definitions. Callers are ordinary Python code and tests. Execution is sequential with no concurrent or reentrant mutation. Keys must be hashable, with stable equality and hashes; hashing, equality, and object finalizers must not raise unexpectedly or call back into the cache. Callers do not alter private fields. Values are retained by reference. Allocation failure, hostile callbacks, expiry, loading, persistence, and cross-process coordination are outside the implementation's guarantees.

## 1.5.4.1 Make the observable contract small and testable

A **hit** finds a retained key; a **miss** does not. LRU means least recently used, the entry with the oldest last qualifying use. MRU means most recently used. Our snapshots show order from LRU on the left to MRU on the right.

Retain the core contract from 1.3.1 and add two explicit operations:

| Operation | Result | Order effect |
| --- | --- | --- |
| `get(key)` | Stored value, or `KeyError(key)` on a miss | Hit promotes key to MRU; miss changes nothing |
| `put(key, value)` | `None` | Insert or update at MRU; evict LRU if needed |
| `peek(key)` | Stored value, or `KeyError(key)` | No promotion |
| `delete(key)` | Removed value, or `KeyError(key)` | Remove only that key; preserve survivors' relative order |
| `items_lru()` | New list of `(key, value)` pairs | No promotion |
| `len(cache)` | Retained entry count | No promotion |

Capacity is an ordinary nonnegative integer. Non-integers, including Booleans, raise `TypeError`; negative integers raise `ValueError`. At capacity zero, valid writes retain nothing. Keyed operations still perform a dictionary lookup, so an unhashable key raises `TypeError` even for a zero-capacity write. That boundary check is explicit rather than a promise to accept arbitrary keys whenever storage is disabled.

A cached `None`, zero, or false value is a hit. A missing-key exception distinguishes absence from every possible stored value. An existing-key write replaces its value and counts as a use without increasing the entry count. A successful deletion returns the actual stored object and frees one entry; it does not resize capacity.

Dictionary key equality defines cache identity. For example, integer `1` and Boolean `True` address the same entry because Python considers them equal with compatible hashes. If an application needs type-sensitive key identity, it must encode that distinction explicitly rather than expecting this cache to supply it.

**Try it:** at capacity two, execute `put(A,1), put(B,2), peek(A), put(C,3)`. Which key leaves? What changes if `peek` becomes `get`?

**Answer:** peeking leaves order `A,B`, so C evicts A. A successful `get(A)` changes order to `B,A`, so C evicts B. Inspection and qualifying use are different operations.

## 1.5.4.2 Choose a first runnable slice that cannot conceal the bug

Follow 1.5.1's incremental method. Start with construction, one insertion, a non-promoting snapshot, and a lookup. Then implement a second insertion, promotion, and eviction. Add deletion only after that path works. You are not trying to complete every method before the first check can run.

Use this capacity-two acceptance sequence:

```text
command        return         LRU -> MRU
put(A,10)      None           A
put(B,20)      None           A -> B
peek(A)        10             A -> B
get(A)         10             B -> A
put(C,30)      None           A -> C
delete(A)      10             C
put(D,40)      None           C -> D
get(A)         KeyError       C -> D
```

The final miss must not change order. Deletion makes space before D arrives, so D must not evict C. This short sequence distinguishes a promotion error, a deletion-size error, and a stale dictionary entry.

To observe each state, compare `items_lru()` with the expected list. Avoid reading every key through `get` just to establish what is stored: those reads change the next victim. A test is part of the interaction history, not an invisible observer.

A slow list-based implementation is a useful **reference model**, meaning an independent mechanism that states expected results more directly. The list baseline from 1.3.1 is too slow for the intended constant-sized structural work per keyed operation, but useful as a test oracle. We will use it in the appendix for mixed reads, peeks, writes, and deletions.

## 1.5.4.3 Reconstruct only the state every operation needs

The cache owns a dictionary from key to node and a doubly linked list of those same nodes. Each data node stores its key, value, previous node, and next node. Permanent head and tail **sentinels** mark the boundaries without representing user entries.

```text
_nodes: A --> node A       B --> node B

head <-> A(value=10) <-> B(value=20) <-> tail
         LRU                 MRU
```

The dictionary answers which object to use. The list answers where that object sits in recency order. Moving a node changes its neighbors, not its identity or dictionary association. The empty state is `head <-> tail`, with `head.prev` and `tail.next` both `None`.

The helper reasoning is developed in [1.3.1](QA-1.3.1-lru-cache.md#topic-1-3-1). Before reconstructing it, trace one movement on three nodes: `A,B,C`, then access B. Save B's neighbors A and C, connect A directly to C in both directions, then connect B after C and before tail.

```text
before: head <-> A <-> B <-> C <-> tail
unlink: head <-> A <------> C <-> tail
append: head <-> A <-> C <-> B <-> tail
```

A forward-only repair is incomplete. If `A.next = C` but `C.prev` still points to B, forward traversal can look correct while backward traversal remains wrong. The structural check therefore needs both directions.

The unlink fragment saves neighbors before clearing links:

```text
left = node.prev
right = node.next
left.next = right
right.prev = left
node.prev = None
node.next = None
```

Its precondition is a linked data node, never a sentinel. The append helper accepts a detached node and inserts it immediately before tail. A touch operation composes unlink and append; it never creates another data node.

**Try it:** repeatedly read the current MRU entry. Is it valid to unlink and reappend that same node each time?

**Answer:** yes, under these helper preconditions and exclusive access. The node is briefly detached and then returns to the same endpoint. The result and node count are unchanged. An optional early return could avoid the rewiring, but is unnecessary for correctness and the intended structural bound.

## 1.5.4.4 Separate the write paths before joining them

An existing-key write and a new-key write have different consequences. Look up the node first:

```text
node = self._nodes.get(key)
if node is not None:
    node.value = value
    self._touch(node)
    return
```

Using `None` as the missing *node* marker is safe: dictionary values are node objects. It says nothing about `node.value`, which may legitimately be `None`. This is different from using a cached value's truthiness to decide whether an entry exists.

Updating a key should not allocate another node. At capacity two, start with `A=10,B=20`, then write `A=11`. Change A's node value, move that node to MRU, and retain both entries as `B=20,A=11`. Evicting B here would confuse replacement with a new insertion.

For a genuinely new key, capacity zero returns after the lookup. Otherwise construct one node, add its dictionary entry, and append it at MRU. If the count exceeds capacity, `head.next` is the victim. Remove its dictionary entry and unlink its node.

The cache may temporarily hold capacity plus one entries inside this sequence. The public postcondition is restored before the method returns. This is not permission for a concurrent observer to inspect the half-completed operation; concurrent and reentrant access are excluded.

The new-entry eviction tail is:

```text
if len(self._nodes) > self._capacity:
    victim = self._head.next
    del self._nodes[victim.key]
    self._unlink(victim)
```

Both removals are required. Leaving the dictionary entry permits a future hit on an evicted node. Leaving the linked node makes snapshots or future victims disagree with dictionary size. The victim stores its key so removing the corresponding dictionary entry does not require another scan.

## 1.5.4.5 Build deletion as a state transition, not a tombstone

Here **invalidation** means explicitly removing an entry that the application has decided should no longer be usable. `delete` supplies that local operation. A missing key raises before any links change:

```text
node = self._nodes[key]
del self._nodes[key]
self._unlink(node)
return node.value
```

The surviving nodes keep their relative order. Deleting the LRU, MRU, middle, or only entry uses the same neighbor repair because sentinels supply stable endpoints. Keeping a removed node as a tombstone in the recency list would require a different algorithm that skips it consistently; this implementation removes it completely.

A miss on `get`, `peek`, or `delete` changes nothing. An unhashable key is rejected by the initial dictionary access. These normal failure properties rely on the stated key assumptions: arbitrary user-defined hashing or equality can execute code, so a generic hashable-object interface is not a promise of rollback after hostile callbacks.

**Try it:** capacity is one. Insert A, delete A, then insert B. What are `len(cache)` and the links?

**Answer:** one entry remains, with `head <-> B <-> tail`. Immediately after deleting A, head and tail were adjacent again. B uses the same append path as the first insertion; no special “previously used” state is needed.

## 1.5.4.6 Run a complete implementation against focused tests

Save the following self-contained program as `lru_cache.py` and run `python3 lru_cache.py`. It needs no third-party packages. The methods assemble the helpers and branches just developed; `__len__` connects the object to Python's `len` function.

The suite deliberately inspects order through `items_lru` or `peek`. It tests missing operations, repeated promotion, updates, endpoint and middle deletion, capacity boundaries, unhashable keys, false values, equal dictionary keys, and shared payloads. Checking shared payloads establishes ownership behavior rather than pretending returned values are isolated copies.

```python
import unittest


class _Node:
    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError("capacity must be an integer")
        if capacity < 0:
            raise ValueError("capacity must be nonnegative")
        self._capacity = capacity
        self._nodes = {}
        self._head = _Node()
        self._tail = _Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def __len__(self):
        return len(self._nodes)

    def _unlink(self, node):
        left = node.prev
        right = node.next
        left.next = right
        right.prev = left
        node.prev = None
        node.next = None

    def _append_mru(self, node):
        left = self._tail.prev
        node.prev = left
        node.next = self._tail
        left.next = node
        self._tail.prev = node

    def _touch(self, node):
        self._unlink(node)
        self._append_mru(node)

    def get(self, key):
        node = self._nodes[key]
        self._touch(node)
        return node.value

    def peek(self, key):
        return self._nodes[key].value

    def put(self, key, value):
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            self._touch(node)
            return
        if self._capacity == 0:
            return
        node = _Node(key, value)
        self._nodes[key] = node
        self._append_mru(node)
        if len(self._nodes) > self._capacity:
            victim = self._head.next
            del self._nodes[victim.key]
            self._unlink(victim)

    def delete(self, key):
        node = self._nodes[key]
        del self._nodes[key]
        self._unlink(node)
        return node.value

    def items_lru(self):
        result = []
        node = self._head.next
        while node is not self._tail:
            result.append((node.key, node.value))
            node = node.next
        return result


class LRUCacheTests(unittest.TestCase):
    def test_acceptance_sequence(self):
        cache = LRUCache(2)
        self.assertIsNone(cache.put("A", 10))
        cache.put("B", 20)
        self.assertEqual(cache.peek("A"), 10)
        self.assertEqual(cache.items_lru(), [("A", 10), ("B", 20)])
        self.assertEqual(cache.get("A"), 10)
        cache.put("C", 30)
        self.assertEqual(cache.items_lru(), [("A", 10), ("C", 30)])
        self.assertEqual(cache.delete("A"), 10)
        cache.put("D", 40)
        before = cache.items_lru()
        with self.assertRaises(KeyError) as context:
            cache.get("A")
        self.assertEqual(context.exception.args, ("A",))
        self.assertEqual(cache.items_lru(), before)
        self.assertEqual(before, [("C", 30), ("D", 40)])

    def test_update_and_repeated_promotion(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        cache.put("A", None)
        self.assertEqual(len(cache), 2)
        self.assertEqual(cache.items_lru(), [("B", 2), ("A", None)])
        for _ in range(5):
            self.assertIsNone(cache.get("A"))
        cache.put("C", 3)
        self.assertEqual(cache.items_lru(), [("A", None), ("C", 3)])

    def test_peek_does_not_promote(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.peek("A"), 1)
        cache.put("C", 3)
        self.assertEqual(cache.items_lru(), [("B", 2), ("C", 3)])

    def test_missing_operations_do_not_change_order(self):
        cache = LRUCache(2)
        cache.put("A", 1)
        cache.put("B", 2)
        before = cache.items_lru()
        for operation in (cache.get, cache.peek, cache.delete):
            with self.subTest(operation=operation.__name__):
                with self.assertRaises(KeyError):
                    operation("missing")
                self.assertEqual(cache.items_lru(), before)

    def test_delete_middle_endpoints_and_only_entry(self):
        cache = LRUCache(3)
        for key in ("A", "B", "C"):
            cache.put(key, key.lower())
        self.assertEqual(cache.delete("B"), "b")
        self.assertEqual(cache.items_lru(), [("A", "a"), ("C", "c")])
        self.assertEqual(cache.delete("A"), "a")
        self.assertEqual(cache.delete("C"), "c")
        self.assertEqual(cache.items_lru(), [])
        self.assertEqual(len(cache), 0)
        cache.put("D", 4)
        self.assertEqual(cache.items_lru(), [("D", 4)])

    def test_zero_and_one_capacity(self):
        zero = LRUCache(0)
        zero.put(None, None)
        self.assertEqual(zero.items_lru(), [])
        self.assertEqual(len(zero), 0)
        with self.assertRaises(KeyError):
            zero.get(None)
        one = LRUCache(1)
        one.put(None, False)
        self.assertIs(one.get(None), False)
        one.put(None, 0)
        self.assertEqual(one.items_lru(), [(None, 0)])
        one.put("B", 2)
        with self.assertRaises(KeyError):
            one.peek(None)
        self.assertEqual(one.delete("B"), 2)
        one.put("C", 3)
        self.assertEqual(one.items_lru(), [("C", 3)])

    def test_invalid_capacities_and_unhashable_keys(self):
        for capacity, error in [(True, TypeError), (1.5, TypeError),
                                ("2", TypeError), (-1, ValueError)]:
            with self.subTest(capacity=capacity):
                with self.assertRaises(error):
                    LRUCache(capacity)
        for capacity in (0, 2):
            cache = LRUCache(capacity)
            cache.put("A", 1)
            before = cache.items_lru()
            calls = [lambda: cache.get([]), lambda: cache.peek([]),
                     lambda: cache.delete([]), lambda: cache.put([], 7)]
            for call in calls:
                with self.assertRaises(TypeError):
                    call()
                self.assertEqual(cache.items_lru(), before)

    def test_shared_values_snapshots_and_independent_instances(self):
        cache = LRUCache(2)
        payload = []
        cache.put("A", payload)
        snapshot = cache.items_lru()
        self.assertIs(cache.peek("A"), payload)
        payload.append("changed")
        self.assertEqual(snapshot, [("A", ["changed"])])
        snapshot.clear()
        self.assertEqual(len(cache), 1)
        self.assertIs(cache.delete("A"), payload)
        self.assertEqual(LRUCache(2).items_lru(), [])

    def test_equal_keys_address_one_entry(self):
        cache = LRUCache(2)
        cache.put(1, "first")
        cache.put(True, "replacement")
        self.assertEqual(len(cache), 1)
        self.assertEqual(cache.get(1), "replacement")
        self.assertEqual(cache.get(True), "replacement")


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports nine tests and `OK`; elapsed time and output formatting may vary. The snapshot is a new list, but the pairs still reference the original keys and values. Clearing the list does not clear the cache. Mutating a stored list through another reference changes what a later hit sees.

## 1.5.4.7 Verify the representation as well as the answers

A public result can be correct while a backward link is broken. The appendix therefore checks both the public contract and private structural relationships. This is justified for the manual representation: it can detect a corrupt helper before later operations happen to expose the corruption.

The conditions are the same ones reconstructed in 1.3.1: every dictionary entry names one linked data node; every linked data node occurs once and is indexed by its key; neighbors agree in both directions; sentinels remain outside the dictionary; entry count stays within capacity; and forward traversal matches LRU-to-MRU order. Deletion adds no new representation. It removes one node from both existing views.

Initialization establishes the empty structure. Hits move exactly one node to the MRU endpoint; misses do not reach a helper. Updates change one payload and move its existing node. Insertions add one key and node, then remove the oldest pair if over capacity. Deletions remove exactly the requested pair. These transitions preserve agreement between the structures and implement the policy, assuming exclusive non-reentrant access.

Under bounded-cost, suitably distributed hashing and equality, keyed operations perform expected/amortized O(1) dictionary work and worst-case O(1) link changes. That is not a worst-case promise for collisions or arbitrary key methods. `len` is O(1), while a snapshot traverses `n` linked data nodes and takes O(n) time and result space. Under the same model, retained structural metadata is O(c + 1) for configured capacity `c`, while live linked nodes occupy O(n + 1). This bound does not require dictionary storage to shrink immediately after deletion. Retained payload bytes are separate. The constructor creates an empty cache without preallocating an array proportional to capacity.

Use the exhaustive appendix as supporting evidence, not as a substitute for that argument. A bounded alphabet cannot establish behavior for every object, capacity, or operation history. The focused tests also exercise ownership and Python key-equality boundaries outside that alphabet.

## 1.5.4.8 Decide which implementation the task actually requires

If an interview asks you to implement recency mechanics without an ordered mapping, the manual nodes make those mechanics visible. If the task permits library containers, `OrderedDict` can remove much of the pointer code: read a value and call `move_to_end` for a hit, then use `popitem(last=False)` for eviction. The complete library alternative is already taught in [1.3.1](QA-1.3.1-lru-cache.md#topic-1-3-1); it should satisfy the agreed public contract, including the new inspection and deletion policies, before being treated as interchangeable.

A plain dictionary preserves insertion order, but a read does not automatically promote its key. Relying on dictionary order without explicit recency updates implements a different policy. Conversely, a list model can be semantically correct while failing the intended structural cost requirement. Ask which constraint is being evaluated before choosing a shortcut.

`functools.lru_cache` solves a related function-memoization problem rather than this explicit `get`/`put` object interface. Its documented internal coherence under threads does not promise one function execution for each set of concurrent misses. Our manual class supplies neither concurrent coherence nor shared in-progress loading. These are execution-model decisions, not consequences of the LRU replacement rule.

## 1.5.4.9 Invalidation does not cancel an in-progress load

Suppose a hypothetical document service loads revision seven after a cache miss. While the load is pending, the source advances to revision eight and another component deletes the old cache key. The first load then completes and writes revision seven back under that same key.

```text
time   loader                       updater
1      miss; begin loading rev 7
2                                   publish rev 8
3                                   delete cached key
4      finish rev 7; put old value
5      next caller can hit rev 7
```

`delete` behaved correctly at time three. It removed whatever was retained then. It did not cancel the loader or prevent a later insertion. To address this race, the application needs a rule such as revision-scoped keys plus authoritative revision selection, or a generation check that rejects a stale load at commit. The check and write must themselves be coordinated. No such loader or concurrency protocol is implemented here.

A hypothetical GenAI result cache has similar key decisions: tenant identity, authorized data scope, source revision, relevant model/configuration version, and other inputs affecting validity. A tenant is a customer or organization whose data must remain isolated. Evicting the right LRU node cannot repair an omitted tenant key or establish that a caller is still authorized. A cache hit saves a load only when serving the retained result is still allowed.

Entry count also does not bound total bytes or cost. Two cached documents can differ greatly in size. A byte-budget policy needs size accounting and may evict several entries for one insertion. Nor does deletion promise that every payload object is destroyed immediately: callers and old snapshots may still hold references.

**Try it:** add `contains(key)` as a non-promoting membership query. Explain why implementing it by calling `get` is wrong, then consider `if contains(key): get(key)` under concurrent access.

**Answer:** querying `key in self._nodes` implements local non-promoting membership. Calling `get` promotes a hit and changes eviction order. The check-then-read sequence would still not become atomic in a concurrent version: another operation could remove the key between the calls. Prefer one retrieval operation with defined miss handling, and design synchronization for the execution model. This variation is not included in the reference implementation.

A cache implementation is complete when its returned values and state transitions tell the same story. Make observation, use, replacement, and invalidation explicit, then test where those meanings differ. The eviction mechanism can be exact while the surrounding application's freshness or loading policy remains unfinished.

## Verification appendix: mixed histories and structural checks

Run this block after loading the complete reference definitions, with assertions enabled. It uses a plain list as the independent model and tests every four-operation history from a seven-operation alphabet at capacities zero, one, and two. It compares results, order, and length and checks both link directions after every operation. The bound checks prevent a cycle from turning structural verification into an endless traversal.

```python
from itertools import product


def check_links(cache):
    assert cache._head.prev is None and cache._tail.next is None
    nodes = []
    previous = cache._head
    node = previous.next
    while node is not cache._tail:
        assert node is not None and len(nodes) < len(cache)
        assert node.prev is previous and previous.next is node
        assert cache._nodes[node.key] is node
        nodes.append(node)
        previous, node = node, node.next
    assert cache._tail.prev is previous and previous.next is cache._tail
    assert len(nodes) == len(cache) <= cache._capacity
    assert {id(node) for node in nodes} == {
        id(node) for node in cache._nodes.values()
    }
    backward = []
    node = cache._tail.prev
    while node is not cache._head:
        assert node is not None and len(backward) < len(nodes)
        backward.append(node)
        node = node.prev
    assert backward == list(reversed(nodes))


def model_step(entries, capacity, kind, key, value):
    position = next((index for index, pair in enumerate(entries)
                     if pair[0] == key), None)
    if kind == "put":
        if position is not None:
            entries.pop(position)
        if capacity:
            entries.append((key, value))
            if len(entries) > capacity:
                entries.pop(0)
        return ("ok", None)
    if position is None:
        return ("missing", key)
    pair = entries[position]
    if kind == "get":
        entries.append(entries.pop(position))
    elif kind == "delete":
        entries.pop(position)
    return ("ok", pair[1])


operations = [("put", "A", 1), ("put", "A", None),
              ("put", "B", 2), ("put", "C", 3),
              ("get", "A", None), ("peek", "A", None),
              ("delete", "A", None)]
sequences = steps = 0
for capacity in (0, 1, 2):
    for history in product(operations, repeat=4):
        sequences += 1
        cache = LRUCache(capacity)
        expected = []
        check_links(cache)
        for kind, key, value in history:
            steps += 1
            outcome = model_step(expected, capacity, kind, key, value)
            try:
                if kind == "put":
                    result = cache.put(key, value)
                else:
                    result = getattr(cache, kind)(key)
                actual = ("ok", result)
            except KeyError as error:
                actual = ("missing", error.args[0])
            assert actual == outcome
            check_links(cache)
            assert cache.items_lru() == expected
            assert len(cache) == len(expected)

assert (sequences, steps) == (7203, 28812)
print(f"{sequences} histories; {steps} operations passed")
```

`getattr(cache, kind)` selects the public method named by the operation string; the fixed alphabet controls those names. The structural helper inspects private fields only for verification. It is not an application dependency on the cache's internal layout, nor a production-time check added to every operation.

## Sources

- Python Software Foundation, [Python 3.13: Built-in Types, Mapping Types — `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict). Supports missing-key behavior, hashing/equality identity, unhashable-key rejection, insertion order, and updates not changing dictionary order. The linked-list invariants and explicitly qualified complexity analysis are developed in this lesson and its numbered prerequisite.
- Python Software Foundation, [Python 3.13: `collections` — `OrderedDict` objects](https://docs.python.org/3.13/library/collections.html#ordereddict-objects). Supports explicit order rearrangement with `move_to_end` and oldest-end removal with `popitem(last=False)` as the library alternative.
- Python Software Foundation, [Python 3.13: `functools.lru_cache`](https://docs.python.org/3.13/library/functools.html#functools.lru_cache). Supports the distinction between function memoization and an explicit-value cache, internal thread coherence, and possible repeated function execution during concurrent misses. Those documented wrapper guarantees are not attributed to the manual class.
- Python Software Foundation, [Python 3.13: `unittest` — Unit testing framework](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertRaises), including subtests. Supports focused cases, specific exception assertions, and inspection of the caught exception.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all nine unittest tests passed. The appendix passed 7,203 four-operation histories and 28,812 operation checks, comparing results and recency order with an independent list model and checking dictionary identities, both link directions, sentinels, uniqueness, and capacity after each operation. Focused tests also cover deletion boundaries, misses, updates, repeated promotion, zero/one capacity, invalid capacities, unhashable keys, cached false values, shared payloads, independent instances, and Python key equality. All four primary sources were inspected and returned HTTP 200; linked fragments were checked. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all twenty-seven QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No concurrency, loader/invalidation race, expiry, external service, cross-process coordination, performance benchmark, or membership-query variation was implemented or tested; their discussion identifies boundaries rather than claiming those guarantees.

Verified on: 2026-12-09
