<a id="topic-1-2-11"></a>

# 1.2.11 Greedy: intervals and scheduling

A test laboratory receives six requests for one machine. Accepting the first request to arrive seems fair, but that request occupies almost the entire morning. Several shorter requests could have run instead. Must the planner compare every possible subset, or can it commit to a request without regretting that decision later?

A related planner must accept every request and decide how many machines to provision. Another merely needs a combined list of occupied time windows. All three planners receive intervals, yet the questions they answer differ. Choosing the right local rule begins with stating which result is supposed to be optimal.

**Scope:** only [study unit 1.2.11](README.md#topic-1-2-11): interval merging, maximum-count compatible selection, minimum-resource interval assignment, and the reasoning that makes their local choices safe. Prerequisites are [1.1.5 Sorting](QA-1.1-foundations.md#topic-1-1-5), [1.2.8 Heaps](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8), and [1.2.10 Dynamic programming](QA-1.2.10-intro-dynamic-programming.md#topic-1-2-10). The laboratory and backend examples are hypothetical. No real company practices or measured performance results are asserted.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled. Partial sketches use `text` fences; the later complete reference runs independently. Input is a finite iterable of integer `(start, finish)` pairs with strictly positive duration. Negative time coordinates are allowed. We reject reversed and zero-length intervals and otherwise assume the stated types. The functions snapshot the input and preserve each occurrence's original index. Inputs are not concurrently mutated. Complexity counts assume bounded-cost integer comparisons.

## 1.2.11.1 Establish the boundary before choosing the algorithm

Represent a booking as a **half-open interval** `[start, finish)`: the start belongs to the booking, while the finish does not. Booking `[1,3)` occupies times from one up to, but not including, three. A booking starting at three can therefore reuse the same machine immediately.

For two positive-duration intervals, they overlap exactly when each starts before the other finishes: `a_start < b_finish` and `b_start < a_finish`. In a time-ordered sequence, a new booking is compatible with the previous booking when `new_start >= previous_finish`. Equality is deliberate.

```text
booking B: [1,3)
booking C:     [3,5)
               ^
          reuse at time 3
```

The diagram places the handoff at three. There is no instant at which both bookings own the resource. This convention avoids an artificial conflict at every adjacent endpoint. Closed intervals, where both endpoints belong to a booking, require different comparisons. A system requiring cleanup time also needs a different effective finish; we will examine that variation later.

Here is our shared input, with letters as reading aids and integer indices as the API's identities:

| Index | Booking | Start | Finish |
| --- | --- | --- | --- |
| 0 | A | 0 | 6 |
| 1 | B | 1 | 3 |
| 2 | C | 3 | 5 |
| 3 | D | 5 | 7 |
| 4 | E | 6 | 8 |
| 5 | F | 8 | 9 |

A single machine can serve `B, C, D, F`, so at least four bookings are achievable. Accepting the earliest-starting booking `A` instead leaves room for `E, F`, yielding only three. The locally appealing rule “start first” has already failed the maximum-count objective.

Before writing the actual planners, give them the same validated representation. Each row becomes `(start, finish, original_index)`, so sorting does not erase the caller's identities. Repeated equal intervals remain different requests.

```python
def checked_intervals(intervals):
    rows = []
    for index, (start, finish) in enumerate(intervals):
        if finish <= start:
            raise ValueError('each interval must have start < finish')
        rows.append((start, finish, index))
    return rows

bookings = [(0, 6), (1, 3), (3, 5), (5, 7), (6, 8), (8, 9)]
assert checked_intervals([(-2, 0)]) == [(-2, 0, 0)]
assert checked_intervals([]) == []
```

`enumerate` attaches each input position before any reordering. The new rows contain only integers, so later algorithms can replace or reorder their own containers without mutating the caller's pairs. A malformed pair will fail unpacking rather than being silently normalized. Our explicit duration check intentionally excludes instantaneous events: if those matter, define their occupancy semantics before adapting the algorithms.

**Try it:** may `[2,5)` and `[5,8)` share a machine? What if one unit of cleanup is required after the first booking?

**Answer:** yes under the current model. With cleanup, the first booking blocks the machine until six, so the second must start at six or later. An endpoint convention and a turnaround requirement are separate decisions.

## 1.2.11.2 Merging coverage keeps the farthest reachable finish

Suppose a monitoring service receives occupied windows `[(1,4), (2,3), (4,6), (8,10), (9,12)]`. It wants a compact description of all occupied time, not a list of requests to accept. The expected result is `[(1,6), (8,12)]`.

An obvious approach repeatedly searches for two windows that can be combined, combines them, and restarts. It works with sufficient bookkeeping, but keeps reconsidering earlier windows. Sorting by start time makes all windows that might extend the current covered run arrive before any permanently separated run.

Begin with `(1,4)`. The next interval `(2,3)` lies inside it, so the covered finish stays four; replacing the finish with three would lose real coverage. Next `(4,6)` touches the boundary and extends it to six. `(8,10)` starts after six, leaving an uncovered gap, so begin a new run. Finally `(9,12)` extends that run to twelve.

```text
input window       compact coverage so far
(1,4)              [(1,4)]
(2,3)              [(1,4)]
(4,6)              [(1,6)]
(8,10)             [(1,6), (8,10)]
(9,12)             [(1,6), (8,12)]
```

Although `(1,4)` and `(4,6)` do not overlap under half-open occupancy, their union is exactly `(1,6)`. We choose to merge touching coverage too. Thus merging uses `start <= current_finish`, while same-machine compatibility uses `start >= previous_finish`. These comparisons answer different questions and are not contradictory.

The partial update has two cases:

```text
if next_start <= current_finish:
    current_finish = max(current_finish, next_finish)
else:
    save the current run and begin a new one
```

The implementation keeps the current run as the last tuple in the output list. Updating it means replacing that tuple; tuple entries themselves are immutable.

```python
def merge_intervals(intervals):
    rows = sorted(checked_intervals(intervals))
    merged = []
    for start, finish, index in rows:
        if not merged or start > merged[-1][1]:
            merged.append((start, finish))
        else:
            old_start, old_finish = merged[-1]
            merged[-1] = (old_start, max(old_finish, finish))
    return merged

assert merge_intervals([(1, 4), (2, 3), (4, 6), (8, 10), (9, 12)]) == [
    (1, 6), (8, 12),
]
assert merge_intervals(bookings) == [(0, 9)]
assert merge_intervals([]) == []
```

Sorting triples without a key compares starts first, then finishes, then indices. Only start order is essential to correctness. `merged[-1][1]` is the last run's finish. The `not merged` condition handles the first interval before accessing that entry; Python's `or` stops once the empty-list test succeeds.

After each iteration, `merged` describes exactly the union of all processed windows, ordered by start, with positive gaps between consecutive output runs. If a new window starts after the last finish, no later window can fill that gap from the left: later starts are at least as large. Otherwise, the new window connects to the current run, and taking the maximum finish preserves the union. This gives the scan's invariant, a statement preserved after each iteration, and explains why completed earlier runs need no further changes.

For `n` input intervals, sorting costs O(`n * log(n+1)`) time and scanning costs O(`n`). Input rows, sorting storage, and output require O(`n`) space. The scan itself retains only the current run beyond its output. Merging deliberately discards request identity and concurrency: a merged occupied window does not tell us how many requests overlap inside it.

**Try it:** after processing `(1,10)`, then `(2,3)`, then `(4,5)`, what is the current finish?

**Answer:** ten throughout. The farthest finish represents the whole covered run; the most recently seen interval's finish does not.

## 1.2.11.3 Select the most bookings by finishing earliest

Return to the laboratory's single machine. We may reject bookings, and every accepted booking contributes exactly one to the objective. A **greedy algorithm** commits to a locally chosen step without later undoing that choice. Calling a rule greedy says how it behaves, not whether it is correct.

We want a choice that leaves the future as unconstrained as possible. Among bookings that can run next, take the one finishing earliest. An earlier finish leaves every later start that a later-finishing choice would permit, and possibly more.

Do not substitute “shortest duration.” Consider intervals `L=[0,3)`, `M=[2,4)`, and `R=[3,6)`. The middle booking is shortest, yet it conflicts with both others. Taking it first yields one booking, while `L,R` yields two. Duration measures how long a request runs; finish time measures when the machine becomes available to the remaining requests.

Sort the shared bookings by finish time. Scan in order, accepting a booking only if its start is at least `available_at`, the finish of the last accepted booking.

```text
candidate   start  finish   available before   decision
B           1      3        none               take
C           3      5        3                  take
A           0      6        5                  skip
D           5      7        5                  take
E           6      8        7                  skip
F           8      9        7                  take
```

The availability boundary moves only when a booking is accepted. Skipping `A` must not move it to six; that would let a rejected request constrain the actual plan. After `F`, all sorted candidates have been processed, so the scan stops with indices `[1,2,3,5]`.

The partial decision is:

```text
if available_at is None or start >= available_at:
    chosen.append(original_index)
    available_at = finish
```

`None` means no booking has been accepted. Initializing availability to zero would wrongly reject negative-time bookings, although the input contract allows them.

```python
def select_intervals(intervals):
    rows = checked_intervals(intervals)
    rows.sort(key=lambda row: (row[1], row[0], row[2]))
    chosen = []
    available_at = None
    for start, finish, index in rows:
        if available_at is None or start >= available_at:
            chosen.append(index)
            available_at = finish
    return chosen

assert select_intervals(bookings) == [1, 2, 3, 5]
assert select_intervals([(-4, -2), (-2, 0)]) == [0, 1]
assert select_intervals([(0, 2), (0, 2)]) == [0]
```

The key function returns `(finish, start, index)`. Python compares this tuple in that order, making equal-finish choices reproducible. The start and original-index tie breakers affect which optimal plan we return, but not its maximum count. We sort a private list; the caller's input stays in its original order.

### Why a local choice preserves a global optimum

The trace shows a good result, but examples alone cannot establish the rule. Start with any maximum-count schedule. Let its first booking be `O`, and let the greedy first choice be `G`. Since `G` finishes earliest, `finish(G) <= finish(O)`.

Replace `O` with `G`. Every remaining booking in that schedule starts at or after `finish(O)`, hence also at or after `finish(G)`. The replacement cannot create a conflict and does not change the booking count. Therefore at least one optimal schedule begins with the greedy choice.

This replacement reasoning is an **exchange argument**: transform an optimal answer to agree with the local choice without making the objective worse. After committing to `G`, only bookings starting at or after its finish remain eligible. They form the same problem on a smaller candidate set, so repeat the argument. Induction proves all greedy commitments can coexist with an optimum. If the scan ends, no eligible candidate remains to extend that schedule.

The proof uses equal reward per booking and a single interchangeable resource. It does not claim that earliest finish maximizes occupied time, revenue, fairness, or the number of tasks completed by an online worker with unknown future requests.

Sorting and scanning again take O(`n * log(n+1)`) time and O(`n`) total space including rows and selected indices. If a trusted input is already ordered by the same finish key, the selection scan itself is linear. Sorting by arrival or by start is a different input guarantee and does not remove the need for finish ordering.

An immediate consequence is minimum removals to eliminate all conflicts on one machine: remove `n - len(select_intervals(intervals))` bookings. This follows because keeping the largest compatible set leaves the fewest rejected requests. It is a consequence of this objective, not a separate greedy rule.

**Try it:** `[0,2)` earns one unit, `[2,4)` earns one unit, and `[0,4)` earns one hundred units. Is earliest finish still a maximum-revenue algorithm?

**Answer:** no. It accepts the two short intervals for revenue two instead of the long interval for one hundred. The exchange keeps booking count unchanged, but replacing the valuable booking loses revenue. The condition needed by the proof has changed.

## 1.2.11.4 Assign every booking with the fewest machines

Now rejection is forbidden. We must assign all six bookings to identical machines so overlapping bookings get different machines. The objective is the smallest machine count. This problem is called **interval partitioning**: partition the bookings into compatible groups, one per machine.

The shared bookings require at least two machines. At time two, `A` and `B` overlap, so one machine is impossible. A two-machine assignment is:

```text
machine 0: A [0,6) -> E [6,8)
machine 1: B [1,3) -> C [3,5) -> D [5,7) -> F [8,9)
```

Each arrow connects successive bookings on the same machine, including a possible idle gap. We will derive this assignment by processing bookings in **start** order. Here start order is correct because we are assigning every booking and asking which resources are already reusable, not deciding which bookings to reject.

An obvious implementation keeps a list of each machine's last finish and scans that list to find a reusable machine. If every booking overlaps every other, the list grows to `n` and repeated scans cost O(`n**2`). We need only know whether the earliest-finishing allocated machine is free. A min-heap makes that particular finish accessible, as taught in [1.2.8](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8).

Store `(finish, machine_id)` for each allocated machine. The smallest pair is at heap position zero; it is the machine with earliest recorded finish, with smaller ID breaking an equal-finish tie. If this finish is at most the next start, reuse that machine and replace its entry with its new finish. Otherwise, none of the allocated machines is free, so allocate a new one.

```text
booking   earliest finish before   action       machines
A         none                     create 0     1
B         6 on machine 0           create 1     2
C         3 on machine 1           reuse 1      2
D         5 on machine 1           reuse 1      2
E         6 on machine 0           reuse 0      2
F         7 on machine 1           reuse 1      2
```

At `C`, replacement removes `(3,1)` and inserts `(5,1)`; `(6,0)` remains. At `D`, replacing `(5,1)` with `(7,1)` makes `(6,0)` the new root. The heap is not globally sorted, but its minimum is sufficient for the next decision. We retain idle machines in the heap: every allocated machine keeps one entry, whether currently busy or already free.

The partial reuse step is:

```text
finish, machine_id = heap[0]
if finish <= start:
    heapreplace(heap, (new_finish, machine_id))
```

`heapreplace` removes the current minimum and inserts the new tuple while preserving heap order and size. This is appropriate because we have committed to reusing that specific machine. If the heap is empty or its minimum is still busy, `heappush` adds a new machine's entry instead.

```python
from heapq import heappush, heapreplace


def assign_resources(intervals):
    rows = sorted(checked_intervals(intervals))
    heap = []
    assignment = [-1] * len(rows)
    for start, finish, index in rows:
        if heap and heap[0][0] <= start:
            machine_id = heap[0][1]
            heapreplace(heap, (finish, machine_id))
        else:
            machine_id = len(heap)
            heappush(heap, (finish, machine_id))
        assignment[index] = machine_id
    return len(heap), assignment

assert assign_resources(bookings) == (2, [0, 1, 1, 1, 0, 1])
assert assign_resources([(0, 2), (2, 4)]) == (1, [0, 0])
assert assign_resources([(0, 2), (0, 2)]) == (2, [0, 1])
assert assign_resources([]) == (0, [])
```

`assignment[index]` maps results back to original input order. Machine IDs are consecutive integers beginning at zero. Because reuse replaces an entry rather than removing it permanently, `len(heap)` is the total allocated machine count and also the next unused ID. This heap does not represent only active bookings; interpreting its length as current concurrency would be wrong.

When several machines are free, this code chooses the one with earliest last finish, not necessarily the one with lowest machine ID. Any free machine is safe for this fixed-interval objective. Supporting a policy such as “lowest free ID” would require different bookkeeping; do not infer it from the heap's tie breaker.

### The overlap lower bound certifies optimality

A **lower bound** is a number no valid solution can beat. If `d` bookings are simultaneously active, at least `d` machines are necessary, because each needs a different machine. Call the greatest such concurrency the interval set's **depth**.

Consider the exact moment our algorithm allocates its `r`-th machine for a booking starting at `s`. The earliest finish among the previous `r-1` machines is greater than `s`, so every previous machine's last booking finishes after `s`. Since we processed by start, those bookings all started at or before `s`. Thus all `r-1` previous bookings and the new one overlap at `s`.

That moment proves any valid assignment needs at least `r` machines. The algorithm has constructed a valid assignment using exactly `r`, so it meets the bound. Applying this reasoning whenever the count increases proves the final count equals depth and is minimum. Equal-time starts cause no exception: with positive durations they overlap. Equal-time finishes are reusable because of the half-open convention.

For `n` bookings and `r` allocated machines, sorting is O(`n * log(n+1)`) and heap updates cost O(`n * log(r+1)`). Heap storage is O(`r`); validated rows, sorting storage, and the returned assignment make total space O(`n`). Replacing the scan with a heap improves the mechanism for large resource counts; it does not change the mathematical problem or its optimal answer.

**Try it:** a colleague removes every finished heap entry before assigning a new booking, then returns the final heap length as the machine count. Why can this report too few machines?

**Answer:** the heap now tracks active bookings rather than all allocated machines. In `[(0,4), (1,3), (5,6)]`, two machines were needed earlier, while only one booking is active at the end. An active-only design can track the maximum heap length for a count, but it also needs a pool of reusable IDs to reconstruct a valid assignment. Our persistent one-entry-per-machine invariant keeps both tasks aligned.

## 1.2.11.5 Deeper: change an assumption, revisit the proof

| Question | Sort or priority | Retained meaning | Result |
| --- | --- | --- | --- |
| Combined occupied coverage | Increasing start | Last covered run | Union intervals |
| Most bookings on one machine | Increasing finish | Last accepted finish | Accepted input indices |
| All bookings, fewest machines | Increasing start; minimum finish heap | Last finish per machine | Count and assignment |

Sorting is not a proof by itself. The same “earliest” word refers to different quantities in these algorithms, and the objective determines which quantity is useful. Merging does not schedule anything; selection does not assign rejected bookings; assignment does not choose a more valuable subset.

### Weighted selection connects back to dynamic programming

If bookings have different values, the earlier revenue counterexample invalidates the count-based exchange. The DP lesson offers a natural replacement. Sort bookings by finish. For the `i`-th booking in a one-based prefix, let `p(i)` be the number of earlier bookings finishing no later than its start. Define `best[i]` as maximum value using the first `i` sorted bookings, with `best[0]=0`.

Then `best[i] = max(best[i-1], value[i] + best[p(i)])`: skip the newest booking, or take it and combine it with the compatible prefix. This is a recurrence sketch, not an implementation in this lesson. Binary search on earlier finishes locates `p(i)`; equality must count as compatible. The state preserves alternatives that a maximum-count greedy rule cannot safely discard. If input values may be negative, allowing an empty selection again keeps the base value zero.

### Turnaround time must belong to the model

If every booking requires the same nonnegative cleanup time `g`, use effective occupancy `[start, finish+g)`. The same selection and assignment proofs apply to those expanded intervals, provided cleanup occupies the resource and is included in the planning horizon. For selection, sorting by `finish+g` gives the same order as sorting by `finish` when `g` is constant, but compatibility must still test the expanded finish.

If setup time depends on which booking follows which, a single finish per booking no longer captures that interaction. Nor does the minimum-resource proof cover machines with different capabilities, bookings that can move their start times, or requests that can be split and resumed. Those are different feasible-schedule models, not missing tie breakers in this code.

### A computed schedule is not a reservation

The proofs assume known fixed intervals and identical machines. A live backend may receive concurrent booking requests or uncertain task durations. A correct schedule from one input snapshot can already be stale when another worker commits a conflicting booking. These pure functions provide neither database exclusion nor atomic allocation; storage and transaction design must enforce the actual reservation boundary.

Use consistent time units and one agreed timeline before applying integer comparisons. Account for real cleanup, leases, and overruns rather than treating estimated finish times as guarantees. If a live request is declined because a previously accepted long booking blocks it, hindsight's maximum-count optimum does not prove the online admission policy can attain the same count without future knowledge.

The examples expose no service endpoint and perform no external actions. If used behind an API, enforce request-size limits before building and sorting an unbounded snapshot, and check authorization before committing allocations. Runtime grows with the number of intervals, while numeric comparison costs also depend on integer size. No benchmark claim is implied by the asymptotic bounds.

**Independent exercise:** four requests are `[(0,5), (1,2), (2,3), (3,4)]`. Predict the merged coverage, the maximum-count selected indices, and the minimum machine count. Explain why the three answers can differ without contradiction.

**Solution:** merged coverage is `[(0,5)]`. Selection accepts indices `[1,2,3]`, giving three bookings on one machine. Assigning all four needs two machines: the long request overlaps each short request, while the short requests share another machine sequentially. Coverage describes occupied time, selection maximizes accepted count on one resource, and assignment forbids rejection while minimizing resources.

## Complete runnable reference

This block combines the helper and three algorithms developed above. It is self-contained, requires only Python 3.13, and includes a small end-to-end example for each result contract.

```python
from heapq import heappush, heapreplace


def checked_intervals(intervals):
    rows = []
    for index, (start, finish) in enumerate(intervals):
        if finish <= start:
            raise ValueError('each interval must have start < finish')
        rows.append((start, finish, index))
    return rows


def merge_intervals(intervals):
    rows = sorted(checked_intervals(intervals))
    merged = []
    for start, finish, index in rows:
        if not merged or start > merged[-1][1]:
            merged.append((start, finish))
        else:
            old_start, old_finish = merged[-1]
            merged[-1] = (old_start, max(old_finish, finish))
    return merged


def select_intervals(intervals):
    rows = checked_intervals(intervals)
    rows.sort(key=lambda row: (row[1], row[0], row[2]))
    chosen = []
    available_at = None
    for start, finish, index in rows:
        if available_at is None or start >= available_at:
            chosen.append(index)
            available_at = finish
    return chosen


def assign_resources(intervals):
    rows = sorted(checked_intervals(intervals))
    heap = []
    assignment = [-1] * len(rows)
    for start, finish, index in rows:
        if heap and heap[0][0] <= start:
            machine_id = heap[0][1]
            heapreplace(heap, (finish, machine_id))
        else:
            machine_id = len(heap)
            heappush(heap, (finish, machine_id))
        assignment[index] = machine_id
    return len(heap), assignment

bookings = [(0, 6), (1, 3), (3, 5), (5, 7), (6, 8), (8, 9)]
assert merge_intervals(bookings) == [(0, 9)]
assert select_intervals(bookings) == [1, 2, 3, 5]
assert assign_resources(bookings) == (2, [0, 1, 1, 1, 0, 1])
assert merge_intervals([]) == select_intervals([]) == []
assert assign_resources([]) == (0, [])
```

## Closing thought

A greedy commitment becomes trustworthy when you can explain why an optimum survives it, or why the resources it consumes were unavoidable. Keep that argument beside the input assumptions: when the objective or the boundary changes, the algorithm's familiar shape cannot carry the guarantee by itself.

## Appendix: independent verification

Run these checks after the complete reference. Small integer windows let us check merged coverage by covered unit cells. We enumerate every subset for the single-machine optimum, and independently count overlap at each start time to verify the resource lower bound. The returned assignment is checked pairwise, so matching the optimal count alone cannot hide conflicting assignments.

```python
from itertools import product


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def brute_selection(intervals):
    answer = 0
    for flags in product((0, 1), repeat=len(intervals)):
        chosen = [i for i, take in enumerate(flags) if take]
        if all(not overlaps(intervals[i], intervals[j])
               for pos, i in enumerate(chosen) for j in chosen[pos + 1:]):
            answer = max(answer, len(chosen))
    return answer


def depth(intervals):
    return max((sum(start <= time < finish for start, finish in intervals)
                for time, end in intervals), default=0)


def covered_cells(intervals):
    return {time for start, finish in intervals for time in range(start, finish)}


options = [(-1, 0), (-1, 1), (0, 1), (0, 2), (1, 2), (2, 3)]
cases = 0
for n in range(6):
    for intervals in product(options, repeat=n):
        cases += 1
        merged = merge_intervals(intervals)
        assert covered_cells(merged) == covered_cells(intervals)
        assert all(start < finish for start, finish in merged)
        assert all(a[1] < b[0] for a, b in zip(merged, merged[1:]))
        chosen = select_intervals(intervals)
        assert len(chosen) == len(set(chosen)) == brute_selection(intervals)
        assert all(0 <= i < n for i in chosen)
        assert all(intervals[i][1] <= intervals[j][0]
                   for i, j in zip(chosen, chosen[1:]))
        count, assignment = assign_resources(intervals)
        assert count == depth(intervals)
        assert len(assignment) == n
        assert set(assignment) == set(range(count))
        assert all(assignment[i] != assignment[j]
                   for i in range(n) for j in range(i + 1, n)
                   if overlaps(intervals[i], intervals[j]))

for search in (checked_intervals, merge_intervals,
               select_intervals, assign_resources):
    for invalid in ([(1, 1)], [(2, 1)], [(0, 2), (3, 3)]):
        try:
            search(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid interval accepted')

original = [(3, 5), (-2, 0), (0, 3)]
for search in (merge_intervals, select_intervals, assign_resources):
    assert search(iter(original)) == search(original)
    assert original == [(3, 5), (-2, 0), (0, 3)]
print(f'{cases} interval sequences passed all three algorithm checks')
```

The unit-cell oracle is exact here because every endpoint is an integer; it is not a general method for arbitrary real-valued intervals. Maximum overlap can change only at an endpoint, and any new positive maximum begins at some start, so checking all starts suffices. The exhaustive families include empty inputs, duplicates, nesting, negative coordinates, touching endpoints, and several input orders. Tests complement the proofs without turning example counts into performance measurements.

## Sources

- Princeton University, [Greedy Algorithms I](https://www.cs.princeton.edu/courses/archive/spring18/cos423/lectures/04GreedyAlgorithmsI-2x2.pdf), COS 423, Spring 2018 course archive, interval scheduling and partitioning sections. Supports earliest-finish selection, its exchange argument, earliest-start resource assignment, and the depth lower bound. The examples and implementation traces here are developed for this lesson.
- Jeff Erickson, [*Algorithms*, Chapter 4: Greedy Algorithms](https://jeffe.cs.illinois.edu/teaching/algorithms/book/04-greedy.pdf), first edition, June 2019. Supports proving greedy choices through exchanges and distinguishing a plausible local rule from an established optimum.
- Python 3.13 documentation, [`heapq.heapreplace`](https://docs.python.org/3.13/library/heapq.html#heapq.heapreplace). Supports replacing the minimum while maintaining heap size and ordering, used for one-entry-per-machine bookkeeping.
- Python 3.13 documentation, [Sorting Techniques](https://docs.python.org/3.13/howto/sorting.html#sort-stability-and-complex-sorts). Supports key-based ordering, tuple comparison for multiple criteria, and stable sorting. Our explicit original-index tie breakers make each stated ordering deterministic.

Verification: all four guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. Exhaustive checks covered 9,331 interval sequences, comparing merged coverage, maximum-count selection, and minimum-resource assignment with independent oracles; every returned assignment was also checked for conflicts. Invalid durations, negative coordinates, duplicates, empty inputs, touching endpoints, and iterator inputs were exercised. All four source URLs returned HTTP 200; the Princeton PDF was retrieved directly and its relevant scheduling, priority-queue, and depth material inspected. Documentation anchors, relative links, numbering, ASCII diagram widths, and whitespace passed checks. All twelve QA files are linked from README. Existing lesson files and study checkbox states were preserved. No unresolved factual verification gaps were identified. These are lesson-code and document checks; no application backend or UI was changed or tested.

Verified on: 2026-12-08
