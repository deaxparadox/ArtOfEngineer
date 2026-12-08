<a id="topic-1-2-7"></a>

# 1.2.7 Binary search, including search on answer

A history endpoint stores events in timestamp order. A request asks where events at or after time `7` begin. A scan works, but repeating it for every request wastes the ordering already present. Returning any matching event is also insufficient: several events can share time `7`, and the caller needs the first one.

Later, a batch worker asks a different-looking question: what is the smallest capacity that can process its ordered jobs within two batches? There is no stored array of answers to search. Yet both problems can be solved by locating a boundary between candidates that fail a condition and candidates that satisfy it. We will derive that connection rather than memorize two templates.

**Scope:** only [study unit 1.2.7](README.md#topic-1-2-7). Prerequisites are [1.1.1 Complexity and cost models](QA-1.1-foundations.md#topic-1-1-1), [1.1.5 Sorting and slicing](QA-1.1-foundations.md#topic-1-1-5), and [1.2.1 Sequence boundaries](QA-1.2.1-arrays-and-strings.md#topic-1-2-1). Basic Python functions, loops, and indexed sequences are assumed; the small local packing rule needed later is proved here. All service and batching scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks build on preceding blocks; run them in order with assertions enabled. The **Complete runnable reference** later is self-contained, and its optional verification appendix follows. Array searches require a stable list or tuple of integers sorted in nondecreasing order, so equal neighbors are allowed. They do not validate sortedness on every query. Numeric ranges, targets, capacities, and batch counts are integers. Complexity initially assumes bounded-cost indexing, comparisons, and integer arithmetic, with larger-integer qualifications explained later.

## Start with the answer a simple scan would produce

Use timestamps `[4, 7, 7, 7, 12, 20]` and target `7`. The expected result is position `1`, the first value at least `7`. If the target is `10`, the result is position `4`, where `12` begins. If the target is `30`, no element qualifies; return `6`, the length of the sequence, as an end position.

A straightforward scan states that contract directly. `enumerate` supplies each position with its value, and the first qualifying value ends the search.

```python
def first_at_least(values, target):
    for index, value in enumerate(values):
        if value >= target:
            return index
    return len(values)


timestamps = [4, 7, 7, 7, 12, 20]
assert first_at_least(timestamps, 7) == 1
assert first_at_least(timestamps, 10) == 4
assert first_at_least(timestamps, 30) == 6
assert first_at_least([], 7) == 0
```

This takes `O(n)` time in the worst case for `n` timestamps and constant auxiliary space. It is a useful baseline and an independent specification for testing a faster method. The improvement must return the same boundary, including with duplicates, absent targets, and empty input.

Sorted order tells us more than the scan uses. Once a value is at least `7`, every later value is too. Before the first such value, all values are smaller. We can classify whole regions after inspecting one position in the middle.

## Halve the unclassified region without losing its boundary

Maintain two positions, `low` and `high`. Positions before `low` are known too small. Valid positions at or after `high` are known to qualify. Between them is the half-open region `[low, high)`, including `low` but excluding `high`, whose elements have not yet been classified completely. Initially `low = 0` and `high = len(values)`, so both known regions are empty.

```text
known too small | unclassified [low, high) | known qualify
0               low                      high           n
```

`high` is a boundary and may equal the sequence length. It is not necessarily an index we can read. The answer can be exactly `high`, even when there is no unclassified element left. Distinguishing element positions from possible boundary positions is what makes the empty and no-match cases manageable.

For the six timestamps and target `7`, choose middle position `3`. Its value is `7`. Position `3` qualifies, and everything after it qualifies too. The first qualifying position might be earlier, but it cannot be later than `3`, so set `high = 3`.

The remaining unclassified elements are at positions `0`, `1`, and `2`. Their middle is position `1`, also holding `7`, so set `high = 1`. Only position `0` remains; its value `4` is too small. Everything through that position is too small, so set `low = 1`. The boundaries meet at the expected answer.

```text
low  high  middle  value  decision
 0     6      3       7   high = 3
 0     3      1       7   high = 1
 0     1      0       4   low = 1
 1     1                 stop; return 1
```

Two decisions produce the improvement. When `values[middle] < target`, exclude that position as well as the earlier region: `low = middle + 1`. Otherwise, keep the qualifying middle as a possible answer boundary: `high = middle`. Equality does not end the search, because an earlier duplicate may exist.

Here are those decisions as a partial Python fragment, not a standalone function:

```text
if values[middle] < target:
    low = middle + 1
else:
    high = middle
```

Choose the middle by adding half the remaining width to `low`. Integer `// 2` rounds the nonnegative width down. While `low < high`, this produces `low <= middle < high`, so reading that index is safe. Now assemble initialization, the loop, and the return value:

```python
def lower_bound(values, target):
    low, high = 0, len(values)
    while low < high:
        middle = low + (high - low) // 2
        if values[middle] < target:
            low = middle + 1
        else:
            high = middle
    return low


assert lower_bound(timestamps, 7) == 1
assert lower_bound(timestamps, 10) == 4
assert lower_bound(timestamps, 30) == 6
assert lower_bound(timestamps, 1) == 0
assert lower_bound([7, 7, 7], 7) == 0
assert lower_bound([], 7) == 0
```

The returned position is called a **lower bound**: the first position whose value is not smaller than the target, or the end if none exists. It is also where a target could be inserted before its existing equal values while preserving order.

### Check the update before memorizing it

Suppose the too-small branch used `low = middle` instead. On `[4]` with target `7`, the state is `low=0`, `high=1`, `middle=0`. The update leaves `low=0`; nothing changes, so the loop never terminates. The `+1` discards a tested failing position and guarantees progress.

Now suppose the qualifying branch used `high = middle - 1`. On `[4, 7]` with target `7`, the first middle is position `1`, which is the correct answer. That update sets `high=0` and incorrectly returns position `0`. A boundary convention and its updates must be designed together; an update from a different convention is not interchangeable.

**Small exercise.** Trace target `10` through the six timestamps without running the code. The states are `(low, high, middle) = (0, 6, 3)`, then `(4, 6, 5)`, then `(4, 5, 4)`. Values `7`, `20`, and `12` leave the boundaries at `(4, 4)`. The returned boundary is correct even though no timestamp equals `10`.

### The trace explains the invariant and termination

The maintained condition, or **loop invariant**, is now a precise version of the regions already followed: `0 <= low <= high <= n`; every valid position before `low` is too small; every valid position at or after `high` qualifies. The actual first qualifying boundary lies somewhere from `low` through `high`, including either endpoint. We are not claiming it must lie inside the half-open region of unclassified elements.

Sorted order justifies each extension of a known region. A too-small middle makes every earlier value too small; a qualifying middle makes every later value qualify. On termination `low == high`, so only one possible answer boundary remains. If it is `n`, the known-too-small region covers every element and no element is read at position `n`.

The nonnegative integer width `high - low` strictly decreases at every step, so the loop terminates. Its new width is at most half its old width, rounded down. The number of probes is logarithmic in the input length, with zero element probes for empty input. Including constant call overhead, time is `O(1 + log(n+1))` and auxiliary space is `O(1)`. Using `n+1` keeps the logarithm defined at zero; empty input still requires constant overhead.

## Exact membership and duplicate ranges need different boundaries

A lower-bound result is not proof that the target exists. For target `10`, position `4` contains `12`. To return the first exact match, check both that the boundary is a valid element position and that its value equals the target. The range guard comes first so that returning `len(values)` cannot cause an invalid index read.

```python
def index_of(values, target):
    index = lower_bound(values, target)
    if index < len(values) and values[index] == target:
        return index
    return None


assert index_of(timestamps, 7) == 1
assert index_of(timestamps, 10) is None
assert index_of(timestamps, 30) is None
assert index_of([], 7) is None
```

To find the end of an equal-value run, search for the first value **strictly greater** than the target. This is the **upper bound**. For target `7`, positions `1`, `2`, and `3` are equal; position `4` is the first greater value. The qualifying condition has changed from `value >= target` to `value > target`, so values equal to the target must now be discarded with the too-small side.

```text
upper-bound trace for target 7:
low  high  middle  value  decision
 0     6      3       7   low = 4
 4     6      5      20   high = 5
 4     5      4      12   high = 4
 4     4                 stop; return 4
```

That changes one comparison in the implementation, not the interval convention:

```python
def upper_bound(values, target):
    low, high = 0, len(values)
    while low < high:
        middle = low + (high - low) // 2
        if values[middle] <= target:
            low = middle + 1
        else:
            high = middle
    return low


def count_equal(values, target):
    return upper_bound(values, target) - lower_bound(values, target)


assert upper_bound(timestamps, 7) == 4
assert count_equal(timestamps, 7) == 3
assert count_equal(timestamps, 10) == 0
assert count_equal([], 7) == 0
```

The equal range is `[lower_bound, upper_bound)`, so its length is their difference. If the value is absent, both boundaries coincide. These operations take `O(log(n+1))` time; counting a run does not require scanning or copying its members.

The same boundaries answer nearby questions, with guards for missing elements:

| Required position | Candidate | Valid-element check |
| --- | --- | --- |
| First value at least `target` | `lower_bound` | Position is below `n` |
| First value greater than `target` | `upper_bound` | Position is below `n` |
| Last value smaller than `target` | `lower_bound - 1` | Position is at least zero |
| Last value at most `target` | `upper_bound - 1` | Position is at least zero |

A negative predecessor position means absence; reading it as a Python negative index would incorrectly select an element from the end. For a timestamp interval `[7, 12)`, both boundaries are lower bounds: the start of timestamps at least `7` is `1`, and the start of timestamps at least `12` is `4`. Positions `[1, 4)` contain exactly the three `7` events. Materializing that slice adds time and storage proportional to the number of returned records; boundary discovery alone does not pay that output cost.

## Search a yes/no condition rather than a stored value

Look at the lower-bound example as answers to a question at each position: “Is this value at least `7`?” The responses are `False, True, True, True, True, True`. The boundary exists because a true answer never becomes false farther right.

A **predicate** is a function returning a yes/no result. A predicate is **monotone in the required direction** here when its results have one false-to-true transition, allowing either side to be empty. It is not enough that the values are numeric or that the function sometimes succeeds. The decision must remain true for every later candidate in the searched integer range.

The search loop only needs that condition and the range of candidate integers. Replace the value comparison with a call to the predicate while preserving the interval convention. The half-open candidate domain is `[low, high)`; if all candidates fail, return the original `high` as an end sentinel. A **sentinel** is a deliberately reserved result marking a special case, here “no true candidate within the domain.” The predicate is never evaluated at that excluded endpoint.

```python
def first_true(low, high, predicate):
    if low > high:
        raise ValueError("lower endpoint must not exceed upper endpoint")
    while low < high:
        middle = low + (high - low) // 2
        if predicate(middle):
            high = middle
        else:
            low = middle + 1
    return low


def at_least_five(candidate):
    return candidate >= 5


assert first_true(0, 10, at_least_five) == 5
assert first_true(0, 4, at_least_five) == 4  # no true candidate in [0, 4)
assert first_true(7, 7, at_least_five) == 7  # empty domain; no predicate call
```

`predicate(middle)` calls the supplied function on the current candidate. No array is required. The helper checks endpoint order, but it does not establish monotonicity: detecting an arbitrary hidden violation can require inspecting every candidate. A predicate that changes its answer during the search also violates the contract.

**Small check.** If every candidate is true, repeated moves of `high` return the initial `low`. If every candidate is false, repeated moves of `low` return the excluded upper endpoint. Those are ordinary cases under this contract, not reasons to add equality-return branches that change the requested boundary.

## Search on answer: choose the smallest sufficient batch capacity

A hypothetical document worker receives job sizes `[7, 2, 5, 10, 8]`. Jobs must keep their original order, no job may be split, and each batch must be a contiguous segment. Sizes are nonnegative integers, and a batch's total size must not exceed its capacity. The workload stays unchanged throughout the search. We may use **at most** two batches. Find the minimum integer capacity.

Trying capacities one by one is an obvious workable approach once we can answer, “Does this capacity suffice?” Before optimizing that outer search, construct the yes/no test correctly.

### First evaluate a single capacity

For capacity `18`, start the first batch with size `7`. Adding `2` gives load `9`; adding `5` gives `14`. Adding the next job, `10`, would give `24`, so finish that batch and start another with load `10`. The last size `8` brings the second load to `18`. The packing `[7, 2, 5] | [10, 8]` uses two batches and is feasible.

For capacity `17`, the first batch still ends at load `14`. The second takes `10`, but cannot also take `8`, so a third batch is required. Merely observing that total size `32` fits under two times `17` does not prove that the ordering and indivisible jobs permit two batches.

```text
capacity 18:
job size    7   2   5    10   8
batch       1   1   1     2   2
load        7   9  14    10  18

capacity 17:
job size    7   2   5    10   8
batch       1   1   1     2   3
load        7   9  14    10   8
```

Maintain `used`, the number of nonempty batches started, and `load`, the current batch's total. If the next job would overflow, start a new batch and reset its load before adding that job. A job larger than the capacity cannot be split, so no packing is possible; return `None` for that case.

```python
def batches_needed(sizes, capacity):
    if capacity < 0:
        raise ValueError("capacity must be nonnegative")
    if not sizes:
        return 0
    used, load = 1, 0
    for size in sizes:
        if size > capacity:
            return None
        if load + size > capacity:
            used += 1
            load = 0
        load += size
    return used


sizes = [7, 2, 5, 10, 8]
assert batches_needed(sizes, 18) == 2
assert batches_needed(sizes, 17) == 3
assert batches_needed(sizes, 9) is None
assert batches_needed([0, 0], 0) == 1
assert batches_needed([], 0) == 0
```

This helper assumes its job sizes are already known nonnegative; the outer API will check that once. A nonempty all-zero input still starts one batch, while empty input needs zero batches. These conventions make “at most the allowed batch count” precise.

We have used a **greedy choice**: take the longest capacity-fitting prefix for the current batch before opening the next one. A greedy choice makes a locally attractive decision; that label alone is not a correctness argument. Why can ending a batch earlier not lead to fewer batches overall here?

After the first batch, this packing has processed at least as many jobs as any other valid first batch. Assume the same is true after some number of batches. If our packing has already passed the next boundary of an alternative packing, it is still ahead. Otherwise, the jobs needed to reach that boundary form a suffix of the alternative's next batch. Because sizes are nonnegative, that suffix fits whenever the alternative's whole batch fits. Our next longest-fitting batch can therefore reach at least that boundary too.

Repeating this comparison shows that after the same number of batches, the longest-prefix packing is never behind any feasible alternative. If an alternative finishes within the allowed count, this packing does too. Thus `batches_needed` returns the minimum count under these constraints, not merely a count from one arbitrary attempt. Negative sizes, reordering, splitting, or extra placement restrictions would require re-examining that argument.

### Then prove there is a searchable capacity boundary

If capacity `18` permits a packing, capacity `19` permits that same packing: every batch load remains within the larger limit. This is independent of which valid packing was chosen. Feasibility therefore cannot change from true back to false as capacity increases. Because the helper computes the minimum batch count correctly, comparing its result with the allowed count is an exact monotone predicate for this model.

The possible capacities need bounds. The largest job, `10`, is a lower bound because jobs cannot be split. The total size, `32`, is a feasible upper candidate because every job fits together in one batch. To preserve our half-open convention, search integer capacities `[10, 33)`: it includes candidate `32` and excludes endpoint `33`.

We are now searching candidate **answers**, not positions inside an existing array. The predicate performs a packing scan to decide whether one candidate belongs on the false or true side.

```text
low  high  candidate  batches needed  decision
10    33      21             2         high = 21
10    21      15             3         low = 16
16    21      18             2         high = 18
16    18      17             3         low = 18
18    18                              return 18
```

The endpoint sentinel cannot become the returned “no answer” case here because candidate `32` is known feasible. The search must find a true candidate no later than that value.

The public function validates the sign constraints, handles an empty workload before calling `max`, then defines the predicate using the supplied workload and batch limit. Its nested `feasible` function can read those outer values without copying the job list.

```python
def minimum_capacity(sizes, max_batches):
    if max_batches <= 0:
        raise ValueError("max_batches must be positive")
    if any(size < 0 for size in sizes):
        raise ValueError("job sizes must be nonnegative")
    if not sizes:
        return 0

    def feasible(capacity):
        needed = batches_needed(sizes, capacity)
        return needed is not None and needed <= max_batches

    return first_true(max(sizes), sum(sizes) + 1, feasible)


assert minimum_capacity(sizes, 2) == 18
assert minimum_capacity(sizes, 1) == 32
assert minimum_capacity(sizes, 10) == 10
assert minimum_capacity([0, 0], 2) == 0
assert minimum_capacity([], 1) == 0
for invalid_sizes, limit in (([1, -1], 2), ([1], 0), ([], 0)):
    try:
        minimum_capacity(invalid_sizes, limit)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid signs or batch limit must be rejected")
```

Both packing functions require a reusable sequence, not a one-shot iterator: validation, bounds, and candidate scans revisit it. They assume the documented integer types; the explicit checks validate signs and the positive limit, not arbitrary input schemas. Empty input returns capacity zero, but the public API still requires a positive batch limit. Allowing more batches than jobs is harmless because the requirement is “at most,” not “exactly this many nonempty batches.”

The feasibility scan takes `O(n)` time and `O(1)` auxiliary space for `n` jobs. Let `S` be their total size, `M` the largest size, and `W = S - M + 1` the number of candidate capacities for nonempty input. Validation and bound construction take `O(n)` work. With `O(log(W+1))` candidate probes, overall time is `O(n * (1 + log(W+1)))` under the bounded-cost arithmetic model, with `O(1)` auxiliary space. The logarithm concerns the numeric answer range, not the number of jobs; these are different quantities.

## Try it yourself: change the requirement before changing the search

Jobs now have sizes `[8, 8, 2, 2]` with at most two batches. First find the smallest capacity when order must be preserved. Then permit reordering and find a smaller feasible capacity. Does monotonicity survive? Can the original `batches_needed` still be used unchanged as an exact test for the new problem?

Before reading the answer, trace candidate capacity `10`. Write the actual batch boundaries rather than reasoning only from the total size.

### Solution and explanation

In the original order, capacity `10` produces `[8] | [8, 2] | [2]`, requiring three batches. Capacity `12` permits `[8] | [8, 2, 2]`. Smaller capacities cannot fit both initial `8` jobs in the first batch, and if only the first `8` is taken, the remaining jobs total `12`. The ordered optimum is therefore `12`.

With reordering, `[8, 2] | [8, 2]` fits capacity `10`. The total size is `20`, so two batches cannot have capacity below `10`; this is the reordered optimum. Feasibility is still monotone because increasing capacity preserves any valid packing, but the old order-preserving helper can now falsely reject a feasible reordered packing. Binary search cannot correct an inaccurate predicate.

```python
assert minimum_capacity([8, 8, 2, 2], 2) == 12
assert batches_needed([8, 8, 2, 2], 10) == 3
assert batches_needed([8, 2, 8, 2], 10) == 2
```

A smaller safe improvement keeps the original model and merely tightens the lower bound. At least one batch must carry the average load, rounded up, so `max(M, (S + max_batches - 1) // max_batches)` is also a valid lower bound. The integer expression computes that ceiling without floating-point division. It can reduce probes but does not change the feasibility proof or the capacity API's meaning.

## Deeper: library contracts, arithmetic, and operating costs

### Use bisect when the requirement is a standard boundary query

Python's `bisect_left` and `bisect_right` provide the lower and upper insertion boundaries taught above. They locate positions; they do not return a membership boolean. `bisect` also supports a key function for sorted records. The function extracts comparison keys from stored records, while the target is already supplied in that key's domain.

```python
from bisect import bisect_left, bisect_right


def timestamp_of(record):
    return record["timestamp"]


records = [{"timestamp": value, "position": index}
           for index, value in enumerate(timestamps)]
assert bisect_left(timestamps, 7) == lower_bound(timestamps, 7)
assert bisect_right(timestamps, 7) == upper_bound(timestamps, 7)
assert bisect_left(records, 7, key=timestamp_of) == 1
assert bisect_right(records, 7, key=timestamp_of) == 4
```

The key function is applied to each probed record, not to the numeric target `7`. Passing a whole record as the target does not ask `bisect_left` to extract its key for you. Expensive key extraction also contributes to probe cost; repeated queries may benefit from precomputed keys, with the responsibility to keep those keys consistent with the records.

Finding an insertion position is logarithmic on an indexed sequence, but inserting into a Python list can still move `O(n)` references. `insort` includes that insertion cost. Sorting initially also costs work: do not describe an unsorted one-off query as logarithmic while silently sorting it first. If every search validates sortedness by scanning all `n` items, that validation makes the whole call linear. Validate or establish ordering at an appropriate boundary when many searches share the same stable data.

### A mathematically correct midpoint still depends on arithmetic behavior

Joshua Bloch's June 2, 2006 Google Research article reports a midpoint-overflow bug in Java binary-search code he had written for the JDK. Adding two valid positive indices could exceed the fixed-width integer range and produce a negative midpoint. The algorithm's intended interval reasoning no longer matched the executed arithmetic. This is a documented implementation failure, not a measured result from our Python examples.

Python integers have unlimited precision rather than wrapping at a fixed 32-bit or 64-bit boundary. Our `low + (high - low) // 2` expression also makes the shrinking width explicit. When translating to fixed-width arithmetic, verify the expression against the chosen types and bounds rather than assuming one spelling is safe for every signed range.

Unlimited precision does not make arbitrary-size arithmetic constant time or unlimited-memory. A wide integer answer range requires more probes, and operations on large integers can cost more as their representation grows. The simple cost model in 1.1.1 separates those representation costs from the search mechanism; include them when magnitudes matter.

### Predicates need stability, not just plausible results

For `W` integer candidates and a predicate costing at most `C` per call, the search contributes `O(1 + C * log(W+1))` work under bounded-cost endpoint arithmetic. Constructing data for that predicate, reading a database, or invoking an external service is additional work that may dominate the logarithmic control loop.

A fixed workload and exact integer packing test provide stable answers in this lesson. Probing a live service at different capacities while its traffic, caches, or dependencies change does not automatically define one monotone function. A measurement-based search needs an experimental protocol and a suitable decision rule; a single favorable observation is not a proof that every larger candidate will meet the same requirement.

The same stability requirement applies to an indexed sequence. Concurrent insertions can move positions between probes and invalidate the known regions. The standard `bisect` interface does not provide thread safety for such shared operations; synchronization or an appropriate snapshot must cover the query's assumptions. An ordering query also supplies no authorization, durable processing, or protection against oversized workloads by itself.

## Complete runnable reference

The following block collects the eight algorithm functions already developed, including the linear baseline. It has no dependencies on earlier blocks or third-party packages. Copy it into `binary_search.py` and run `python3 binary_search.py` with assertions enabled. The separate `bisect` example above demonstrates the library alternative.

```python
def first_at_least(values, target):
    for index, value in enumerate(values):
        if value >= target:
            return index
    return len(values)


def lower_bound(values, target):
    low, high = 0, len(values)
    while low < high:
        middle = low + (high - low) // 2
        if values[middle] < target:
            low = middle + 1
        else:
            high = middle
    return low


def index_of(values, target):
    index = lower_bound(values, target)
    if index < len(values) and values[index] == target:
        return index
    return None


def upper_bound(values, target):
    low, high = 0, len(values)
    while low < high:
        middle = low + (high - low) // 2
        if values[middle] <= target:
            low = middle + 1
        else:
            high = middle
    return low


def count_equal(values, target):
    return upper_bound(values, target) - lower_bound(values, target)


def first_true(low, high, predicate):
    if low > high:
        raise ValueError("lower endpoint must not exceed upper endpoint")
    while low < high:
        middle = low + (high - low) // 2
        if predicate(middle):
            high = middle
        else:
            low = middle + 1
    return low


def batches_needed(sizes, capacity):
    if capacity < 0:
        raise ValueError("capacity must be nonnegative")
    if not sizes:
        return 0
    used, load = 1, 0
    for size in sizes:
        if size > capacity:
            return None
        if load + size > capacity:
            used += 1
            load = 0
        load += size
    return used


def minimum_capacity(sizes, max_batches):
    if max_batches <= 0:
        raise ValueError("max_batches must be positive")
    if any(size < 0 for size in sizes):
        raise ValueError("job sizes must be nonnegative")
    if not sizes:
        return 0

    def feasible(capacity):
        needed = batches_needed(sizes, capacity)
        return needed is not None and needed <= max_batches

    return first_true(max(sizes), sum(sizes) + 1, feasible)


timestamps = [4, 7, 7, 7, 12, 20]
assert first_at_least(timestamps, 7) == lower_bound(timestamps, 7) == 1
assert upper_bound(timestamps, 7) == 4
assert count_equal(timestamps, 7) == 3
assert index_of(timestamps, 10) is None
assert lower_bound([], 7) == upper_bound([], 7) == 0
jobs = [7, 2, 5, 10, 8]
assert batches_needed(jobs, 17) == 3
assert batches_needed(jobs, 18) == 2
assert minimum_capacity(jobs, 2) == 18
assert minimum_capacity(jobs, 1) == 32
assert minimum_capacity([], 1) == 0
```

## Closing thought

The essential decision is what a probe allows you to rule out. A well-defined boundary and a trustworthy predicate make the short search loop follow from that reasoning.

## Appendix: exhaustive verification and boundary checks

This optional appendix runs after the standalone reference. Its purpose is to check implementation details beyond the guided traces. A **test oracle** computes expected answers using another method: linear boundary counts and standard-library bisection for array searches, and enumeration of every contiguous partition for packing. The partition oracle does not make the longest-prefix choice it is testing.

For the generic helper, every possible false-to-true transition is tried across small integer domains, including all-false, all-true, and empty domains. Recorded probe positions check that no excluded endpoint is evaluated and that halving keeps the number of predicate calls within the input width's bit length. These are operation-count checks, not timing benchmarks.

```python
from bisect import bisect_left, bisect_right
from itertools import combinations_with_replacement, product

boundary_cases = 0
for length in range(9):
    for values in combinations_with_replacement((-2, 0, 1, 4), length):
        for target in range(-3, 7):
            lower = lower_bound(values, target)
            upper = upper_bound(values, target)
            assert lower == first_at_least(values, target) == bisect_left(values, target)
            assert upper == bisect_right(values, target)
            assert lower == sum(value < target for value in values)
            assert upper == sum(value <= target for value in values)
            assert count_equal(values, target) == values.count(target)
            expected_index = values.index(target) if target in values else None
            assert index_of(values, target) == expected_index
            boundary_cases += 1
assert boundary_cases == 4950

predicate_cases = 0
for width in range(65):
    low, high = -7, -7 + width
    for offset in range(width + 1):
        threshold = low + offset
        probes = []

        def predicate(candidate):
            assert low <= candidate < high
            probes.append(candidate)
            return candidate >= threshold

        assert first_true(low, high, predicate) == threshold
        assert len(probes) <= width.bit_length()
        assert len(set(probes)) == len(probes)
        predicate_cases += 1
assert predicate_cases == 2145


def all_partition_loads(sizes):
    if not sizes:
        return [()]
    partitions = []
    for cuts in product((False, True), repeat=len(sizes) - 1):
        loads = [sizes[0]]
        for size, cut in zip(sizes[1:], cuts):
            if cut:
                loads.append(size)
            else:
                loads[-1] += size
        partitions.append(tuple(loads))
    return partitions


workload_cases = 0
capacity_cases = 0
optimization_cases = 0
for length in range(7):
    for sizes in product((0, 1, 3), repeat=length):
        partitions = all_partition_loads(sizes)
        for capacity in range(sum(sizes) + 2):
            expected = min(
                (len(loads) for loads in partitions
                 if all(load <= capacity for load in loads)),
                default=None,
            )
            assert batches_needed(sizes, capacity) == expected
            capacity_cases += 1
        for limit in range(1, length + 3):
            expected = min(
                max(loads, default=0)
                for loads in partitions if len(loads) <= limit
            )
            answer = minimum_capacity(sizes, limit)
            assert answer == expected
            assert batches_needed(sizes, answer) <= limit
            if answer > 0:
                previous = batches_needed(sizes, answer - 1)
                assert previous is None or previous > limit
            optimization_cases += 1
        workload_cases += 1
assert workload_cases == 1093


def must_not_run(candidate):
    raise AssertionError("empty or invalid domain must not evaluate the predicate")


assert first_true(4, 4, must_not_run) == 4
try:
    first_true(5, 4, must_not_run)
except ValueError:
    pass
else:
    raise AssertionError("reversed endpoints must fail")
for sizes, limit in (([-1], 1), ([1, -1], 2), ([1], 0), ([], -1)):
    try:
        minimum_capacity(sizes, limit)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid workload or limit must fail")
try:
    batches_needed([1], -1)
except ValueError:
    pass
else:
    raise AssertionError("negative capacity must fail")

# Large integers check arithmetic correctness, not fixed-cost arithmetic.
base = 10**40


def large_enough(candidate):
    return candidate >= base + 17


assert first_true(base, base + 100, large_enough) == base + 17
assert lower_bound([base, base + 1], base + 1) == 1
assert minimum_capacity([base, base], 1) == 2 * base

# Query and optimization functions must not reorder or alter their inputs.
values = [4, 7, 7, 7, 12, 20]
before = values[:]
assert count_equal(values, 7) == 3
assert values == before
sizes = [7, 2, 5, 10, 8]
before = sizes[:]
assert minimum_capacity(sizes, 2) == 18
assert sizes == before
```

Boundary cases cover duplicates, absent targets, and both end positions. The partition checks include empty workloads, zero-sized jobs, insufficient capacities, a single batch, and more allowed batches than jobs. They check that the returned capacity works and its immediate predecessor fails whenever a smaller nonnegative capacity exists. The proofs establish the general mechanism; these finite checks verify its implementation under the stated integer and ordering assumptions.

## Sources

- [Python 3.13: bisect — Array Bisection Algorithm](https://docs.python.org/3.13/library/bisect.html) — left/right boundary contracts, exact-membership checks, key-function behavior, list-insertion costs, and shared-sequence thread-safety limits.
- [Cornell CS 2112: Loop Invariants](https://www.cs.cornell.edu/courses/cs2112/2019fa/lectures/loopinv/) — Fall 2019 teaching material on invariant initialization, preservation, postconditions, and a strictly decreasing termination measure. This lesson derives its own half-open boundary contract, including absent targets.
- [Google Research: Extra, Extra — Read All About It: Nearly All Binary Searches and Mergesorts Are Broken](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) — Joshua Bloch, June 2, 2006; first-party account of the Java midpoint-overflow defect and why executed arithmetic must match algorithmic assumptions.
- [Python 3.13: Built-in Types — Numeric Types](https://docs.python.org/3.13/library/stdtypes.html#numeric-types-int-float-complex) — unlimited-precision integers and integer arithmetic semantics underlying the Python examples.

Verification evidence: all nine guided Python blocks passed in order on CPython 3.13.11 with assertions enabled. The complete reference passed independently in a fresh namespace, followed by the appendix: 4,950 sorted boundary cases, 2,145 monotone-domain cases, and 1,093 workloads checked by exhaustive contiguous partitions, covering 10,206 packing-capacity checks and 8,201 minimum-capacity queries. Checks also covered invalid endpoints and signs, end sentinels, predicate probe bounds, unchanged inputs, and large-integer correctness. Source documents, relative links, roadmap ID, and ASCII diagram widths were checked. The README link was added without changing anchors or study checkbox states. No timing, memory, concurrency, or production-capacity benchmark is claimed; no unresolved factual verification gap was identified within the stated assumptions.

Verified on: 2026-12-08
