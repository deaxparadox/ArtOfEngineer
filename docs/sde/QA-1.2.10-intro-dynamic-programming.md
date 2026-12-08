<a id="topic-1-2-10"></a>

# 1.2.10 Intro DP: 1D, knapsack-lite, LIS

A maintenance planner can run checks in several consecutive time slots. Adjacent slots cannot both be used because the system needs a recovery slot between checks. Each slot has a known benefit. Trying every legal selection finds the best plan, but many different selections leave exactly the same remaining planning problem. Why solve that remainder again?

The useful question is smaller than “which whole plan should I choose?” It is “what information about the past can still affect the best completion?” Once we identify that information, we can save answers to smaller problems and reuse them. We will develop this idea on a line of slots, extend it to a capacity budget, and then use it to find an increasing sequence inside an event history.

**Scope:** only [study unit 1.2.10](README.md#topic-1-2-10): one-dimensional dynamic programming, introductory 0/1 knapsack, and longest increasing subsequences. Prerequisites are [1.2.9 Recursion and backtracking](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9), [1.2.7 Binary search](QA-1.2.7-binary-search.md#topic-1-2-7), and [1.1.1 Complexity](QA-1.1-foundations.md#topic-1-1-1). The engineering scenarios are hypothetical. We do not assume the next lesson on greedy algorithms.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled; partial sketches are marked and use `text` fences. The complete reference later runs independently. Inputs are finite iterables, copied into tuples when indexed repeatedly; they are not concurrently mutated. Benefits, sequence values, item weights, item values, and capacities are integers. We validate capacity signs and positive weights where shown, and otherwise assume the documented types. Initial operation counts treat integer arithmetic and comparisons as bounded-cost; larger-number costs are discussed later.

## 1.2.10.1 Start by solving the same remainder twice

Take slot benefits `[4, 1, 1, 9]`. Selecting slots zero and three gives `4 + 9 = 13`. Selecting all slots is illegal, because neighbors conflict. Selecting slots zero and two gives only `5`, while selecting one and three gives `10`. Empty selection is allowed, which will matter for negative benefits.

At position `i`, either skip this slot and continue at `i+1`, or select it and continue at `i+2`, jumping over the conflicting neighbor. The call's answer is the best additional benefit from this suffix, not a list of plans and not a total including earlier choices.

A direct implementation expresses that decision. The `max` chooses the greater of two numbers. Every call past the end returns zero because no slots remain.

```python
def best_slots_recursive(benefits):
    values = tuple(benefits)

    def solve(i):
        if i >= len(values):
            return 0
        skip = solve(i + 1)
        take = values[i] + solve(i + 2)
        return max(skip, take)

    return solve(0)

assert best_slots_recursive([4, 1, 1, 9]) == 13
assert best_slots_recursive([-4, -1]) == 0
```

Read the calls as questions about the same fixed input:

```text
solve(0)
  skip -> solve(1)
            skip -> solve(2)
            take -> solve(3)
  take -> solve(2)             same question again
```

`solve(2)` means “best benefit from positions two onward with position two available.” It does not depend on how much benefit we accumulated earlier. Also, reaching it via a take jump has already enforced the recovery-slot constraint. Both routes therefore deserve the same answer.

Trace the values as the calls finish. `solve(3)` compares skipping everything, worth zero, with taking `9`, so it returns `9`. `solve(2)` compares skipping to that `9` with taking `1` and then reaching the end; it also returns `9`. `solve(1)` compares `9` with `1 + 9 = 10`, so it returns `10`. Finally, `solve(0)` compares `10` with `4 + 9 = 13`.

The direct function explores overlapping **subproblems**, meaning smaller questions that recur in different branches. Its call count grows exponentially with the number of slots. It is a useful correctness baseline for small inputs, but its repeated work is unnecessary when only the best benefit is requested. Enumerating every plan, as in the previous lesson, has a different output requirement and cannot simply discard those plans.

**Try it:** if only `i` is saved as the answer's identity, may a recursive function also inspect a mutable global “already selected slots” list?

**Answer:** only if that list cannot change the meaning of the question for the same `i`. In general it can, so caching by `i` would merge different problems. Our function avoids that danger: constraints from earlier selections are already encoded in the next available index, and the input tuple is fixed for this invocation.

## 1.2.10.2 Give each saved answer a precise meaning

A **state** is the information that identifies one subproblem. Here it is the index `i`; the input belongs to the surrounding invocation. **Memoization** saves a function's result for a state and returns it on later calls with the same arguments. **Dynamic programming**, abbreviated **DP**, organizes a computation around such reusable states and dependencies instead of repeatedly exploring their full histories.

Python's `functools.cache` provides an unbounded argument-to-result cache. The `@cache` line decorates the function: calls go through a wrapper that looks for the argument before running the body. It needs hashable arguments, meaning values usable as dictionary keys; our argument is an integer index. Put the decorated helper inside the outer function so a different benefits input gets its own cache.

```python
from functools import cache


def best_slots_memo(benefits):
    values = tuple(benefits)

    @cache
    def solve(i):
        if i >= len(values):
            return 0
        skip = solve(i + 1)
        take = values[i] + solve(i + 2)
        return max(skip, take)

    return solve(0)

assert best_slots_memo([4, 1, 1, 9]) == 13
assert best_slots_memo([2, 9, 2]) == 9
```

During the first evaluation, finishing `solve(3)` saves `9`; finishing `solve(2)` saves another `9`. When the take branch of `solve(1)` asks for `solve(3)`, the wrapper returns its saved result. Later, the take branch of `solve(0)` reuses `solve(2)`. The calls still describe decisions, but each distinct question's body is evaluated once in this single-threaded computation.

This direction is called **top-down**: begin with the requested answer and recursively ask for its prerequisites. There are O(`n`) distinct indices, including the end states, and bounded work per newly computed state. Runtime becomes O(`n`) and saved results plus recursive frames occupy O(`n`) space, where `n` is the number of slots. Memoization does not shorten the deepest dependency chain; sufficiently deep recursion can still fail with `RecursionError`.

The essential guarantee comes from the state definition, not the cache decorator. If the helper instead read a changing clock or fetched different benefits on each call, reusing an earlier result could be incorrect. Cache the answer to a stable question.

## 1.2.10.3 Build the table in dependency order

We can compute prerequisites deliberately instead of reaching them through calls. This is **bottom-up tabulation**: fill saved states in an order where every dependency is already available.

Use a prefix state now. Let `best[k]` mean the best benefit obtainable from the first `k` slots. This is a different definition from `solve(i)`'s suffix; changing notation makes that change explicit. `best[0] = 0` covers an empty prefix, and `best[1] = max(0, values[0])` covers one slot.

For `[4, 1, 1, 9]`, the table develops as follows:

```text
k   new slot   skip: best[k-1]   take          best[k]
0   none       -                -             0
1   4          0                4             4
2   1          4                0 + 1         4
3   1          4                4 + 1         5
4   9          5                4 + 9         13
```

At `k=4`, including the last slot prevents including the previous one. The remaining compatible prefix is the first two slots, so its contribution is `best[2] = 4`. The value `5` in `best[3]` cannot be added to `9`: its best plan uses slot two, which is adjacent to slot three.

After this trace, the recurrence is just a compact statement of the same decision:

`best[k] = max(best[k-1], best[k-2] + values[k-1])` for `k >= 2`.

A **recurrence** expresses one state in terms of other states. Its first term covers plans omitting the new slot. Its second covers plans including it, whose earlier slots must lie in the compatible prefix. These cases exhaust all legal plans. Since increasing `k` makes both dependencies available first, induction over prefix length proves each table entry optimal.

```python
def best_slots_table(benefits):
    values = tuple(benefits)
    if not values:
        return 0
    best = [0] * (len(values) + 1)
    best[1] = max(0, values[0])
    for k in range(2, len(values) + 1):
        best[k] = max(best[k - 1], best[k - 2] + values[k - 1])
    return best[-1]

assert best_slots_table([4, 1, 1, 9]) == 13
assert best_slots_table([]) == 0
```

`best[-1]` accesses the final entry. A list of integer zeros is safe here: integers are immutable, and each assignment replaces a list entry. A later two-dimensional table will need more care to avoid sharing mutable rows.

### Keep only states that future decisions still need

Each update reads only the previous two prefix answers. We can retain those two numbers instead of the whole table. Before processing a value, `one_back` means the answer for the already processed prefix and `two_back` means its predecessor. Initially both are zero; that convention lets the first update use the same expression as all later ones.

```python
def best_slots(benefits):
    two_back = 0
    one_back = 0
    for value in benefits:
        current = max(one_back, two_back + value)
        two_back = one_back
        one_back = current
    return one_back

assert best_slots([4, 1, 1, 9]) == 13
assert best_slots([-2, -3]) == 0
```

For the four-slot example, `(two_back, one_back)` changes from `(0,0)` to `(0,4)`, `(4,4)`, `(4,5)`, and `(5,13)`. Computing `current` before either reassignment preserves both old dependencies. The function consumes a finite iterable once, uses O(`n`) time and O(1) additional integer slots, and avoids recursion. It returns a score, not the selected slot indices. Retain a table with decisions or recompute information if the caller also needs a plan; two numbers do not preserve that history.

**Try it:** process `[2, 1, 4]` but assign `two_back = one_back` before computing `current`. Where does the answer go wrong?

**Answer:** at the second item, the calculation can add `1` to the previous best `2`, even though those slots are adjacent. It reaches `3`, then `7`, instead of the legal optimum `6`. Memory compression must preserve the old meaning of every dependency until it has been read.

## 1.2.10.4 A capacity budget needs another state coordinate

Suppose a hypothetical request builder chooses optional documents under a budget of five units. Each document can be included once. Documents have `(weight, value)` pairs `[(2,4), (3,5), (4,7)]`. Here weight is a known positive integer resource cost; value is a supplied additive score. The best choice is documents zero and one, weight five and value nine. Taking the highest-value document alone gives only seven.

This is **0/1 knapsack**: each item is either absent or selected once, and the goal is maximum total value with total weight **at most** capacity. We are not requiring the budget to be filled exactly. Negative-valued items can be skipped; the empty choice has value zero.

The best answer after considering an item depends on the available capacity. Saving only an item index loses necessary information: with capacity two the first document fits, while with capacity one it does not. Use `table[i][c]` for the best value obtainable from the first `i` items under capacity `c`. Two coordinates identify the question, even when we later store fewer than two dimensions physically.

With no items, the answer is zero at every capacity. Processing item `(weight, value)` offers two possibilities. Skip it and keep `table[i-1][c]`. Or, if it fits, select it and add `value` to `table[i-1][c-weight]`. Both dependencies come from the previous item row: the selected item must not become available again.

```text
capacity c         0  1  2  3  4  5
no items           0  0  0  0  0  0
item (2,4)         0  0  4  4  4  4
then (3,5)         0  0  4  5  5  9
then (4,7)         0  0  4  5  7  9
```

At row two, capacity five compares the old value `4` with `5 + table[1][2] = 9`. At the final row, capacity four improves from five to seven, but capacity five stays nine: choosing the third document leaves only one unit for earlier items and yields seven.

The partial update is:

```text
skip = table[i - 1][c]
if weight <= c:
    take = value + table[i - 1][c - weight]
    table[i][c] = max(skip, take)
else:
    table[i][c] = skip
```

We will also return the selected input indices. Start at the final row and capacity. If an entry equals the entry above it, skipping this item retains an optimal answer, so skip it. Otherwise this entry strictly improved by taking the item: record its index and subtract its weight before moving to the previous row. Ties therefore prefer skipping the current, later item; we promise an optimal selection, not every optimal selection.

For the example, `table[3][5] == table[2][5]`, so skip document two. At row two, nine differs from `table[1][5] = 4`; take document one and reduce capacity to two. At row one, four differs from zero; take document zero and finish at capacity zero. We discovered indices `[1,0]` backwards, so reverse them for `[0,1]`.

```python
def knapsack_plan(items, capacity):
    if capacity < 0:
        raise ValueError('capacity must be nonnegative')
    pool = tuple(items)
    if any(weight <= 0 for weight, value in pool):
        raise ValueError('weights must be positive')
    n = len(pool)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, (weight, value) in enumerate(pool, start=1):
        for c in range(capacity + 1):
            table[i][c] = table[i - 1][c]
            if weight <= c:
                candidate = value + table[i - 1][c - weight]
                table[i][c] = max(table[i][c], candidate)
    chosen = []
    c = capacity
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:
            chosen.append(i - 1)
            c -= pool[i - 1][0]
    chosen.reverse()
    return table[n][capacity], chosen

assert knapsack_plan([(2, 4), (3, 5), (4, 7)], 5) == (9, [0, 1])
assert knapsack_plan([(2, -5)], 3) == (0, [])
assert knapsack_plan([], 0) == (0, [])
```

The comprehension creates each row separately. `[[0] * width] * height` would repeat references to one row; changing one cell would then alter several apparent states at once. `enumerate(..., start=1)` pairs each item with its table row; the item's input index is one less. A descending `range(n, 0, -1)` visits rows `n` through one during reconstruction.

The recurrence considers all legal choices for the newest item, and both choices optimize their remaining compatible prefix. Induction on `i` proves table correctness. Reconstruction follows a choice that explains the current optimum at each row; subtracting weight only when taking the item keeps the residual problem consistent. Because each step moves to the previous row, no item is chosen twice.

For `n` items and capacity `C`, this implementation uses O(`(n+1) * (C+1)`) time and table space, plus O(`n`) input and result storage. Writing `C+1` keeps the zero-capacity case honest. The size of the numeric budget matters: a capacity of a billion is not a billion-cell table we should allocate merely because its integer input is short. This is **pseudopolynomial** time, polynomial in the numeric capacity rather than necessarily polynomial in the number of bits encoding it.

## 1.2.10.5 One array, two meanings during an update

If we only need the optimal value, the previous item row is sufficient. Can we update it in place? Consider a single item `(2,3)` with capacity four. If capacities are visited in ascending order, updating capacity two writes `3`. Updating capacity four then reads that newly written cell and adds another `3`, returning six from one item. We have accidentally allowed reuse.

Visit capacities **downwards**. At capacity four, cell two still belongs to the previous item row, so the candidate is three, not six. At capacity two, the dependency is cell zero, also untouched. Positive weights guarantee `c-weight < c`, so a descending scan has not yet overwritten the needed dependency.

```python
def knapsack_value(items, capacity):
    if capacity < 0:
        raise ValueError('capacity must be nonnegative')
    best = [0] * (capacity + 1)
    for weight, value in items:
        if weight <= 0:
            raise ValueError('weights must be positive')
        for c in range(capacity, weight - 1, -1):
            best[c] = max(best[c], value + best[c - weight])
    return best[capacity]

assert knapsack_value([(2, 3)], 4) == 3
assert knapsack_value([(2, 4), (3, 5), (4, 7)], 5) == 9
```

The stop argument `weight - 1` includes `c == weight` because `range` excludes its stop. Items heavier than the capacity produce an empty range. Immediately before processing an item, every array entry means “best using only earlier items.” During its descending scan, higher capacities mean “including the current item as an option,” while lower capacities retain the old meaning. The update order is part of the correctness proof.

Additional memory becomes O(`C+1`) and worst-case time, including initialization, is O(`(n+1) * (C+1)`). This function does not retain the full reconstruction history. Attaching mutable “last chosen item” pointers to overwritten cells without preserving their historical versions can produce an inconsistent plan; use the full table above when a plan is required.

**Try it:** capacity is four, with items `(3,5), (2,3), (2,3)`. Does repeatedly taking the available item with highest value per weight give an optimum?

**Answer:** it takes `(3,5)` first and cannot fit either remaining item, yielding five. The two weight-two items yield six. Such a local ranking does not prove an optimal subset for indivisible items. DP remains correct because it retains alternatives for different capacities rather than committing to one global partial plan.

## 1.2.10.6 Increasing subsequences: choose the right endpoint

An event history contains values `[3, 1, 2, 2, 5, 4]`. We want the longest strictly increasing sequence that preserves arrival order while allowing gaps. A **subsequence** deletes zero or more positions without rearranging the rest; unlike a contiguous slice, it need not use neighboring positions. Strictly increasing means each next value is greater, so the two equal twos cannot extend each other. One optimal answer is `[1,2,5]`, of length three; `[1,2,4]` is another.

Sorting the history would destroy the arrival-order constraint. Keeping only one current candidate also fails: if we keep `[3]` and ignore the later smaller `1`, we may miss the route `1,2,5`. Instead, give each position a state that pins down its endpoint.

Let `length[i]` mean the longest increasing subsequence **ending exactly at position `i`**. Its initial value is one: the item can stand alone. Every possible previous endpoint `j` must satisfy both `j < i` and `values[j] < values[i]`. Extending that endpoint gives `length[j] + 1`; take the largest such candidate.

```text
index       0  1  2  3  4  5
value       3  1  2  2  5  4
length      1  1  2  2  3  3
parent      -  -  1  1  2  2
```

At position two, the earlier `3` is too large, but `1` extends to `1,2`, giving length two. At position three, the previous `2` is equal and therefore ineligible; this position also extends from `1`. At position four, the first `2` offers length three. Position five can also extend a `2`, giving three, but cannot follow `5`.

A `parent[i]` entry saves the earlier endpoint that produced a strict improvement. Starting at an endpoint with maximum length, follow these saved positions backwards until `-1`, which marks no predecessor. Reverse the collected values to recover one answer. Index `-1` is checked before indexing; otherwise Python would treat it as the last element rather than “missing.”

```python
def lis_sequence(items):
    values = tuple(items)
    if not values:
        return []
    length = [1] * len(values)
    parent = [-1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[j] < values[i] and length[j] + 1 > length[i]:
                length[i] = length[j] + 1
                parent[i] = j
    end = max(range(len(values)), key=lambda i: length[i])
    answer = []
    while end != -1:
        answer.append(values[end])
        end = parent[end]
    answer.reverse()
    return answer

assert lis_sequence([3, 1, 2, 2, 5, 4]) == [1, 2, 5]
assert lis_sequence([2, 2]) == [2]
assert lis_sequence([]) == []
```

`max` with a `key` compares endpoints by their saved length rather than by the index itself. The small `lambda` is a function taking an index and returning that length. Ties keep the first encountered endpoint; similarly, updating parents only on strict improvement keeps the first predecessor attaining a particular length. These rules make this implementation reproducible, but do not promise the lexicographically smallest optimal answer.

Why does one best length per endpoint suffice? Future items care whether this endpoint is earlier and smaller, not which internal path reached it. Among paths ending at the same position, a shorter one cannot enable any extension the longer one cannot also use. Every multi-item increasing subsequence has an eligible preceding endpoint, so considering all such endpoints is complete. Increasing `i` ensures those states have already been computed.

The nested loops examine `n * (n-1) / 2` pairs. Runtime is O(`n**2`), with O(`n`) storage including parents and reconstruction. One-dimensional state does not imply linear time: the number of choices examined per state matters too.

**Try it:** for `[1,2,0]`, is the answer the final state's length?

**Answer:** no. Endpoint lengths are `[1,2,1]`; the best subsequence ends at the middle position. The requested answer is the maximum across endpoints, while an individual state answers a narrower question.

## 1.2.10.7 Deeper: keep the smallest tail for each length

The quadratic solution is often the clearest starting point. When a long history needs only the length, we can save less detail about potential endpoints. Among two increasing subsequences of equal length, the one ending with the smaller value is at least as easy to extend: every future value larger than the bigger endpoint is also larger than the smaller one.

Maintain `tails[k]`, the smallest attainable final value of any increasing subsequence of length `k+1` in the processed prefix. This is a new state definition, not the earlier endpoint table. On `[3,1,2,2,5,4]`, it changes as follows:

```text
next value    tails after update
3             [3]
1             [1]
2             [1,2]
2             [1,2]
5             [1,2,5]
4             [1,2,4]
```

Replacing `3` with `1` does not deny that `3` occurred; it preserves a stronger extension opportunity at length one. The repeated `2` replaces an equal tail without increasing the length. The final `4` improves the length-three tail but creates no length-four sequence.

For an incoming value `x`, find the first tail greater than or equal to `x`. Call its index `p`. The preceding tail, if any, is strictly smaller than `x`, so its attainable length-`p` sequence can be extended to length `p+1`. Replace the old tail at `p`, or append if `p` is the current length. No existing tail before `p` improves because those values are already smaller than `x`.

The tail array stays strictly increasing. A minimum tail for length `k+2` has a witness sequence; removing its final element gives a length-`k+1` sequence ending with a smaller value, so the minimum tail for that shorter length is smaller too. Binary search can therefore locate `p`. As taught in [1.2.7](QA-1.2.7-binary-search.md#topic-1-2-7), `bisect_left` returns the first position whose value is at least the target.

```python
from bisect import bisect_left


def lis_length(items):
    tails = []
    for value in items:
        p = bisect_left(tails, value)
        if p == len(tails):
            tails.append(value)
        else:
            tails[p] = value
    return len(tails)

assert lis_length([3, 1, 2, 2, 5, 4]) == 3
assert lis_length([2, 2, 2]) == 1
assert lis_length([]) == 0
```

Why can this update not overlook a longer new answer ending in `x`? If such an answer had length greater than `p+1`, its prefix of length `p+1` would already end below `x`. Then the minimum tail at index `p` would also be below `x`, contradicting how `p` was found. Together with the constructed extension, this establishes the new length exactly. Keeping the smaller tail is safe because future decisions depend only on length and endpoint, with the input processed in order.

Each of `n` arrivals performs a binary search on at most `n` tails, giving O(`n * log(n+1)`) worst-case time and O(`n`) space. We replace one cell or append; using sorted-list insertion here would add unnecessary shifts and change what the cells mean.

The tails themselves need not form a subsequence. For `[2,3,1]`, final tails are `[1,3]`, but `1` arrived after `3`. The array certifies achievable lengths through different witnesses. Use `lis_sequence` for a concrete answer; a faster reconstruction variant must retain endpoint indices and predecessor links, which this length-only implementation intentionally omits.

**Independent exercise:** change the requirement to nondecreasing subsequences, allowing equal adjacent values. Predict the answer for `[2,2,2]` and identify the binary-search change.

**Solution:** the answer becomes three. Search for the first tail strictly greater than the incoming value, using `bisect_right`; then equal values can extend an existing subsequence. In the quadratic version, change the eligibility check from `<` to `<=`. The invariant changes with the requirement, so update the explanation and tests along with the comparison.

## 1.2.10.8 What the state model guarantees

| Problem | Logical state | Choices examined | Requested answer |
| --- | --- | --- | --- |
| Nonadjacent slots | Best score for a prefix | Skip or take last slot | Final prefix score |
| 0/1 knapsack | Item prefix and capacity | Skip or take newest item | Final row at budget |
| Quadratic LIS | Best length ending at an index | Every eligible predecessor | Best endpoint |
| Faster LIS | Minimum tail for each length | One searched replacement | Number of tails |

These models are exact under their stated assumptions. A document-selection score that changes when another document is included is not an additive knapsack value. A requirement to include at least one slot changes the empty-selection base cases. An exact-weight request needs unreachable states distinguished from value zero; initializing every capacity to zero would falsely claim every exact weight is attainable.

State sufficiency is the deeper issue. Ask whether two histories sharing a state always have the same permitted continuations and the same additional scoring rules. If not, add the missing information or choose a different model. Overlapping states save work only after that identification is sound. Cyclic dependencies also require more than adding a cache: all dependencies here move to smaller prefixes, earlier endpoints, or larger suffix indices, so they can be evaluated without waiting on themselves.

The operation counts above separate algorithm structure from numeric costs. Python integers can grow rather than overflowing at a fixed machine width; comparisons and additions on very large integers are not constant-cost. Rolling storage uses a constant number of integer objects, not necessarily a constant number of bits. Capacity tables count Python list entries and integer objects rather than packed machine cells, so estimate deployment memory from the actual representation before setting limits.

These functions are local computations called by the lesson's checks; they do not invoke a service or UI. They do not reserve resources, enforce permissions, or ensure that a computed plan remains feasible when the outside world changes. A backend accepting a budget and a candidate list should bound the state count before allocating a table, preserve a consistent input snapshot, and revalidate any external resource commitment. A shared cache additionally needs an explicit input identity and freshness policy; the per-invocation memoized function above avoids reuse across different inputs.

## Complete runnable reference

This block gathers the implementations constructed above. It includes the direct recursive baseline for small-input comparison. Save it as a Python file and execute it with assertions enabled; no earlier block or third-party dependency is required.

```python
from functools import cache
from bisect import bisect_left


def best_slots_recursive(benefits):
    values = tuple(benefits)

    def solve(i):
        if i >= len(values):
            return 0
        skip = solve(i + 1)
        take = values[i] + solve(i + 2)
        return max(skip, take)

    return solve(0)


def best_slots_memo(benefits):
    values = tuple(benefits)

    @cache
    def solve(i):
        if i >= len(values):
            return 0
        skip = solve(i + 1)
        take = values[i] + solve(i + 2)
        return max(skip, take)

    return solve(0)


def best_slots_table(benefits):
    values = tuple(benefits)
    if not values:
        return 0
    best = [0] * (len(values) + 1)
    best[1] = max(0, values[0])
    for k in range(2, len(values) + 1):
        best[k] = max(best[k - 1], best[k - 2] + values[k - 1])
    return best[-1]


def best_slots(benefits):
    two_back = 0
    one_back = 0
    for value in benefits:
        current = max(one_back, two_back + value)
        two_back = one_back
        one_back = current
    return one_back


def knapsack_plan(items, capacity):
    if capacity < 0:
        raise ValueError('capacity must be nonnegative')
    pool = tuple(items)
    if any(weight <= 0 for weight, value in pool):
        raise ValueError('weights must be positive')
    n = len(pool)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i, (weight, value) in enumerate(pool, start=1):
        for c in range(capacity + 1):
            table[i][c] = table[i - 1][c]
            if weight <= c:
                candidate = value + table[i - 1][c - weight]
                table[i][c] = max(table[i][c], candidate)
    chosen = []
    c = capacity
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:
            chosen.append(i - 1)
            c -= pool[i - 1][0]
    chosen.reverse()
    return table[n][capacity], chosen


def knapsack_value(items, capacity):
    if capacity < 0:
        raise ValueError('capacity must be nonnegative')
    best = [0] * (capacity + 1)
    for weight, value in items:
        if weight <= 0:
            raise ValueError('weights must be positive')
        for c in range(capacity, weight - 1, -1):
            best[c] = max(best[c], value + best[c - weight])
    return best[capacity]


def lis_sequence(items):
    values = tuple(items)
    if not values:
        return []
    length = [1] * len(values)
    parent = [-1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[j] < values[i] and length[j] + 1 > length[i]:
                length[i] = length[j] + 1
                parent[i] = j
    end = max(range(len(values)), key=lambda i: length[i])
    answer = []
    while end != -1:
        answer.append(values[end])
        end = parent[end]
    answer.reverse()
    return answer


def lis_length(items):
    tails = []
    for value in items:
        p = bisect_left(tails, value)
        if p == len(tails):
            tails.append(value)
        else:
            tails[p] = value
    return len(tails)

assert best_slots_recursive([4, 1, 1, 9]) == 13
assert best_slots_memo([4, 1, 1, 9]) == 13
assert best_slots_table([4, 1, 1, 9]) == 13
assert best_slots([4, 1, 1, 9]) == 13
assert knapsack_plan([(2, 4), (3, 5), (4, 7)], 5) == (9, [0, 1])
assert knapsack_value([(2, 4), (3, 5), (4, 7)], 5) == 9
assert lis_sequence([3, 1, 2, 2, 5, 4]) == [1, 2, 5]
assert lis_length([3, 1, 2, 2, 5, 4]) == 3
```

## Closing thought

The table is a record of questions you have proved equivalent, not the starting point of the design. Define each question precisely, derive its dependencies, and only then decide which answers must remain in memory.

## Appendix: independent small-input verification

Run this block after the complete reference. The brute-force oracles enumerate legal selections and subsequences directly, so they check the optimized algorithms against a different approach. They also validate reconstructed plans rather than requiring one arbitrary optimum when ties exist. These finite checks complement the state arguments; they are not performance benchmarks or proof for all inputs.

```python
from itertools import product


def brute_slots(values):
    answer = 0
    for flags in product((0, 1), repeat=len(values)):
        if any(flags[i] and flags[i + 1] for i in range(len(values) - 1)):
            continue
        answer = max(answer, sum(x for x, chosen in zip(values, flags) if chosen))
    return answer


def brute_knapsack(items, capacity):
    answer = 0
    for flags in product((0, 1), repeat=len(items)):
        weight = sum(w for (w, v), chosen in zip(items, flags) if chosen)
        if weight <= capacity:
            value = sum(v for (w, v), chosen in zip(items, flags) if chosen)
            answer = max(answer, value)
    return answer


def brute_lis(values):
    answer = 0
    for flags in product((0, 1), repeat=len(values)):
        selected = [x for x, chosen in zip(values, flags) if chosen]
        if all(a < b for a, b in zip(selected, selected[1:])):
            answer = max(answer, len(selected))
    return answer


slot_cases = 0
for n in range(7):
    for values in product((-1, 0, 2), repeat=n):
        expected = brute_slots(values)
        for search in (best_slots_recursive, best_slots_memo,
                       best_slots_table, best_slots):
            assert search(values) == expected
        slot_cases += 1

knapsack_cases = 0
options = ((1, -1), (1, 2), (2, 3), (3, 4))
for n in range(5):
    for items in product(options, repeat=n):
        for capacity in range(7):
            expected = brute_knapsack(items, capacity)
            score, chosen = knapsack_plan(items, capacity)
            assert score == knapsack_value(items, capacity) == expected
            assert chosen == sorted(set(chosen))
            assert all(0 <= i < n for i in chosen)
            assert sum(items[i][0] for i in chosen) <= capacity
            assert sum(items[i][1] for i in chosen) == score
            knapsack_cases += 1

lis_cases = 0
for n in range(8):
    for values in product((0, 1, 2), repeat=n):
        result = lis_sequence(values)
        assert len(result) == lis_length(values) == brute_lis(values)
        assert all(a < b for a, b in zip(result, result[1:]))
        cursor = iter(values)
        for value in result:
            assert any(candidate == value for candidate in cursor)
        lis_cases += 1

for search in (knapsack_plan, knapsack_value):
    for items, capacity in (([], -1), ([(0, 3)], 2), ([(-1, 3)], 2)):
        try:
            search(items, capacity)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid capacity or weight accepted')

slots = [4, 1, 1, 9]
documents = [(2, 4), (3, 5), (4, 7)]
history = [3, 1, 2, 2, 5, 4]
assert best_slots(iter(slots)) == best_slots_memo(slots) == 13
assert knapsack_value(iter(documents), 5) == 9
assert lis_length(iter(history)) == 3
assert slots == [4, 1, 1, 9]
assert documents == [(2, 4), (3, 5), (4, 7)]
assert history == [3, 1, 2, 2, 5, 4]
assert best_slots_memo([100]) == 100
assert best_slots_memo([1]) == 1  # A different input gets its own cache.
print(f'{slot_cases} slot cases; {knapsack_cases} knapsack cases; '
      f'{lis_cases} LIS cases passed')
```

## Sources

- Jeff Erickson, [*Algorithms*, Chapter 3: Dynamic Programming](https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf), first edition, June 2019. Supports overlapping subproblems, memoization, dependency-ordered tables, and LIS endpoint recurrences. The slot examples and their traces are developed specifically for this lesson.
- MIT OpenCourseWare, [6.006 Lecture 21: Dynamic Programming III](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/3484e876d81aba07911a1109f5b5e81e_MIT6_006F11_lec21.pdf), Fall 2011, knapsack section. Supports the need for an item-and-budget state, the 0/1 recurrence, reconstruction, and pseudopolynomial complexity.
- Princeton University, [Longest Increasing Subsequence](https://www.cs.princeton.edu/courses/archive/spring18/cos423/lectures/LongestIncreasingSubsequence-2x2.pdf), COS 423, Spring 2018 course archive. Supports the binary-search formulation of LIS and the need for predecessor information when reconstructing a witness.
- Python 3.13 documentation, [`functools.cache`](https://docs.python.org/3.13/library/functools.html#functools.cache). Supports unbounded argument-based caching and its wrapper behavior. Also see [Built-in Types: Numeric Types](https://docs.python.org/3.13/library/stdtypes.html#typesnumeric) for arbitrary-precision integer behavior.
- Python 3.13 documentation, [`bisect_left`](https://docs.python.org/3.13/library/bisect.html#bisect.bisect_left) and [`bisect_right`](https://docs.python.org/3.13/library/bisect.html#bisect.bisect_right). Supports the respective first-greater-or-equal and first-strictly-greater boundaries used for strict and nondecreasing subsequences.

Verification: all eight guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. Exhaustive small-input checks covered 1,093 slot cases, 2,387 knapsack cases, and 3,280 LIS cases, including reconstructed-answer validity. Negative-capacity and nonpositive-weight failures were exercised. All seven source URLs returned HTTP 200; the Princeton PDF was retrieved directly and its relevant binary-search and predecessor material inspected. Documentation fragment anchors, relative links, numbering, ASCII diagram widths, and whitespace passed checks. All eleven QA files are linked from README. Existing lesson files and study checkbox states were preserved. No unresolved factual verification gaps were identified. These are lesson-code and document checks; no application backend or UI was changed or tested.

Verified on: 2026-12-08
