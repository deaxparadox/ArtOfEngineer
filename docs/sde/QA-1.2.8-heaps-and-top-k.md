<a id="topic-1-2-8"></a>

# 1.2.8 Heaps and top-K

A document-ranking stage receives candidates one at a time but needs only the best three. Sorting every candidate at the end is straightforward. Retaining every candidate, however, may become the dominant memory cost when the input is long. Sorting the retained candidates after every arrival also maintains more order than the decision requires.

The next arrival asks one immediate question: is it better than the weakest candidate we are currently keeping? A heap can keep that particular candidate accessible without fully ordering the others. We will construct that retained set, define what equal scores mean, and then reuse the heap idea to combine already-sorted streams.

**Scope:** only [study unit 1.2.8](README.md#topic-1-2-8). Prerequisites are [1.1.4 Heap mechanics](QA-1.1-foundations.md#topic-1-1-4), [1.1.5 Sorting, keys, and stability](QA-1.1-foundations.md#topic-1-1-5), and [1.1.2 Amortized analysis](QA-1.1-foundations.md#topic-1-1-2). We rely on those foundations instead of re-deriving the whole heap implementation. Iterator and generator behavior needed for merging is explained before use. All ranking and worker scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks build on preceding blocks; run them in order with assertions enabled. The later **Complete runnable reference** is self-contained, and the larger verification suite is an optional appendix. Scores and `k` are integers, inputs are finite unless a prefix-consumption example states otherwise, and source data is not concurrently mutated. Sign checks reject negative `k`; these examples otherwise assume their documented types. Operation counts use bounded-cost arithmetic and comparisons. Space discussions count retained references and separately explain payload size.

## Begin with a full-sort baseline

For scores `[4, 9, 1, 7, 9, 3]` and `k=3`, the expected answer is `[9, 9, 7]`. Here **top-K** means the largest `k` input occurrences, or all occurrences when fewer than `k` arrive. Repeated equal values occupy separate result positions; this is not a distinct-value query.

A full descending sort followed by a slice expresses the requirement directly. For `k=0`, this API returns immediately without consuming the input. Give negative `k` an error rather than Python's unrelated negative-slice meaning.

```python
def largest_sorted(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    return sorted(scores, reverse=True)[:k]


scores = [4, 9, 1, 7, 9, 3]
assert largest_sorted(scores, 3) == [9, 9, 7]
assert largest_sorted(scores, 20) == [9, 9, 7, 4, 3, 1]
assert largest_sorted([], 3) == []
assert largest_sorted(scores, 0) == []
```

For positive `k`, sorting consumes the input and materializes a list of all `n` scores, even when the returned slice is tiny. Worst-case sort work is `O(n log(n+1))` under the comparison model, with `O(n)` temporary/retained sorting storage in the worst case. This is a useful baseline and may be the simplest practical choice when most of the input is required.

To reduce retained state when `k` is small, first consider keeping only `k` unsorted scores and scanning them for the minimum before every admission decision. That limits storage but costs up to `O(n*k)` comparisons. The scan repeats the same question: which retained value is weakest? Arrange the retained values so that answer stays at a known position.

## The smallest retained score is the boundary to protect

A **min-heap** keeps a smallest value at its root, `heap[0]`. As taught in 1.1.4, its array represents a complete binary tree, with each parent no greater than its children. That ordering is partial: `[4, 9, 7]` is a valid heap even though the list is not sorted. The final slot need not contain the largest value.

It can initially seem natural to use a max-heap when looking for the largest scores. But the admission decision needs the smallest value among the retained largest scores. That is the value a stronger arrival should evict. The heap direction follows the next decision, not the word “largest” in the output requirement.

For the six scores, retain at most three values:

```text
arrival   heap after decision      reason
4         [4]                      room remains
9         [4, 9]                   room remains
1         [1, 9, 4]                room remains
7         [4, 9, 7]                replace weakest 1
9         [7, 9, 9]                replace weakest 4
3         [7, 9, 9]                reject 3; weaker than 7
```

The first three values fill the available slots. On arrival `7`, replacing root `1` leaves values `4`, `9`, and `7`; heap repair places the new weakest value `4` at the root. Arrival `9` then replaces `4`. Finally `3` cannot improve the retained result, so nothing changes. Sorting just the final three values gives `[9, 9, 7]`.

The exact arrangement among equal values is not a separate guarantee; root access and the parent-child rule are the properties we use. You can observe the first replacement directly with `heapq`, which operates on an ordinary Python list:

```python
import heapq

retained = []
for score in (4, 9, 1):
    heapq.heappush(retained, score)
assert retained == [1, 9, 4]
removed = heapq.heapreplace(retained, 7)
assert removed == 1
assert sorted(retained) == [4, 7, 9]
assert retained[0] == 4
```

`heappush` inserts and repairs order. `heapreplace` removes the old root, inserts the new value, and repairs order without changing heap length. Because replacement always discards an old item, we must establish that the new item is worth admitting first.

The admission step is this partial Python fragment, not a standalone program:

```text
if score > retained[0]:
    heapq.heapreplace(retained, score)
```

Before the heap fills, there is no candidate to discard; push instead. After processing the stream, sort the retained values for the requested output order:

```python
def largest_scores(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for score in scores:
        if len(retained) < k:
            heapq.heappush(retained, score)
        elif score > retained[0]:
            heapq.heapreplace(retained, score)
    return sorted(retained, reverse=True)


assert largest_scores(iter(scores), 3) == [9, 9, 7]
assert largest_scores([2, 2, 2], 2) == [2, 2]
assert largest_scores([-4, -1, -3], 2) == [-1, -3]
assert largest_scores([], 3) == []
assert largest_scores(scores, 0) == []
```

The `k=0` return also prevents reading a nonexistent root. For positive `k`, every root comparison happens only after at least one value has filled the heap. Equal scores need not replace each other in this value-only function because their numeric contributions are interchangeable. Record identities will require an explicit tie policy next.

### Why local replacement preserves the global result

After the first arrival, the retained set contains the best available score. Suppose after a prefix it contains exactly the largest `min(k, prefix_length)` occurrences. If space remains, every occurrence still belongs. If the heap is full, any new score no larger than its weakest retained score can be discarded: `k` retained scores are already at least as good. A larger score replaces precisely that weakest occurrence, leaving the best `k` among the old prefix plus the new item.

That **invariant**, the condition preserved after every arrival, explains correctness beyond the six-value trace. It also shows what is lost: discarded occurrences cannot later be recovered without rereading or separately storing input. A fixed top-three summary cannot promise to answer a later top-ten request exactly.

**Small exercise.** Predict the heap's values after replacing the last arrival `3` with `10`. Root `7` is evicted, leaving values `[9, 9, 10]`; the requested descending result is `[10, 9, 9]`. An implementation that reads only the first three arrivals never reaches this result. Retention is bounded, but inspection of the finite stream is still necessary.

### Combined operations have different admission semantics

`heappushpop(heap, item)` conceptually considers the old heap plus the new item and returns the smallest, retaining the others. Once a largest-K heap is full, it can reject a weak arrival without changing retained membership. `heapreplace`, by contrast, always replaces an existing root and is correct here only after an admission check.

```python
push_pop_heap = [7, 9, 9]
assert heapq.heappushpop(push_pop_heap, 3) == 3
assert push_pop_heap == [7, 9, 9]

replace_heap = [7, 9, 9]
assert heapq.heapreplace(replace_heap, 3) == 7
assert sorted(replace_heap) == [3, 9, 9]  # wrong retained top-three values
assert heapq.heappushpop([], 3) == 3
try:
    heapq.heapreplace([], 3)
except IndexError:
    pass
else:
    raise AssertionError("replacement requires an existing root")
```

The weak-arrival example exposes why these operations cannot be substituted just because both contain “push” or “replace” in their descriptions. An empty-heap `heappushpop` does not fill the heap; it immediately returns the arriving item. Filling and maintaining a bounded heap are different phases.

## Add payloads and define exactly who wins a tie

A ranking service needs records, not just scores. Extend the original stream with two more score-9 candidates, named `g` and `h`. Candidate `b` is the earliest score `9`, then `e`, then `g`, then `h`. For top three, define the required result as `b`, `e`, and `g`: higher score wins, and earlier arrival wins when scores tie.

A tuple `(score, payload)` is tempting. Python compares tuple fields from left to right, so equal scores would force a comparison of payloads. Two dictionary payloads do not provide the ordering needed by the heap. Even orderable payloads would introduce an accidental tie policy based on their contents.

Separate ranking from the payload. Assign each arrival a position and store `(score, -arrival, payload)`. Larger rank tuples mean better candidates: larger scores win, and for equal scores, an earlier arrival has a larger negated position. At equal score, arrival `1` encodes `-1`, which is better than arrival `4` encoded as `-4`.

```text
candidate  score  arrival  comparison prefix
b            9      1     (9, -1)
e            9      4     (9, -4)
g            9      6     (9, -6)
h            9      7     (9, -7)

among b/e/g, root is g: the weakest retained tie
h is weaker than g, so reject h
```

Arrival positions are unique within the call. Thus no two different entries have equal comparison prefixes, and tuple ordering never needs to inspect their payload fields. The root remains the weakest retained candidate, now under a complete rank policy rather than score alone.

`enumerate` supplies the arrival position as the stream is read. The earlier value-only function's admission logic can stay unchanged in shape; compare complete entries rather than scores. A reverse sort of those entries gives high score first and earlier arrival first. Unpack the internal rank fields to return `(score, payload)` pairs.

```python
def top_k_records(records, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for arrival, (score, payload) in enumerate(records):
        entry = (score, -arrival, payload)
        if len(retained) < k:
            heapq.heappush(retained, entry)
        elif entry > retained[0]:
            heapq.heapreplace(retained, entry)
    return [(score, payload) for score, _, payload in sorted(retained, reverse=True)]


records = [(score, {"id": label})
           for score, label in zip(scores, ("a", "b", "c", "d", "e", "f"))]
records += [(9, {"id": "g"}), (9, {"id": "h"})]
ranked = top_k_records(iter(records), 3)
assert [payload["id"] for _, payload in ranked] == ["b", "e", "g"]
assert all(score == 9 for score, _ in ranked)
assert ranked[0][1] is records[1][1]
assert top_k_records([], 3) == []
```

The underscore in the final unpacking discards the internal negated arrival field; it is not part of the public result. The identity assertion shows that output payloads are the original objects. Creating tuple entries and an output list does not deep-copy dictionary contents. A caller modifying a returned payload can therefore affect the original object too.

After `g` arrives, `b`, `e`, and `g` occupy the three slots. Candidate `h` ties their scores but has a worse arrival rank than root `g`, so the admission comparison rejects it. A full stable sort by score alone gives the same intended output because stable sorting preserves original order among equal keys, as established in 1.1.5.

**Small check.** What if the tie field were positive `arrival` instead? A later equal-score candidate would rank higher and could evict an earlier one. Unique counters prevent payload-comparison errors, but their direction also defines behavior. For a min-priority task queue choosing the next earliest task, the desired direction differs from a min-heap retaining the best records.

## Try it yourself: retain the smallest K instead

For the original scores `[4, 9, 1, 7, 9, 3]`, return the three smallest values in ascending order. Which retained value should be exposed for eviction? Predict what happens to the first three retained scores when `7` arrives, then construct a solution using Python 3.13's ordinary min-heap operations.

Before reading the solution, state the expected final result and the comparison used to reject the second `9`. Do not reuse the largest-K comparison without changing what its root represents.

### Solution and explanation

The result is `[1, 3, 4]`. The weakest retained candidate is now the **largest** retained original score. A max-heap would expose it directly; for numeric scores, a min-heap of negated scores does the same job. Among the first three scores `4`, `9`, and `1`, the root stores `-9`, representing original score `9`.

Arrival `7` encodes as `-7`, which is greater than `-9`, so replacing that encoded minimum evicts original `9`. Later arrival `9` encodes as `-9`, smaller than the current root representing original `7`, so it is rejected. Finally original `3` evicts `7`. The original values retained are `4`, `1`, and `3`, which we sort ascending.

```python
def smallest_scores(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for score in scores:
        encoded = -score
        if len(retained) < k:
            heapq.heappush(retained, encoded)
        elif encoded > retained[0]:
            heapq.heapreplace(retained, encoded)
    return sorted(-encoded for encoded in retained)


assert smallest_scores(iter(scores), 3) == [1, 3, 4]
assert smallest_scores([-4, -1, -3], 2) == [-4, -3]
assert smallest_scores([2, 2, 2], 2) == [2, 2]
assert smallest_scores([], 3) == []
```

Negation reverses numeric order; it is not a general technique for arbitrary objects. The encoded comparison retains the same bounded-heap structure as before, and decoding happens only for output. If smallest-K records also need stable ties, their rank policy must be designed explicitly rather than assuming that negating the score reverses every desired field correctly.

## Merge sorted streams by retaining only their current heads

Now suppose three sources already produce ascending values: `[1, 7]`, `[2, 4]`, and `[3, 6]`. The required merged output is `[1, 2, 3, 4, 6, 7]`. Sorting their concatenation works but ignores each source's existing order and materializes every value before returning anything.

The next overall value must be one of the sources' current heads. A hidden value cannot precede its own head because that source is sorted. Retain one current head per nonempty source and use a min-heap to choose the next head. After emitting it, read only that source's next value and repair the heap; if the source is exhausted, remove its entry.

```text
source 0: 1, 7      source 1: 2, 4      source 2: 3, 6

heads before output      emit    next head from winner
1, 2, 3                    1     source 0 supplies 7
7, 2, 3                    2     source 1 supplies 4
7, 4, 3                    3     source 2 supplies 6
7, 4, 6                    4     source 1 exhausted
7, 6                       6     source 2 exhausted
7                          7     source 0 exhausted
```

The table lists heads by source for clarity, not their physical heap-array positions. Before each output decision, the heap contains exactly the first not-yet-emitted value of every nonexhausted source. Its smallest head is therefore the next global value. Updating only the winning source restores that condition for the next decision.

### Yield values without assembling a result list

An **iterator** is a reader that returns successive values when `next` is called. `iter(source)` obtains such a reader. A **generator function** contains `yield`: calling the function creates an iterator, and each `yield` returns a value while pausing the function's local state until the next request.

```python
def two_values():
    yield 1
    yield 2


reader = two_values()
assert next(reader) == 1
assert next(reader) == 2
end = object()
assert next(reader, end) is end
```

The second argument to `next` supplies a default after exhaustion. A fresh `object()` is a private marker distinguishable by identity from any actual integer value. This lets merge initialization skip empty sources without treating a numeric value such as zero as a special case.

Store heap entries `(value, source_number, iterator)`. The source number breaks equal-value ties without comparing iterator objects. There is at most one live entry per source, so different entries have distinct source numbers when their values tie.

First read each head into a list and call `heapify`, the linear-time heap construction taught in 1.1.4. Then repeatedly yield the root and advance its iterator. A replacement is unconditional here because the emitted head is being retired; this is different from deciding whether a top-K arrival deserves admission.

```python
def merge_sorted(streams):
    end = object()
    heads = []
    for source_number, stream in enumerate(streams):
        iterator = iter(stream)
        value = next(iterator, end)
        if value is not end:
            heads.append((value, source_number, iterator))
    heapq.heapify(heads)
    while heads:
        value, source_number, iterator = heads[0]
        yield value
        following = next(iterator, end)
        if following is end:
            heapq.heappop(heads)
        else:
            heapq.heapreplace(heads, (following, source_number, iterator))


assert list(merge_sorted(([1, 7], [2, 4], [3, 6]))) == [1, 2, 3, 4, 6, 7]
assert list(merge_sorted(([], [0, 2], [0, 1]))) == [0, 0, 1, 2]
assert list(merge_sorted(())) == []
reader = merge_sorted(([1, 7], [2, 4], [3, 6]))
assert next(reader) == 1
assert next(reader) == 2
```

The `yield` pauses before advancing the winning source. On resumption, that source supplies its following value and the heap is repaired before another output is chosen. While paused, the old root represents the just-yielded item; the one-unemitted-head invariant is restored before the next selection. Calling `merge_sorted` alone does not read heads yet; iteration starts that work.

Every input source must already be sorted in ascending integer order. The function does not validate all streams before yielding, and an out-of-order source can make its output wrong. The source collection must be finite so initialization finishes. Individual sources must be finite for full exhaustion; an explicitly requested finite prefix can also be produced from suitable infinite sorted sources. That does not guarantee a first result if obtaining an initial head blocks forever.

For `p` sources and `N` values fully emitted, initialization costs `O(p)` including initial reads when each `next` call costs constant time, and merging costs `O(N log(p+1))`, giving total `O(p + N log(p+1))` plus constant call overhead. Retained heap/iterator state is `O(p)`. Turning the result into `list(...)` adds `O(N)` output storage; incremental consumption avoids building that output list, not the sources' own storage or buffers.

`heapq.merge` is the standard-library alternative for this sorted-stream requirement. It also supports key-based and descending merges under its documented input-order assumptions. If an upstream iterator raises an error, our function propagates it; values already yielded cannot be retracted by a later exception. Retry, checkpointing, closing externally owned files, and reconciling partially consumed sources need an explicit surrounding design.

## Deeper: choose the retained state and its guarantees deliberately

### Include final ordering and payload retention in the cost

For positive `k`, let `n` be candidate count and `r = min(n, k)`. The heap stays no larger than `r`. Insertion and repair paths use `O(log(r+1))` comparisons, while rejected arrivals still require inspection and a root comparison. List growth during filling contributes amortized work, as qualified in [1.1.4](QA-1.1-foundations.md#topic-1-1-4).

The selection phase has an `O(n log(r+1))` upper bound, followed by `O(r log(r+1))` worst-case comparison work to order the result. Retained auxiliary and output references are each `O(r)`; overall additional reference storage remains `O(r)`. When `k=1`, a scan suffices and the bound is linear. For `k=0`, the explicit early returns perform constant work without reading input. An empty input also has constant call overhead.

A bounded number of references is not a bounded number of payload bytes. Keeping a dictionary may retain other large objects reachable through it. Input lists that were already materialized also remain input storage; replacing a sort with a heap does not erase that list. End-to-end memory improvement requires an upstream producer that can supply candidates incrementally without retaining all of them elsewhere.

A counter's integer representation can also grow with stream length. The standard reference-operation model abstracts that bit cost; unusually large scores, counters, custom comparisons, and source buffering need their own accounting. No measured latency or memory savings are claimed by these asymptotic bounds.

### Select the mechanism from the required output

| Requirement | Suitable baseline | Main ordering maintained |
| --- | --- | --- |
| One largest or smallest value | `max` or `min` scan | One best value |
| Most or all records in order | Stable full sort | Complete order |
| A small fixed best subset from a stream | Bounded heap | Weakest retained candidate at root |
| Repeatedly extract the next smallest pending item | Min-heap priority queue | Next item at root |
| Merge already-sorted sources | One head per source in a heap | Next global source head |

The baseline choices answer different questions. A heap is not automatically faster for every small input, and selecting an insertion/extraction interface does not eliminate output-ordering costs. For tiny fixed `k`, even a short retained list may be adequate; deciding among close implementations needs a representative workload rather than an invented crossover number.

`heapq.nlargest` and `nsmallest` implement the common selection interfaces. The documented outputs correspond to sorting by the chosen key and slicing. For positive `k`, this makes them convenient when no custom admission policy beyond ranking is needed.

```python
def record_score(record):
    return record[0]


assert heapq.nlargest(3, scores) == largest_scores(scores, 3)
assert heapq.nsmallest(3, scores) == smallest_scores(scores, 3)
assert heapq.nlargest(3, records, key=record_score) == top_k_records(records, 3)
assert list(heapq.merge([1, 7], [2, 4], [3, 6])) == [1, 2, 3, 4, 6, 7]
```

CPython v3.13.11 uses a direct `max`/`min` path for selecting one item and can use sorting when the requested count covers a sized input. Those are inspected implementation choices, not a promise about a fixed internal strategy in every Python version. The custom functions here also state their own validation and no-consumption-at-zero contracts; equivalent returned values do not imply identical error or iterator-consumption behavior in every interface.

### Updating priorities and expanding the requirement change the problem

Once an item is in a heap, changing its rank does not automatically repair its position. Our record function captures an integer score in each tuple; later changing a field inside the payload does not update that captured rank. Replacing an entry directly at an arbitrary array position can likewise violate the heap invariant.

One straightforward update strategy finds the old entry, changes it, then rebuilds the heap, costing linear work in heap size. An indexed heap can maintain positions to support other update guarantees, but requires additional bookkeeping. Another common approach marks old versions inactive and inserts replacements, discarding inactive entries when they reach the root. This is **lazy deletion**, meaning removal is deferred rather than immediately locating and extracting the old entry. It can retain many inactive entries, so it does not inherit a strict `k`-entry storage bound without an appropriate cleanup policy.

Top-K here counts input occurrences. Distinct-document ranking needs an identity and version policy in addition to score order. Earliest arrival refers to this invocation's enumeration order; if upstream order changes between runs, tied selections can change even when the candidate set is the same. Returning every candidate tied at the cutoff can also produce more than `k` records: if all `n` scores tie, the result can contain all `n`. A fixed-size summary may have already discarded identities needed for that expanded requirement. Rereading input or retaining additional state is a trade-off to design explicitly.

In a hypothetical permission-aware retrieval stage, ranking must operate over the intended eligible candidates. If unauthorized high-scoring records occupy the retained slots and are filtered only after selection, lower-scoring eligible records may already have been discarded, leaving an incomplete allowed result. Eligibility must be established by trusted application rules; score order and a heap position supply no authorization. Scores from separate sources must also be comparable under the intended common ranking before their top-K results can be combined meaningfully.

The examples use integer scores so comparisons obey the required ordering. If adapting to floating-point input, define a policy for NaN, the not-a-number value discussed in 1.1.4, and for any score transformation used to make ties. A comparison rule that does not behave consistently can invalidate heap reasoning. Concurrent updates, durable task execution, and fairness among waiting jobs are separate guarantees from maintaining a heap in one function call.

## Complete runnable reference

The following block collects the five algorithm functions developed above. It is self-contained: copy it into `heaps_top_k.py` and run `python3 heaps_top_k.py` with assertions enabled. It includes the full-sort baseline, both numeric selection directions, stable record selection, and a lazy sorted-stream merge. The small generator demonstration and library comparisons above are explanatory examples, not dependencies of this block.

```python
import heapq


def largest_sorted(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    return sorted(scores, reverse=True)[:k]


def largest_scores(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for score in scores:
        if len(retained) < k:
            heapq.heappush(retained, score)
        elif score > retained[0]:
            heapq.heapreplace(retained, score)
    return sorted(retained, reverse=True)


def top_k_records(records, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for arrival, (score, payload) in enumerate(records):
        entry = (score, -arrival, payload)
        if len(retained) < k:
            heapq.heappush(retained, entry)
        elif entry > retained[0]:
            heapq.heapreplace(retained, entry)
    return [(score, payload) for score, _, payload in sorted(retained, reverse=True)]


def smallest_scores(scores, k):
    if k < 0:
        raise ValueError("k must be nonnegative")
    if k == 0:
        return []
    retained = []
    for score in scores:
        encoded = -score
        if len(retained) < k:
            heapq.heappush(retained, encoded)
        elif encoded > retained[0]:
            heapq.heapreplace(retained, encoded)
    return sorted(-encoded for encoded in retained)


def merge_sorted(streams):
    end = object()
    heads = []
    for source_number, stream in enumerate(streams):
        iterator = iter(stream)
        value = next(iterator, end)
        if value is not end:
            heads.append((value, source_number, iterator))
    heapq.heapify(heads)
    while heads:
        value, source_number, iterator = heads[0]
        yield value
        following = next(iterator, end)
        if following is end:
            heapq.heappop(heads)
        else:
            heapq.heapreplace(heads, (following, source_number, iterator))


scores = [4, 9, 1, 7, 9, 3]
assert largest_scores(iter(scores), 3) == largest_sorted(scores, 3) == [9, 9, 7]
assert smallest_scores(iter(scores), 3) == [1, 3, 4]
records = [(score, {"id": label})
           for score, label in zip(scores, ("a", "b", "c", "d", "e", "f"))]
records += [(9, {"id": "g"}), (9, {"id": "h"})]
ranked = top_k_records(iter(records), 3)
assert [payload["id"] for _, payload in ranked] == ["b", "e", "g"]
assert ranked[0][1] is records[1][1]
assert list(merge_sorted(([1, 7], [2, 4], [3, 6]))) == [1, 2, 3, 4, 6, 7]
assert largest_scores([], 3) == []
assert smallest_scores([], 3) == []
```

## Closing thought

A heap is useful when the next decision needs one boundary candidate or one source head. Choose that candidate's ordering deliberately, and make ties, retained state, and output order part of the contract you can explain.

## Appendix: exhaustive verification and iterator behavior

Run this optional appendix after the standalone reference. A **test oracle** computes the expected result through an independent method: full sorting for selection, a stable score-key sort for payload ties, and sorted concatenation for merging. The larger checks support the implementation; the retained-set and source-head arguments explain why it works beyond those finite cases.

Every score sequence through length seven over three values is checked for multiple `k` values, including zero and values exceeding input length. Every ordered collection of up to three small sorted streams is checked as well. In the library comparison, `*streams` unpacks a stream collection into the separate positional arguments accepted by `heapq.merge`.

```python
from itertools import combinations_with_replacement, count, product

score_sequences = 0
selection_cases = 0
for length in range(8):
    for values in product((-1, 0, 2), repeat=length):
        descending = sorted(values, reverse=True)
        ascending = sorted(values)
        records = [(score, {"position": index}) for index, score in enumerate(values)]
        stable = sorted(records, key=lambda record: record[0], reverse=True)
        for k in range(length + 3):
            assert largest_sorted(iter(values), k) == descending[:k]
            assert largest_scores(iter(values), k) == descending[:k]
            assert smallest_scores(iter(values), k) == ascending[:k]
            actual = top_k_records(iter(records), k)
            expected = stable[:k]
            assert actual == expected
            assert len(actual) == len(expected)
            assert all(a[1] is b[1] for a, b in zip(actual, expected))
            assert heapq.nlargest(k, records, key=lambda record: record[0]) == expected
            selection_cases += 1
        score_sequences += 1
assert score_sequences == 3280
assert selection_cases == 31164

small_streams = [
    values
    for length in range(4)
    for values in combinations_with_replacement((-1, 0, 2), length)
]
merge_cases = 0
for source_count in range(4):
    for streams in product(small_streams, repeat=source_count):
        expected = sorted(value for stream in streams for value in stream)
        readers = tuple(iter(stream) for stream in streams)
        assert list(merge_sorted(readers)) == expected
        assert list(heapq.merge(*streams)) == expected
        merge_cases += 1
assert merge_cases == 8421


class MustNotRead:
    def __iter__(self):
        raise AssertionError("zero or invalid k must not begin iteration")


for function in (largest_sorted, largest_scores, smallest_scores, top_k_records):
    assert function(MustNotRead(), 0) == []
    try:
        function(MustNotRead(), -1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative k must fail before iteration")


class OpaquePayload:
    def __lt__(self, other):
        raise AssertionError("payloads must never determine rank")

    def __gt__(self, other):
        raise AssertionError("payloads must never determine rank")


opaque = [(1, OpaquePayload()), (1, OpaquePayload()),
          (1, OpaquePayload()), (2, OpaquePayload())]
result = top_k_records(opaque, 2)
assert result[0][1] is opaque[3][1]
assert result[1][1] is opaque[0][1]

read_log = []


def tracked_source(values, source):
    for value in values:
        read_log.append((source, value))
        yield value


reader = merge_sorted((tracked_source([1, 4], 0),
                       tracked_source([2, 3], 1), tracked_source([], 2)))
assert read_log == []  # creating the generator did not start initialization
assert next(reader) == 1
assert read_log == [(0, 1), (1, 2)]
assert next(reader) == 2
assert read_log == [(0, 1), (1, 2), (0, 4)]
assert list(reader) == [3, 4]

# Explicitly consume only a finite prefix from two infinite sorted sources.
reader = merge_sorted((count(0, 2), count(1, 2)))
assert [next(reader) for _ in range(10)] == list(range(10))


def failing_source():
    yield 1
    raise RuntimeError("source failed after its first value")


reader = merge_sorted((failing_source(), [2]))
assert next(reader) == 1
try:
    next(reader)
except RuntimeError:
    pass
else:
    raise AssertionError("source failure must propagate after yielded output")

# Selecting from materialized inputs does not reorder or rewrite them.
values = [4, 9, 1, 7, 9, 3]
before = values[:]
assert largest_scores(values, 3) == [9, 9, 7]
assert smallest_scores(values, 3) == [1, 3, 4]
assert values == before
records = [(5, {"id": "a"}), (2, {"id": "b"}), (5, {"id": "c"})]
before = [(score, dict(payload)) for score, payload in records]
assert top_k_records(records, 2) == [records[0], records[2]]
assert records == before
```

The rank checks cover duplicates, negative values, missing input, oversized requests, and the identity of retained payloads. Merge checks cover empty sources, equal heads, exhausted sources, and one-pass readers. The read log distinguishes creating the generator from asking it for results and confirms that only the winning source advances between output decisions. Failure propagation is checked after a returned prefix; it is not evidence of rollback or resumable processing.

## Sources

- [Python 3.13: heapq — Heap Queue Algorithm](https://docs.python.org/3.13/library/heapq.html) — heap invariants, combined operations, selection and merge interfaces, and priority-queue update considerations. [CPython v3.13.11: Lib/heapq.py](https://github.com/python/cpython/blob/v3.13.11/Lib/heapq.py) supports the specific inspected selection shortcuts and source-head merge implementation choices.
- [MIT 6.006, Lecture 4: Heaps and Heap Sort](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/8ebfeb1c645b10b3709919603e7d51be_MIT6_006F11_lec04.pdf) — Fall 2011 notes supporting complete-tree structure, heap repair, and linear heap construction. Python's zero-based min-heap convention is the one used here.
- [Python 3.13: Sorting Techniques — Sort Stability and Complex Sorts](https://docs.python.org/3.13/howto/sorting.html#sort-stability-and-complex-sorts) — stable ordering of equal keys, including descending sorts, used by the payload-ranking baseline and oracle.
- [Python 3.13 Tutorial: Generators](https://docs.python.org/3.13/tutorial/classes.html#generators) — `yield`, paused local state, and incremental iteration underlying the merge implementation.

Verification evidence: all nine guided Python blocks passed in order on CPython 3.13.11 with assertions enabled. The complete reference passed independently in a fresh namespace, followed by the appendix: 3,280 score sequences covering 31,164 selection cases, and 8,421 ordered sorted-stream collections. Checks also verified stable ties, payload identity, rejection of negative `k`, no iteration at zero, opaque payload comparisons, lazy source reads, a finite prefix from infinite sorted sources, propagated source errors, and unchanged materialized inputs. Source documents, relative links, roadmap ID, and ASCII diagram widths were checked. The README link was added without changing anchors or study checkbox states. No timing, memory, concurrency, or production-ranking benchmark is claimed; no unresolved factual verification gap was identified within the stated assumptions.

Verified on: 2026-12-08
