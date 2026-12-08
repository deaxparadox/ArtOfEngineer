<a id="topic-1-3-1"></a>

# 1.3.1 LRU cache

A document service repeatedly loads the same parsed templates. Keeping every template forever avoids repeated work but lets memory grow with the number of distinct documents. Keeping only the first two templates bounds storage, yet ignores which templates people are actually using now. A useful cache needs both a lookup rule and a replacement rule.

Suppose we can keep two entries. We load `A`, then `B`, then read `A` again. When `C` arrives, which entry should leave? If recent use predicts near-future demand, keeping `A` and replacing `B` is sensible. The challenge is to remember that recency without scanning all cached entries on every request.

**Scope:** only [study unit 1.3.1](README.md#topic-1-3-1): exact least-recently-used eviction, its dictionary-plus-list construction, a standard-library alternative, and the limits of those guarantees. Prerequisites are [1.2.2 Hashing](QA-1.2.2-hashing.md#topic-1-2-2), [1.2.4 Linked lists](QA-1.2.4-linked-lists.md#topic-1-2-4), and [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2). Python classes and attributes are assumed. Doubly linked nodes and sentinel boundaries are introduced below. All document-service and GenAI scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled; partial method sketches use `text` fences. The complete reference later contains all dependencies. Capacities are exact nonnegative Python integers; Boolean and non-integer capacities are rejected. Keys must be hashable, with stable equality and hashes, and must not raise or reenter the cache during hashing or comparison. Examples use strings, integers, and `None`. Values may be any objects, including `None`; they are retained by reference. Operations are single-threaded with no concurrent or reentrant mutation. Recovery from memory-allocation failure and adversarial object callbacks is outside this teaching implementation's guarantee.

## 1.3.1.1 Define what counts as use

A **cache** retains values that can otherwise be loaded or computed again. A **hit** finds a requested key already retained; a **miss** does not. **Eviction** removes a retained entry to respect a storage bound. None of these terms says whether the retained value is still fresh.

**Least recently used**, abbreviated **LRU**, evicts the entry whose last qualifying use is oldest. Its opposite end is **most recently used**, or **MRU**. We will keep a sequence ordered from LRU on the left to MRU on the right. Each qualifying operation moves its key to the right end; no wall-clock timestamps are necessary.

Our interface makes the policy precise:

| Operation | Result | Recency effect |
| --- | --- | --- |
| `get(key)` on a hit | Return the stored object | Move key to MRU |
| `get(key)` on a miss | Raise `KeyError(key)` | No change |
| `put(key, value)` on an existing key | Replace its value; return `None` | Move key to MRU |
| `put(key, value)` on a new key | Retain it if capacity permits | New key is MRU; evict LRU if needed |
| `items_lru()` | Shallow list of `(key, value)` pairs | No change |
| `len(cache)` | Number of retained entries | No change |

Capacity zero accepts writes but retains nothing. Updating an existing key consumes no extra entry and must not evict an unrelated key. A successful read of a stored `None` is a hit, so `None` cannot double as our miss signal. A miss raises an exception instead.

Trace the capacity-two example, including an update:

```text
operation      returned value    LRU -> MRU
put(A,10)      None              A
put(B,20)      None              A -> B
get(A)         10                B -> A
get(X)         KeyError          B -> A
put(C,30)      None              A -> C     B evicted
put(A,11)      None              C -> A
put(D,40)      None              A -> D     C evicted
```

The miss for `X` does not displace anything. Updating `A` changes its value and its position, but the cache still contains two entries. An implementation that remembers insertion order but never promotes successful reads would evict `A` when `C` arrives. That would be first-in-first-out behavior, not this LRU contract.

**Try it:** capacity is two; run `put(A,1), put(B,2), get(A), put(B,3), put(C,4)`. Which key leaves?

**Answer:** `A`. Reading it first makes the order `B,A`, but updating `B` then makes it `A,B`. The new `C` therefore evicts `A`. “Use” includes the successful update in this interface.

## 1.3.1.2 Start with a list that tells the truth

A list of `(key, value)` pairs can directly represent LRU-to-MRU order. To read a key, find its pair, remove it from its old position, and append it at the right. The following small baseline implements only that read operation; it assumes its input list already contains unique keys in recency order.

```python
def list_get(entries, key):
    for i, (stored_key, value) in enumerate(entries):
        if stored_key == key:
            pair = entries.pop(i)
            entries.append(pair)
            return value
    raise KeyError(key)

entries = [('A', 10), ('B', 20)]
assert list_get(entries, 'A') == 10
assert entries == [('B', 20), ('A', 10)]
```

Before the call, `A` occupies index zero. `pop(0)` removes that pair and shifts later list entries left; `append` places the same pair at the MRU end. Repeatedly reading `A` still yields the same two entries with `A` last. A full list-based cache could similarly scan for an existing key on writes and discard its first entry when over capacity.

The mechanism is correct, but its read can inspect O(`c`) entries and shift O(`c`) references, where `c` is the number retained. Adding a dictionary from key to value makes lookup faster but leaves us searching the order list. Mapping keys to numeric list positions is not enough either: moving one entry shifts other entries' positions, requiring widespread index repairs.

We need a dictionary that points to an object whose identity stays stable while its position changes. Linked nodes provide that object. The earlier linked-list lesson used one forward reference; removing a known node efficiently also requires access to its predecessor. Add a backward reference, producing a **doubly linked list**.

## 1.3.1.3 Two structures answer two different questions

Each data node holds a key, its value, a `prev` reference, and a `next` reference. The dictionary maps a key directly to its node. The list orders those same nodes by recency. These are two views of one set of retained entries, not two independent caches.

```text
dictionary: A -> node A       B -> node B

head <-> A(value=10) <-> B(value=20) <-> tail
         least recent        most recent
```

`head` and `tail` are **sentinels**, permanent boundary nodes that hold no cached entry. They make “insert at the end” and “remove the first entry” use the same link operations as ordinary cases. An empty list still has `head.next is tail` and `tail.prev is head`. The sentinels themselves are never put in the dictionary.

```python
class Node:
    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None

head = Node()
tail = Node()
head.next = tail
tail.prev = head
assert head.next is tail and tail.prev is head
```

A node is an object, not an array position. The dictionary's reference to `node A` remains valid after `A` moves behind `B`. Sentinels may hold `None` as a placeholder; an ordinary data node may also have key or value `None`. Their roles are distinguished by their object identities and list positions, not by a special reserved user key.

### Unlink one known node

Consider `left <-> node <-> right`. Save both neighbors before redirecting anything. Set `left.next` to `right`, and `right.prev` to `left`. Neither operation moves the payload or changes the node's identity.

```text
before:  left <-> node <-> right

save:    left = node.prev; right = node.next
rewire:  left.next = right; right.prev = left

after:   left <----------> right
         node is detached
```

The helper only accepts a currently linked data node, never a sentinel. Clearing its own two links after reconnecting the neighbors makes the detached state explicit and removes stale references to the old neighbors.

```python
def unlink(node):
    left = node.prev
    right = node.next
    left.next = right
    right.prev = left
    node.prev = None
    node.next = None
```

The assignments have distinct jobs. Redirecting only `left.next` would repair forward traversal but leave backward traversal pointing through the detached node. Clearing `node.next` before saving `right` would lose the reference needed to reconnect the right-hand neighbor, the same kind of reachability mistake examined in [1.2.4](QA-1.2.4-linked-lists.md#topic-1-2-4).

### Attach a detached node at MRU

The MRU position is immediately before `tail`. Its current predecessor, `tail.prev`, becomes the new node's left neighbor. Connect the new node to both neighbors, then connect both neighbors back to it.

```python
def append_mru(tail, node):
    left = tail.prev
    node.prev = left
    node.next = tail
    left.next = node
    tail.prev = node

a = Node('A', 10)
b = Node('B', 20)
append_mru(tail, a)
append_mru(tail, b)
assert head.next is a and a.next is b and tail.prev is b
unlink(a)
append_mru(tail, a)
assert head.next is b and b.next is a and tail.prev is a
assert a.prev is b and b.prev is head
```

On an empty list, `tail.prev` is `head`, so the same code gives `head <-> node <-> tail`. On a nonempty list it appends after the previous MRU node. Moving `A` in our example first creates `head <-> B <-> tail`, then `head <-> B <-> A <-> tail`. No dictionary entry changes during that movement: the key still names the same node.

These helpers temporarily leave some links incomplete between assignments. They require exclusive, non-reentrant access while executing. A claim that each reference assignment is small does not make the sequence a concurrent data-structure operation.

**Try it:** why not append an already linked node without first unlinking it?

**Answer:** its old neighbors would still point to it while its own references describe a new neighborhood. Forward and backward paths could disagree or form an unintended cycle. “Detached before append” is a helper precondition, not a performance suggestion.

## 1.3.1.4 Construct the cache operations from the helpers

The cache needs a fixed capacity, a key-to-node dictionary, and its own sentinel pair. A hit finds the node, unlinks it, appends it at MRU, and returns its value. A miss must be detected before any recency links change.

The partial hit method is:

```text
node = self._nodes[key]    # raises KeyError on a miss
unlink(node)
append_mru(self._tail, node)
return node.value
```

Writes have two paths. If the key exists, update its node's value and promote the node. Otherwise, if capacity is zero, stop without storing it. For positive capacity, make one node, index it, and append it. If the count is now too large, `head.next` identifies the exact LRU victim. Unlink that victim and remove its dictionary entry.

For the step `put(C,30)` after `get(A)`, the list begins `head <-> B <-> A <-> tail`, and the dictionary holds `B -> node B`, `A -> node A`. Appending `C` briefly gives three data nodes. The victim is `B`; after its removal, only `A,C` remain in both structures. Forgetting either half of eviction breaks the representation: a dictionary-only victim could still be found, while a list-only victim would consume order space without being reachable by key.

Here is the assembled class. Its helper definitions are the ones we have just constructed; the complete reference later repeats them for convenience.

```python
class LRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._nodes = {}
        self._head = Node()
        self._tail = Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def __len__(self):
        return len(self._nodes)

    def get(self, key):
        node = self._nodes[key]
        unlink(node)
        append_mru(self._tail, node)
        return node.value

    def put(self, key, value):
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            unlink(node)
            append_mru(self._tail, node)
            return
        if self._capacity == 0:
            return
        node = Node(key, value)
        self._nodes[key] = node
        append_mru(self._tail, node)
        if len(self._nodes) > self._capacity:
            victim = self._head.next
            unlink(victim)
            del self._nodes[victim.key]

    def items_lru(self):
        answer = []
        node = self._head.next
        while node is not self._tail:
            answer.append((node.key, node.value))
            node = node.next
        return answer

cache = LRUCache(2)
cache.put('A', 10)
cache.put('B', 20)
assert cache.get('A') == 10
cache.put('C', 30)
assert cache.items_lru() == [('A', 10), ('C', 30)]
cache.put('A', 11)
assert cache.items_lru() == [('C', 30), ('A', 11)]
cache.put('D', 40)
assert cache.items_lru() == [('A', 11), ('D', 40)]
```

The constructor's exact type check intentionally rejects `True`, even though Python treats Boolean values as integer subclasses. Underscore-prefixed attributes are internal implementation details; callers must not change capacity, links, or the dictionary directly. `__len__` lets `len(cache)` report retained entries.

Dictionary `get` in `put` uses `None` for an absent **node**, which is safe because every stored dictionary value is a `Node` object. It does not confuse a user's cached `None` value with a miss. `items_lru` returns a new list of pairs, but its keys and values remain the same objects, not deep copies. Iterating that returned list does not promote entries.

```python
nullable = LRUCache(1)
nullable.put(None, None)
assert nullable.get(None) is None
assert len(nullable) == 1
before = nullable.items_lru()
try:
    nullable.get('absent')
except KeyError as error:
    assert error.args == ('absent',)
else:
    raise AssertionError('missing key did not raise')
assert nullable.items_lru() == before

zero = LRUCache(0)
zero.put('A', 10)
assert len(zero) == 0 and zero.items_lru() == []
```

### State the representation invariant

After each successful public operation, each retained key maps to exactly one data node, and each data node appears exactly once between the sentinels. Neighboring nodes agree in both directions. Walking forward gives oldest-to-newest qualifying use, and dictionary size does not exceed capacity. The sentinels remain outside the dictionary.

Initialization establishes the empty form. A hit changes only the found node's list position, placing the newest use last. An existing-key write makes the same recency change while replacing its value. A new write adds one key and one node at the newest end; if needed, eviction removes exactly the oldest key and node. A miss changes neither structure. These transitions preserve all parts of the invariant and therefore implement the specified LRU policy.

`get` and `put` perform a bounded number of link changes and dictionary operations. Under bounded-cost, well-distributed hashing and equality, their dictionary work is expected/amortized O(1); pointer work is worst-case O(1). This is not a worst-case collision guarantee or a guarantee about arbitrary key callbacks. Constructor and `len` use O(1) structural work. `items_lru` traverses `c` entries, so it is O(`c`) time and result space. Retained metadata is O(`c+1`), including two permanent sentinels; retained payload size is a separate quantity.

**Try it:** capacity is one and the same key is updated a thousand times. How many data nodes should remain, and should an update evict that key?

**Answer:** one data node remains. The existing-key path replaces its value and promotes the same node. No new dictionary entry is inserted and no eviction is required. Creating duplicate nodes on updates violates the one-key/one-node invariant even if recent reads initially look correct.

## 1.3.1.5 An `OrderedDict` can carry the recency mechanism

The manual structure exposes why direct lookup and constant-sized relinking fit together. When application code needs this policy, `collections.OrderedDict` already provides an order that can be rearranged efficiently. Keep LRU first and MRU last; `move_to_end(key)` promotes a key, and `popitem(last=False)` removes the first pair.

A successful dictionary read alone does not move an entry. Updating a value also requires an explicit move to establish our recency contract. A plain Python `dict` preserves insertion order, but reads and value replacements do not automatically make that order a record of uses.

```python
from collections import OrderedDict


class OrderedLRU:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._data = OrderedDict()

    def __len__(self):
        return len(self._data)

    def get(self, key):
        value = self._data[key]
        self._data.move_to_end(key)
        return value

    def put(self, key, value):
        if self._capacity == 0:
            return
        self._data[key] = value
        self._data.move_to_end(key)
        if len(self._data) > self._capacity:
            self._data.popitem(last=False)

    def items_lru(self):
        return list(self._data.items())

ordered = OrderedLRU(2)
ordered.put('A', 10)
ordered.put('B', 20)
assert ordered.get('A') == 10
ordered.put('C', 30)
assert ordered.items_lru() == [('A', 10), ('C', 30)]
```

The read saves the value before moving the key; a failed subscript raises before any order mutation. The write moves both existing and newly inserted entries to the same MRU endpoint. Replacing an existing key keeps size unchanged, so it cannot cause an unrelated eviction. This implementation has the same public contract and the same single-threaded limitation as the manual one.

The CPython 3.13.11 standard-library source also contains a Python fallback implementation of `functools.lru_cache` using a dictionary and a circular doubly linked ordering structure. The usual interpreter can use its C implementation instead; we are not claiming that our node class is its runtime layout. The source is useful implementation evidence for the design pattern, while the public documentation defines the library API's guarantees.

## 1.3.1.6 Function memoization is a related interface

Our cache stores values the caller explicitly supplies. `functools.lru_cache` instead decorates a function and caches return values by arguments. As in the [DP lesson's memoization example](QA-1.2.10-intro-dynamic-programming.md#topic-1-2-10), a decorator wraps calls with lookup and retention behavior. With a finite `maxsize`, older argument combinations can be evicted.

Use a pure arithmetic function to keep the experiment reproducible. A counter records actual executions of its body, not calls through the wrapper.

```python
from functools import lru_cache

body_calls = 0

@lru_cache(maxsize=2)
def square(number):
    global body_calls
    body_calls += 1
    return number * number

assert square(2) == 4   # Miss: body executes.
assert square(3) == 9   # Miss: body executes.
assert square(2) == 4   # Hit: 2 becomes recent.
assert square(4) == 16  # Miss: 3 is evicted.
assert square(3) == 9   # Miss: body executes again.
assert body_calls == 4
info = square.cache_info()
assert (info.hits, info.misses, info.currsize) == (1, 4, 2)
square.cache_clear()
assert square.cache_info().currsize == 0
```

`global` lets the function reassign the module-level counter used solely for this experiment. The expected four executions are established by the hit/miss trace, then checked. `cache_info()` reports the wrapper's counters and retained count; `cache_clear()` removes its retained entries and resets its counters. No wall-clock speedup is inferred from this experiment.

Arguments must be hashable, and distinct call forms can occupy distinct entries; for example, the documented keyword-order behavior can distinguish otherwise similar keyword calls. `maxsize=None` disables size eviction, while `maxsize=0` stores no results. The wrapper keeps references to arguments and returned objects until eviction or clearing. Returning a mutable object therefore exposes the cached object itself, which later callers can observe after mutation.

The documented wrapper is thread-safe in the sense that its internal cache stays coherent. It can still run the function body more than once for concurrent misses of the same arguments. **Single-flight loading** means arranging for concurrent requests for one missing key to share one in-progress load. Internal cache coherence does not provide that separate guarantee. The classes constructed in this lesson provide neither guarantee across concurrent operations without added synchronization.

**Try it:** would decorating an asynchronous loader with this synchronous decorator give callers a fresh completed response object every time?

**Answer:** no. An asynchronous function call produces a coroutine object representing pending execution. The decorator caches that returned object, rather than awaiting the operation and storing a completed value. Python's documentation advises against using this decorator for asynchronous functions or functions requiring a distinct mutable result on each call. Use an async-aware design with an explicit result and in-progress-loading contract.

## 1.3.1.7 A replacement policy does not solve every cache problem

LRU relies on **temporal locality**, the tendency for recently used entries to be used again soon. It is a replacement heuristic, not a prediction guarantee. With capacity two, the repeated access sequence `A,B,C,A,B,C` misses every time after each load evicts the entry needed soon afterward. A long scan over one-use keys can similarly displace the working set, meaning the entries being repeatedly requested. **Admission policy** decides whether a newly loaded value should enter the cache at all; that is a different decision from which retained value to evict. Alternative recency/frequency policies belong to their own study units.

Entry count bounds metadata and retained object count, not total bytes. A two-entry cache can hold two very large documents. A byte-budget cache needs size accounting and may need to evict several victims for one insertion, changing a single write's work. Python object sharing also makes “size of this value” an accounting policy rather than simply its shallow object size.

**Time to live**, or **TTL**, is an age rule that makes entries expire after a chosen duration. It answers a freshness question; LRU answers a capacity question. A stale entry can be MRU. Conversely, a fresh entry can be evicted because capacity is needed elsewhere. Source updates may require invalidation, explicitly removing or marking a cached result unusable, even before a TTL expires. The implementations here have neither expiry nor invalidation APIs; do not present their exact LRU behavior as a freshness guarantee.

A hypothetical GenAI backend caching a transformed document must include every input that changes the result in its key: perhaps tenant identity, document revision, transformation settings, and model version. A tenant is a customer or organization whose data must remain isolated from others. Missing tenant scope can expose another tenant's data; missing a revision or version can return an obsolete result. Cache hits must still follow the application's access policy. The LRU data structure neither constructs those keys nor enforces their authority.

Our values are shared references. If a caller mutates a cached list, the next hit sees that mutation. Choosing immutable values, copying at an explicit boundary, or documenting shared ownership is part of the application contract. Eviction removes the cache's references, not every reference elsewhere in the application; it does not promise immediate reclamation of all payload memory.

For a shared mutable cache, even `get` changes state because it promotes a node. Synchronize the whole structural operation, not just the dictionary lookup. Holding one global lock while calling a slow external loader would serialize unrelated keys; releasing it permits concurrent misses and needs a separate in-progress policy if duplicate loads are unacceptable. With several worker processes, each local cache also has its own capacity, order, and copy of retained data. Exact local LRU does not become a globally coordinated eviction policy.

| Need | Suitable starting point | Remaining decision |
| --- | --- | --- |
| Understand exact eviction mechanics | Dictionary plus linked nodes | Invariants and object ownership |
| Small explicit in-process value cache | `OrderedDict` wrapper | Threading, freshness, size policy |
| Repeated stable synchronous function calls | `functools.lru_cache` | Key identity and result suitability |
| Coordinated async or cross-process loading | A design for that execution model | In-progress work and failure handling |

**Independent exercise:** add a non-promoting `peek(key)` operation to the manual cache. Predict its effect on eviction for capacity two with `put(A,1), put(B,2), peek(A), put(C,3)`. State its time bound and explain whether it is safe to add by calling `get`.

**Solution:** return `self._nodes[key].value` without unlinking or appending. A missing key raises `KeyError` through the dictionary subscript. Order stays `A,B` after peeking, so `C` evicts `A`. Calling `get` would instead make `A` recent and evict `B`, violating the new contract. Lookup has expected/amortized O(1) cost under the same hashing assumptions; concurrency and ownership restrictions still apply.

## Complete runnable reference

The following block includes the node helpers and both cache classes with no dependency on earlier blocks. The function-decorator experiment above is separate because it illustrates a different API. Run with Python 3.13 and assertions enabled.

```python
from collections import OrderedDict


class Node:
    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


def unlink(node):
    left = node.prev
    right = node.next
    left.next = right
    right.prev = left
    node.prev = None
    node.next = None


def append_mru(tail, node):
    left = tail.prev
    node.prev = left
    node.next = tail
    left.next = node
    tail.prev = node


class LRUCache:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._nodes = {}
        self._head = Node()
        self._tail = Node()
        self._head.next = self._tail
        self._tail.prev = self._head

    def __len__(self):
        return len(self._nodes)

    def get(self, key):
        node = self._nodes[key]
        unlink(node)
        append_mru(self._tail, node)
        return node.value

    def put(self, key, value):
        node = self._nodes.get(key)
        if node is not None:
            node.value = value
            unlink(node)
            append_mru(self._tail, node)
            return
        if self._capacity == 0:
            return
        node = Node(key, value)
        self._nodes[key] = node
        append_mru(self._tail, node)
        if len(self._nodes) > self._capacity:
            victim = self._head.next
            unlink(victim)
            del self._nodes[victim.key]

    def items_lru(self):
        answer = []
        node = self._head.next
        while node is not self._tail:
            answer.append((node.key, node.value))
            node = node.next
        return answer


class OrderedLRU:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._data = OrderedDict()

    def __len__(self):
        return len(self._data)

    def get(self, key):
        value = self._data[key]
        self._data.move_to_end(key)
        return value

    def put(self, key, value):
        if self._capacity == 0:
            return
        self._data[key] = value
        self._data.move_to_end(key)
        if len(self._data) > self._capacity:
            self._data.popitem(last=False)

    def items_lru(self):
        return list(self._data.items())

for cache_type in (LRUCache, OrderedLRU):
    cache = cache_type(2)
    cache.put('A', 10)
    cache.put('B', 20)
    assert cache.get('A') == 10
    cache.put('C', 30)
    assert cache.items_lru() == [('A', 10), ('C', 30)]
    cache.put('A', None)
    assert cache.get('A') is None
    assert len(cache) == 2
    zero = cache_type(0)
    zero.put('ignored', 1)
    assert zero.items_lru() == []
```

## Closing thought

An LRU cache works because the dictionary identifies the exact object to move, while the linked order identifies the exact object to evict. Preserve the agreement between those views, and keep freshness, ownership, and concurrent loading explicit: an exact replacement rule cannot supply guarantees its state never represented.

## Appendix: model and structural verification

Run this block after the complete reference. A plain list is an independent recency model; it trades speed for straightforward semantics. After each operation we compare results and order, then check the manual cache's forward links, backward links, dictionary identities, sentinel boundaries, and capacity. This catches internal corruption that a few successful lookups might otherwise hide.

```python
from itertools import product


def check_structure(cache):
    assert cache._head.prev is None
    assert cache._tail.next is None
    previous = cache._head
    node = previous.next
    seen = []
    while node is not cache._tail:
        assert node is not None
        assert all(node is not earlier for earlier in seen)
        assert node.prev is previous
        assert previous.next is node
        assert cache._nodes[node.key] is node
        seen.append(node)
        previous = node
        node = node.next
    assert cache._tail.prev is previous
    assert previous.next is cache._tail
    assert len(seen) == len(cache._nodes) <= cache._capacity
    assert {id(node) for node in seen} == {
        id(node) for node in cache._nodes.values()
    }
    backward = []
    node = cache._tail.prev
    while node is not cache._head:
        backward.append(node)
        node = node.prev
    assert backward == list(reversed(seen))


def model_step(entries, capacity, operation):
    kind, key, value = operation
    position = next((i for i, pair in enumerate(entries) if pair[0] == key), None)
    if kind == 'get':
        if position is None:
            return ('missing', key)
        pair = entries.pop(position)
        entries.append(pair)
        return ('value', pair[1])
    if position is not None:
        entries.pop(position)
    if capacity:
        entries.append((key, value))
        while len(entries) > capacity:
            entries.pop(0)
    return ('written', None)


operations = [('get', key, None) for key in ('A', 'B')]
operations += [('put', key, value) for key in ('A', 'B') for value in (None, 9)]
sequences = 0
steps = 0
for capacity in range(4):
    for length in range(6):
        for sequence in product(operations, repeat=length):
            sequences += 1
            caches = [LRUCache(capacity), OrderedLRU(capacity)]
            expected = []
            for operation in sequence:
                steps += 1
                outcome = model_step(expected, capacity, operation)
                kind, key, value = operation
                for cache in caches:
                    if kind == 'put':
                        assert cache.put(key, value) is None
                    else:
                        try:
                            actual = ('value', cache.get(key))
                        except KeyError as error:
                            actual = ('missing', error.args[0])
                        assert actual == outcome
                    assert cache.items_lru() == expected
                    assert len(cache) == len(expected)
                check_structure(caches[0])

for cache_type in (LRUCache, OrderedLRU):
    for bad_capacity, error_type in ((-1, ValueError), (True, TypeError),
                                     (1.5, TypeError), ('2', TypeError)):
        try:
            cache_type(bad_capacity)
        except error_type:
            pass
        else:
            raise AssertionError('invalid capacity accepted')
    cache = cache_type(1)
    payload = []
    cache.put(None, payload)
    assert cache.get(None) is payload
    payload.append('shared')
    assert cache.get(None) == ['shared']
    cache.put('replacement', 2)
    try:
        cache.get(None)
    except KeyError:
        pass
    else:
        raise AssertionError('evicted key remained accessible')
    cache.put('replacement', 3)
    assert len(cache) == 1 and cache.get('replacement') == 3

print(f'{sequences} operation sequences; {steps} model steps passed')
```

The exhaustive alphabet has two keys and two stored values, including `None`, across capacities zero through three and sequence lengths zero through five. The guided example separately crosses three distinct keys at positive capacity. No thread or external-service tests are claimed: the cache classes explicitly exclude concurrent operations and perform no I/O.

## Sources

- Python 3.13 documentation, [`collections.OrderedDict`](https://docs.python.org/3.13/library/collections.html#collections.OrderedDict). Supports efficient order rearrangement, `move_to_end`, and left-end eviction with `popitem(last=False)`.
- Python 3.13 documentation, [`functools.lru_cache`](https://docs.python.org/3.13/library/functools.html#functools.lru_cache). Supports the function-wrapper API, retained references, argument requirements, cache controls, concurrency limits, and suitability restrictions.
- Python 3.13 documentation, [Built-in Types: Mapping Types, `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict). Supports insertion-order behavior, missing-key exceptions, and the fact that value updates do not change insertion order.
- CPython [3.13.11 `Lib/functools.py`](https://github.com/python/cpython/blob/v3.13.11/Lib/functools.py), `_lru_cache_wrapper` fallback. Provides version-specific implementation evidence for combining a dictionary with doubly linked recency order. Public library behavior is described by the documentation above, not inferred solely from this fallback.

Verification: all eight guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. The appendix checked 37,324 operation sequences and 179,160 model steps against both cache implementations, inspecting the manual cache's structural invariants after every step. Checks covered reads, misses, updates, eviction, zero capacity, invalid capacities, cached None values, and shared mutable payloads. The function-decorator experiment verified its documented hit/miss counters. All four source URLs returned HTTP 200 and documentation fragment anchors were checked; the version-specific Python fallback was inspected for its dictionary and circular linked ordering structure. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All fourteen QA files are linked from README. Existing lesson files and study checkbox states were preserved. No unresolved factual verification gaps were identified. No concurrency, backend-service, or UI tests were run: these lesson implementations explicitly exclude concurrent mutation and perform no external I/O.

Verified on: 2026-12-08
