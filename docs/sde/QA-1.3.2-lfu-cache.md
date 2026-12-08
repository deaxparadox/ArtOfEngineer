<a id="topic-1-3-2"></a>

# 1.3.2 LFU cache: concept

A document service repeatedly reads template `A`. Then someone previews template `B` once. A third template arrives while the two-entry cache is full. Least-recently-used eviction removes `A`, even though it has supplied many more successful reads. Recent use captures one kind of evidence; repeated use captures another.

Counting use seems easy. The difficult questions come next: count since when, count which operations, and what happens when yesterday's popular document is no longer needed? This lesson builds an exact, deliberately small frequency policy, then examines how its efficient representation and production variants change the trade-offs.

**Scope:** only [study unit 1.3.2](README.md#topic-1-3-2), explicitly marked **concept** in the curriculum. We cover exact least-frequently-used eviction, recency tie-breaking, frequency buckets, aging, and the distinction between eviction and admission. Prerequisites are [1.3.1 LRU cache](QA-1.3.1-lru-cache.md#topic-1-3-1), [1.2.2 Hashing](QA-1.2.2-hashing.md#topic-1-2-2), and [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2). The linked ordering mechanism comes from the LRU lesson. We explain an efficient LFU design conceptually; the executable model intentionally scans for a victim so the policy remains easy to inspect. Service workloads below are hypothetical unless explicitly attributed to a source.

**Setup for the model:** CPython 3.13, standard library only; guided Python blocks run in order with assertions enabled. Partial sketches use `text` fences, and a complete runnable reference appears later. Capacity is an exact nonnegative integer; Boolean and non-integer capacities are rejected. Keys are hashable, with stable, non-raising hash and equality behavior. Values are stored by reference and may be `None`. Operations are single-threaded and non-reentrant. The model provides no expiry, invalidation, loading, or byte-budget interface. Recovery from memory-allocation failures or arbitrary object callbacks is outside its guarantee.

## 1.3.2.1 Frequency is meaningful only after defining its history

**Least frequently used**, abbreviated **LFU**, evicts a retained entry with the smallest recorded use count. That phrase alone does not specify a complete policy. Two implementations can reasonably count different events or retain different histories and then choose different victims.

For this lesson, a key's **residence** begins when it enters the cache and ends when it is evicted. Its count measures qualifying uses during that residence. A new insertion starts at one. A successful `get` adds one; updating an existing key with `put` also adds one. A miss changes no resident count. If an evicted key returns, its count starts over at one. We keep no historical record for absent keys.

When counts tie, evict the least recently used entry **among that minimum-count group**. This is LFU with an LRU tie breaker, not a promise to evict the globally oldest entry. A successful read and an update refresh the tie-breaking recency, matching the qualifying-use definition in the preceding lesson.

| Event | Count effect | Other effect |
| --- | --- | --- |
| New key inserted | Set to one | Becomes newest within count one |
| Successful read | Increase by one | Becomes newest within its new count |
| Existing-key update | Increase by one | Replace value and refresh recency |
| Missing-key read | No change | Raise `KeyError` |
| Eviction and later reinsertion | Old count discarded; restart at one | New residence |

Capacity zero retains nothing. The value `None` remains a legitimate cached value, so misses raise an exception instead of returning an ambiguous placeholder. These interface details agree with the LRU lesson; the eviction priority is what changes.

Now trace capacity two. The stamp is a sequence number assigned to each qualifying operation, not a wall-clock time. A smaller stamp means an older qualifying use.

```text
operation    A: (count,stamp)    B or C: (count,stamp)
put(A,10)    (1,1)               -
get(A)       (2,2)               -
get(A)       (3,3)               -
put(B,20)    (3,3)               B: (1,4)
put(C,30)    (3,3)               C: (1,5); B evicted
```

At the final step, `A` is older by recency but has count three. `B` has count one and is the LFU victim. Under LRU alone, the order before inserting `C` is `A,B`, so `A` would leave. Neither policy can prove which document will be needed next; they retain different evidence about the past.

The insertion order matters too. We choose a victim from the **existing** residents before installing a new entry into a full cache. In this policy every successful new write is admitted. If we inserted the new count-one entry into the candidate pool first, a cache full of count-ten residents could immediately reject the new entry itself. That would be a different admission policy, not an equivalent implementation detail.

**Try it:** should ten failed `get('X')` calls raise `X`'s count before it is later inserted?

**Answer:** not in this resident-only policy. Those calls have no resident record to update, and insertion starts a new count of one. Counting demand for absent keys requires additional history and changes the information being retained.

## 1.3.2.2 Make the priority visible before optimizing it

Store each resident as `(value, count, stamp)` in a dictionary keyed by its cache key. The eviction priority is the pair `(count, stamp)`: compare counts first, then use stamps only to resolve equal counts. Python compares tuples in that order.

Consider these records:

```python
records = {
    'A': (10, 3, 3),
    'B': (20, 1, 4),
}


def eviction_key(entries):
    return min(entries, key=lambda key: (entries[key][1], entries[key][2]))

assert eviction_key(records) == 'B'
records['B'] = (20, 3, 4)
assert eviction_key(records) == 'A'
```

Iterating a dictionary supplies keys. The `key` function tells `min` to compare each key's count and stamp rather than the key itself. In the first state, `(1,4)` precedes `(3,3)` because count dominates. In the second, both counts are three, so stamp three makes `A` the older victim. Payload values ten and twenty never enter the comparison. The helper requires a nonempty dictionary; the model calls it only when a positive-capacity cache is full.

This approach already specifies exact LFU behavior. It searches all `c` retained entries to select a victim, costing O(`c`) comparisons for each full-cache insertion. That cost is acceptable for a small reasoning model and makes a useful correctness oracle for an optimized structure. We must not call the model constant-time merely because lookup uses a dictionary.

Before assembling it, work through the state changes of a hit. Looking up `A` returns its old triple. Increment the operation stamp, increase the count, and replace the triple under the same key. The partial method is:

```text
value, count, old_stamp = self._entries[key]
self._tick += 1
self._entries[key] = (value, count + 1, self._tick)
return value
```

A missing dictionary key raises before the tick or any record changes. A hit returning `None` still updates the record normally. The old stamp no longer matters once this successful use has supplied a newer one.

For an existing-key write, use the same count-and-stamp transition but substitute the new value. For a new key, first evict from current residents if full, then install `(new_value, 1, new_stamp)`. Reusing a former key's discarded count would violate the residence rule.

```python
class LFUModel:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._entries = {}
        self._tick = 0

    def __len__(self):
        return len(self._entries)

    def get(self, key):
        value, count, old_stamp = self._entries[key]
        self._tick += 1
        self._entries[key] = (value, count + 1, self._tick)
        return value

    def put(self, key, value):
        if self._capacity == 0:
            return
        if key in self._entries:
            old_value, count, old_stamp = self._entries[key]
            self._tick += 1
            self._entries[key] = (value, count + 1, self._tick)
            return
        if len(self._entries) == self._capacity:
            del self._entries[eviction_key(self._entries)]
        self._tick += 1
        self._entries[key] = (value, 1, self._tick)

    def snapshot(self):
        return dict(self._entries)

cache = LFUModel(2)
cache.put('A', 10)
assert cache.get('A') == 10
assert cache.get('A') == 10
cache.put('B', 20)
cache.put('C', 30)
assert cache.snapshot() == {'A': (10, 3, 3), 'C': (30, 1, 5)}
```

`_tick` supplies distinct increasing stamps for qualifying operations within this cache instance. Stamps do not advance on misses, snapshots, or zero-capacity writes. They establish ordering, not duration. `snapshot()` copies the record mapping for observation; it does not count as a use and does not copy arbitrary payload objects deeply. Underscore-prefixed attributes are internal state, not an interface for changing counts or capacity.

The model's invariant is simple: every retained record has its exact residence count and most recent qualifying stamp, resident stamps are distinct, and size does not exceed capacity. The hit and update transitions preserve those records directly. A full-cache insertion chooses the smallest defined priority and replaces exactly that resident, so eviction obeys the policy. No timestamp scan can compensate for an incorrect event-counting contract; correctness starts with those transitions.

With bounded-cost hashes, equality, and integer operations, reads and existing-key writes have expected/amortized O(1) dictionary cost. New writes into a full cache cost O(`c`) due to victim selection. Metadata uses O(`c+1`) retained records and counters, excluding payload size. Counts and stamps grow with successful uses, so arbitrary-precision integer costs eventually exceed the bounded-cost model; a constant number of integer objects is not a constant bit budget.

**Try it:** capacity is one. Insert `A`, read it five times, insert `B`, then insert `A` again. What count does the final `A` have?

**Answer:** one. `A`'s old residence ended when `B` evicted it. Recreating its record starts a new residence rather than resurrecting the old count of six. With capacity one, our always-admit LFU cannot retain two competing histories at all.

## 1.3.2.3 Group equal counts instead of rescanning all entries

To improve victim selection, group residents by frequency. A **frequency bucket** contains exactly the entries with one count. Order each bucket from oldest to newest qualifying use, using the LRU list mechanism already taught. A key-to-entry dictionary identifies an entry directly; the entry records which bucket owns it.

After `put(A), put(B), get(A), get(B)`, both counts are two. `A` reached count two first, so its use is older within that bucket:

```text
key lookup: A -> its entry      B -> its entry

frequency 2: [A -> B]     oldest -> newest
minimum frequency: 2
```

Inserting `C` into this full cache evicts `A`, the first entry of the minimum bucket. The new key enters count one, becoming the new minimum:

```text
frequency 1: [C]
frequency 2: [B]
minimum frequency: 1
```

Now read `C`. Remove it from bucket one, increase its count to two, and append it at the newest end of bucket two. Bucket one becomes empty and is removed.

```text
frequency 2: [B -> C]
minimum frequency: 2
```

The scanning model can check the same policy transition without implementing buckets:

```python
tie = LFUModel(2)
tie.put('A', 10)
tie.put('B', 20)
tie.get('A')
tie.get('B')
assert tie.snapshot() == {'A': (10, 2, 3), 'B': (20, 2, 4)}
tie.put('C', 30)
assert tie.snapshot() == {'B': (20, 2, 4), 'C': (30, 1, 5)}
tie.get('C')
assert tie.snapshot() == {'B': (20, 2, 4), 'C': (30, 2, 6)}
assert eviction_key(tie.snapshot()) == 'B'
```

The order is not alphabetical and not insertion order. `C`'s new qualifying use is later than `B`'s. Every entry arriving at a frequency bucket has just received a use at that new count, so appending it at the bucket's recent end maintains the desired tie order. A single global recency list alone does not make the least-recent member of the lowest-count group directly accessible.

A common exact design keeps a dictionary of buckets and a `min_frequency` value. Its hit transition is the following conceptual procedure, not additional runnable implementation:

```text
find the entry and its old frequency f
remove the entry from bucket f
append it to the recent end of bucket f + 1
if bucket f became empty:
    remove that bucket
    if min_frequency was f:
        set min_frequency to f + 1
```

Why may the minimum increase to exactly `f+1`, rather than searching for the next occupied count? We are moving an entry **into** `f+1` right now. If the old minimum bucket emptied, every other remaining count is greater than `f`, and the newly populated `f+1` bucket is therefore a smallest one. This reasoning depends on increments being exactly one.

For a new insertion into a full cache, take the oldest entry from `bucket[min_frequency]`, remove its key mapping, then install the newcomer in bucket one and set the minimum to one. The newcomer supplies an occupied bucket one even if evicting the previous victim emptied another bucket. This is why the short minimum-update rule is sufficient for the `get`/`put` interface.

The same shortcut does **not** handle arbitrary deletion. If buckets two and nine are occupied and an invalidation removes the final entry from bucket two, setting the minimum to three points to an absent bucket. A separate linked ordering of occupied frequency buckets can expose the next bucket directly. Adding deletion, bulk decay, or expiry requires revisiting the minimum-maintenance invariant instead of silently reusing the hit rule.

Under bounded-cost counter and hash operations, direct entry references plus bucket endpoints permit a bounded number of structural changes per hit, insertion, or eviction. Dictionary work gives expected/amortized O(1) operations under the usual hashing assumptions; this is not a worst-case guarantee against adversarial keys. Empty buckets must be removed, or historical frequency levels can accumulate metadata despite bounded resident capacity.

The original constant-time LFU paper describes linked frequency groups and direct item lookup. Our LRU order **within** equal-frequency groups is an explicit tie-breaking refinement, not a claim that every LFU design or the paper mandates the same victim among ties. An `OrderedDict` can represent a bucket with efficient key removal and endpoint operations, but the LRU lesson already covers those mechanics; building another full linked implementation would obscure this study unit's conceptual scope.

A heap is another possible representation of `(frequency, stamp)` priority. It needs a way to update a key's priority on every qualifying use, such as an index-aware heap or stale-record tracking. It generally trades logarithmic heap work for a different implementation structure; pushing a new record without controlling obsolete records can grow metadata beyond resident capacity. The bucket approach exploits the special transition from `f` to `f+1`.

**Try it:** bucket one contains only `A`; bucket four contains `B`. A hit promotes `A` to count two. May the minimum jump directly to four because that bucket already existed?

**Answer:** no. The promotion just created or filled bucket two with `A`, so two is now the minimum. Looking only at previously existing buckets forgets the state change currently being performed.

## 1.3.2.4 Popularity changes, but exact lifetime counts do not forget

Frequency can protect repeated demand against a stream of one-time requests. It can also protect an obsolete entry for far too long. Suppose capacity is two and the resident state is `A:100, B:1`. No more requests for `A` will arrive, but demand now alternates between `B` and `C`.

Under our always-admit policy, loading `C` evicts count-one `B`. Loading `B` then evicts count-one `C`, which starts its next residence at one again. `A` remains untouched at one hundred. A common expectation is that the newcomer will eventually “catch up,” but it cannot accumulate hits while repeatedly losing its residence.

```python
stuck = LFUModel(2)
stuck.put('A', 'old')
for _ in range(99):
    stuck.get('A')
stuck.put('B', 'new-B')
for key in ('C', 'B', 'C', 'B'):
    stuck.put(key, 'new-' + key)
assert stuck.snapshot()['A'][1] == 100
assert stuck.snapshot()['B'][1] == 1
assert 'C' not in stuck.snapshot()
```

The loop models a request that misses and then loads its value; no successful read occurs between a newcomer's reinsertion and eviction. These are illustrative workload transitions, not a benchmark. LRU would adapt differently after the workload changed because old `A` eventually loses its recency protection. That does not make LRU universally superior: the opening example showed precisely the opposite local outcome.

**Aging**, also called **decay**, deliberately reduces the influence of older evidence. A simple hypothetical policy periodically replaces each positive count `f` with `max(1, f // 2)`. A frequency of one hundred becomes fifty, then twenty-five, and so on. This is a policy change: future victims are based on decayed scores, not exact uses since insertion.

Even that simple rule needs careful bookkeeping. Decay can merge old buckets into one score. If entries at count two and count three both become count one, the tie order must reflect their actual last-use stamps across both former groups. For example, an entry at count two with stamp twenty and one at count three with stamp ten both decay to one, but the latter must be the older tie candidate. Concatenating the old count-two bucket before count three would reverse that required order. A full eager rebuild has work proportional to the entries it inspects, with additional ordering work depending on representation; it cannot be advertised as the same constant-sized promotion operation.

A **sliding window** counts only requests in a recent time or request interval. Maintaining an exact window requires remembering enough history to remove expired contributions. A compact approximate score instead trades exactness for bounded metadata and cheaper updates. Whichever approach is chosen, specify the history horizon, the update rule, and the metadata costs before comparing it with exact resident LFU.

**Try it:** does adding a time to live, or TTL, automatically make a count decay smoothly?

**Answer:** no. TTL removes or expires a whole entry according to an age rule; decay changes the score used to compare retained entries. Expiry can cause a later reinsertion to restart a count, but that is not the same mechanism as gradually reducing evidence. Freshness and eviction priority remain separate policies, as in [1.3.1](QA-1.3.1-lru-cache.md#topic-1-3-1).

## 1.3.2.5 Two documented designs use frequency differently

### Redis: approximate, decaying eviction evidence

Redis's official key-eviction documentation describes LFU as an approximation available since Redis 4.0. It uses probabilistic counters, decay, and sampled candidates rather than maintaining an exact global ordering by lifetime counts. A **probabilistic counter** updates according to a probability rule instead of adding one for every use; its stored score estimates activity using less metadata than an unbounded exact count.

The documentation distinguishes `allkeys-lfu`, which applies the LFU candidate policy across keys, from `volatile-lfu`, which restricts it to keys with an expiration configured. Eligibility and ranking are separate decisions: a low score does not make an ineligible key an eviction candidate. Redis's frequency score should therefore not be read as an exact count from our model, and an individual victim need not match the exact minimum we would compute. Check the deployed Redis version and configuration before relying on operational details; no Redis instance or tuning experiment is run in this lesson.

### TinyLFU: estimate whether a newcomer deserves admission

The original TinyLFU paper introduces an approximate frequency-based **admission** policy. Instead of admitting every newly loaded object, compare evidence about the incoming candidate with evidence about a resident eviction candidate. A request may still receive its freshly loaded response even when the response is not retained in the main cache.

For a hypothetical comparison, suppose a candidate's recent estimated count is one and the proposed resident victim's is eight. A frequency-based admission test can decline to replace the resident. If repeated demand later raises the candidate's estimate, its admission decision may change. These numbers illustrate the comparison; they are not a reported TinyLFU experiment or a complete specification of its tie rules.

This requires history that can describe objects outside the current resident set. Our `LFUModel` has no such history: an absent key has no record until insertion. TinyLFU's compact recent-history estimate can be combined with a separate eviction policy; it is not simply our exact resident-count cache with a smaller counter. The paper also develops a combined window-based design, but reconstructing that algorithm is beyond this introductory unit. No universal hit-rate ranking follows from its name.

## 1.3.2.6 Choose evidence to match the objective

| Policy or mechanism | Main evidence retained | What it decides |
| --- | --- | --- |
| LRU | Recency of qualifying uses | Which resident leaves |
| Exact resident LFU here | Count since insertion, then recency | Which resident leaves |
| Decaying LFU score | Frequency evidence with forgetting | Which eligible resident is a candidate |
| TinyLFU admission | Approximate recent demand, including nonresidents | Whether a candidate should enter |

An exact policy guarantee means the implementation follows its defined priority. It does not mean optimal future hit rate. **Hit rate** is successful cache lookups divided by all lookups over a stated workload. Evaluate it on request traces that represent the intended workload, including changes in popularity, warm-up, and scans over one-use objects. A single friendly trace is not evidence that frequency wins in deployment.

Hit rate may also miss the application's cost objective. A small, cheap response and a large, expensive model result each count as one hit in that metric. Request cost, latency, payload bytes, and tenant fairness can change what “better” means. A tenant is a customer or organization sharing infrastructure while requiring appropriate data isolation. Large repeated traffic from one tenant can dominate global frequency scores unless admission, capacity sharing, or quotas reflect the desired policy.

Keep key identity and freshness obligations from the LRU lesson. A model-result cache may need document revision and model version in addition to a tenant-scoped input identity. More frequent access does not make an obsolete value correct or authorize a caller to receive it. Entry-count capacity does not bound payload bytes, and an in-process policy does not coordinate several worker processes.

Finally, recording frequency is a write to cache metadata even on a value hit. Protect the whole update if operations can overlap. Our exact model supplies no concurrent-load coalescing, meaning it does not arrange for several misses to share one in-progress computation. Approximate counters can reduce some accounting costs, but they do not independently provide that loading guarantee either.

**Independent exercise:** define a variant in which existing-key writes replace the value and refresh recency but do **not** increase frequency. With capacity two, run `put(A,1), get(A), put(B,2), put(B,3), put(C,4)`. Which key does our policy evict, and which does the variant evict? Identify the implementation change and the affected proof assumptions.

**Solution:** our policy reaches `A:2` with an older stamp and `B:2` with a newer stamp, so it evicts `A` on the tie. The variant leaves `B:1` and evicts `B`. Its existing-key update would retain `count` rather than use `count+1`, while still assigning a newer stamp. In a bucket implementation, that update stays within its current frequency bucket and moves to the recent end instead of promoting to the next bucket. The minimum need not change on that same-bucket update. Neither answer is an LFU bug until the qualifying-use contract has been chosen.

## Complete runnable policy model

This reference combines the helper and model constructed above. It runs independently with Python 3.13. Victim selection remains a linear scan; the constant-time bucket design is conceptual, not an unimplemented performance claim about this class.

```python
def eviction_key(entries):
    return min(entries, key=lambda key: (entries[key][1], entries[key][2]))


class LFUModel:
    def __init__(self, capacity):
        if type(capacity) is not int:
            raise TypeError('capacity must be an integer')
        if capacity < 0:
            raise ValueError('capacity must be nonnegative')
        self._capacity = capacity
        self._entries = {}
        self._tick = 0

    def __len__(self):
        return len(self._entries)

    def get(self, key):
        value, count, old_stamp = self._entries[key]
        self._tick += 1
        self._entries[key] = (value, count + 1, self._tick)
        return value

    def put(self, key, value):
        if self._capacity == 0:
            return
        if key in self._entries:
            old_value, count, old_stamp = self._entries[key]
            self._tick += 1
            self._entries[key] = (value, count + 1, self._tick)
            return
        if len(self._entries) == self._capacity:
            del self._entries[eviction_key(self._entries)]
        self._tick += 1
        self._entries[key] = (value, 1, self._tick)

    def snapshot(self):
        return dict(self._entries)

cache = LFUModel(2)
cache.put('A', 10)
assert cache.get('A') == 10
assert cache.get('A') == 10
cache.put('B', 20)
cache.put('C', 30)
assert cache.snapshot() == {'A': (10, 3, 3), 'C': (30, 1, 5)}
cache.put('C', None)
assert cache.get('C') is None
assert cache.snapshot()['C'][1] == 3
zero = LFUModel(0)
zero.put('ignored', 1)
assert len(zero) == 0
```

## Closing thought

Frequency is a statement about a chosen history, not an intrinsic property of a key. Define that history and its forgetting rules first; then the buckets, counters, and eviction decisions have a precise job to perform.

## Appendix: policy verification

Run this block after the complete reference. The independent oracle stores a list of qualifying-use stamps for each residence instead of maintaining an incremented counter. Eviction compares history length and last use. Exhaustive operation sequences check values, misses, residence resets, update semantics, stamps, and size; the guided workload separately demonstrates the old-popularity failure.

```python
from itertools import product


def history_step(records, clock, capacity, operation):
    kind, key, value = operation
    if kind == 'get':
        if key not in records:
            return clock, ('missing', key)
        stored, history = records[key]
        clock += 1
        records[key] = (stored, history + [clock])
        return clock, ('value', stored)
    if capacity == 0:
        return clock, ('written', None)
    if key in records:
        stored, history = records[key]
    else:
        if len(records) == capacity:
            shortest = min(len(history) for stored, history in records.values())
            candidates = [k for k, (stored, history) in records.items()
                          if len(history) == shortest]
            victim = min(candidates, key=lambda k: records[k][1][-1])
            del records[victim]
        history = []
    clock += 1
    records[key] = (value, history + [clock])
    return clock, ('written', None)


operations = [('get', key, None) for key in ('A', 'B', 'C')]
operations += [('put', key, value) for key in ('A', 'B', 'C')
               for value in (None, 7)]
sequences = 0
steps = 0
for capacity in range(4):
    for length in range(5):
        for sequence in product(operations, repeat=length):
            sequences += 1
            cache = LFUModel(capacity)
            history = {}
            clock = 0
            for operation in sequence:
                steps += 1
                clock, expected = history_step(history, clock, capacity, operation)
                kind, key, value = operation
                if kind == 'get':
                    try:
                        actual = ('value', cache.get(key))
                    except KeyError as error:
                        actual = ('missing', error.args[0])
                    assert actual == expected
                else:
                    assert cache.put(key, value) is None
                expected_records = {
                    k: (stored, len(uses), uses[-1])
                    for k, (stored, uses) in history.items()
                }
                assert cache.snapshot() == expected_records
                assert cache._tick == clock
                assert len(cache) == len(history) <= capacity
                stamps = [record[2] for record in cache.snapshot().values()]
                assert len(stamps) == len(set(stamps))

for bad, error_type in ((-1, ValueError), (True, TypeError),
                        (1.5, TypeError), ('2', TypeError)):
    try:
        LFUModel(bad)
    except error_type:
        pass
    else:
        raise AssertionError('invalid capacity accepted')

cache = LFUModel(1)
payload = []
cache.put(None, payload)
assert cache.get(None) is payload
payload.append('shared')
assert cache.get(None) == ['shared']
cache.put('B', 2)
cache.put(None, None)
assert cache.snapshot()[None][1] == 1
assert cache.get(None) is None
before = cache.snapshot()
try:
    cache.get('absent')
except KeyError:
    pass
else:
    raise AssertionError('missing key did not raise')
assert cache.snapshot() == before
print(f'{sequences} operation sequences; {steps} history-model steps passed')
```

These are correctness checks on the scanning model, not tests of a bucket implementation, Redis, or TinyLFU. The oracle deliberately retains growing histories so its semantics are inspectable; that storage strategy is not proposed as an efficient cache representation. No concurrent operations or external services are exercised.

## Sources

- Ketan Shah, Anirban Mitra, and Dhruv Matani, [*An O(1) algorithm for implementing the LFU cache eviction scheme*](https://arxiv.org/pdf/2110.11602), manuscript dated August 16, 2010; arXiv version posted October 22, 2021. Supports direct lookup and linked frequency groups for constant-sized structural LFU operations. Our explicit LRU tie breaker is a refinement of the conceptual policy, not attributed to every version of LFU.
- Redis documentation, [Key eviction: LFU eviction](https://redis.io/docs/latest/develop/reference/eviction/#lfu-eviction), LFU available since Redis 4.0. Supports approximate counters, decay, sampling, and the distinction between `allkeys-lfu` and `volatile-lfu`. This is current documentation checked on the verification date, not a test of a particular deployed release or default tuning.
- Gil Einziger, Roy Friedman, and Ben Manes, [*TinyLFU: A Highly Efficient Cache Admission Policy*](https://arxiv.org/abs/1512.00727v2), arXiv version 2, December 3, 2015. Supports approximate recent-frequency evidence for comparing an incoming candidate with a resident eviction candidate, and the distinction between admission and replacement.
- Python 3.13 documentation, [`collections.OrderedDict`](https://docs.python.org/3.13/library/collections.html#collections.OrderedDict). Supports efficient endpoint ordering and removal operations useful for recency ordering inside frequency buckets; no optimized LFU implementation is supplied by this class alone.

Verification: all four guided Python blocks, the independent complete model, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. The appendix checked 29,524 operation sequences and 114,408 steps against an independent use-history oracle, covering hits, misses, writes, ties, eviction, and residence resets. Explicit checks exercised zero and invalid capacities, None keys and values, shared payloads, and the old-popularity workload. All four listed source URLs returned HTTP 200 after retrying the Redis documentation request with a browser user agent; documentation fragment anchors were checked. The constant-time LFU paper was retrieved from its accessible arXiv copy and its frequency-group design inspected. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All fifteen QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No optimized bucket cache, Redis instance, TinyLFU implementation, concurrency behavior, or application UI was executed or tested; those boundaries are explicit in this conceptual lesson.

Verified on: 2026-12-08
