<a id="topic-1-2-9"></a>

# 1.2.9 Recursion and backtracking: subsets and permutations

A test runner must try every configuration of three optional features. Three nested loops would work, but tomorrow there may be seven features. Another test must try every order of three processing stages. Generating every three-position string and discarding repeated stages works too, but spends time constructing candidates that could never be valid.

Both problems ask us to build an answer through decisions. The decisions differ: a configuration chooses whether each feature is present; an ordering chooses which unused stage comes next. We will first make those decisions visible, then write a search that remembers its unfinished work and carefully undoes each temporary choice.

**Scope:** only [study unit 1.2.9](README.md#topic-1-2-9). Prerequisites are [1.2.5 Trees](QA-1.2.5-trees.md#topic-1-2-5), which introduced recursive calls and their return journey, and [1.1 Foundations](QA-1.1-foundations.md#topic-1-1), for time and space analysis. Familiarity with Python lists, loops, functions, and indexing is assumed. The test-runner scenario is hypothetical. Dynamic programming belongs to the next study unit and is not a prerequisite.

**Setup:** CPython 3.13, standard library only; executed verification uses CPython 3.13.11. Run guided Python blocks in order with assertions enabled. Partial implementation sketches use `text` fences. The complete reference later is independently runnable; the appendix adds broader checks. Functions accept finite iterables and take a shallow tuple snapshot. Items are not concurrently mutated. Examples use immutable strings or integers; operation counts assume bounded-cost item comparisons. The first algorithms distinguish input positions, even when their values compare equal. A later algorithm explicitly changes that contract to distinct value orderings.

## 1.2.9.1 From nested loops to a tree of decisions

For features `A` and `B`, the configurations are empty, only `B`, only `A`, and both. A **subset** selects members without treating their order as another choice. We will preserve input order inside each selected group, so `('A', 'B')` is a result but `('B', 'A')` is not another subset.

Start with a completely workable construction. Before processing any features, there is one configuration: the empty tuple `()`. When a new feature arrives, keep each existing configuration and also create a version containing that feature.

```python
def subsets_growing(items):
    answers = [()]
    for item in items:
        additions = []
        for chosen in answers:
            additions.append(chosen + (item,))
        answers.extend(additions)
    return answers

assert subsets_growing('AB') == [(), ('A',), ('B',), ('A', 'B')]
```

A tuple is an ordered container whose entries cannot be reassigned. `(item,)` is a one-element tuple; the comma distinguishes it from parentheses around an expression. Adding tuples constructs a new tuple containing both sequences. `extend` appends each element of `additions` to `answers`, rather than appending the additions list as one object.

After `A`, `answers` holds `[(), ('A',)]`. Processing `B` creates `[('B',), ('A', 'B')]` from those two old answers, then appends them. Building additions separately matters: appending to the same list we are iterating would let this iteration encounter newly appended configurations and keep extending them.

This baseline is useful when we want every subset and have no constraints. Its limitation appears when a configuration must satisfy a rule: it retains whole generations of partial configurations, and it does not naturally pause at one partial choice to decide whether that branch is still worth exploring.

Instead, follow one route through a **search tree**, a tree whose edges represent decisions rather than stored parent-child objects. At feature index zero, skip or include `A`. At index one, skip or include `B`. Once the index reaches two, every feature has been decided.

```text
                    []
             skip A /  \ include A
                  []    [A]
           skip B / \   / \ include B
                 [] [B] [A] [A,B]
```

Each of the two internal nodes at the second level also has a skip edge on the left and an include edge on the right. Reading leaves from left to right gives `(), ('B',), ('A',), ('A', 'B')`. That order differs from the growing-list baseline, but the selected configurations are the same. Enumeration order is an API choice; it is not part of the mathematical definition of a subset.

**Try it:** before reading further, write the first four leaves for `ABC` when every skip branch is explored before its include branch.

**Answer:** `(), ('C',), ('B',), ('B', 'C')`. All four lie below “skip A.” The third feature changes fastest because its decision is deepest in this traversal.

## 1.2.9.2 Recursion remembers where to resume

A recursive function calls itself on a smaller unfinished task. Here the unfinished task is “decide items from index `i` onward.” A call frame holds that call's local variables and its place in the code. A child returning does not restart the parent: execution continues immediately after the recursive call.

We need three pieces of state. `i` identifies the next undecided position. `path` contains the items already chosen on the current route. `answers` retains completed selections. The index belongs to each call, while the nested calls deliberately share one `path` and one `answers` list belonging to this invocation of the outer function.

The stopping condition, also called the **base case**, is `i == len(pool)`. There is exactly one completion at that point: the selection already in `path`. Save it and return. This also explains the empty-input result: there is one way to choose nothing, so the answer is `[()]`, not `[]`.

The branching portion, shown as a partial sketch, has two jobs:

```text
visit(i + 1)               # explore skipping pool[i]
path.append(pool[i])       # choose this item
visit(i + 1)               # explore with it chosen
path.pop()                 # restore the parent's path
```

`append` adds one item at the end. `pop()` removes and returns the last item; here we need its removal, not its returned value. The final line is the reason a sibling branch can start from the correct state. **Backtracking** means exploring a choice and returning to the earlier state before trying another choice.

Trace the return journey for `AB`. The outer call starts with `i=0, path=[]`. Its skip call has `i=1`, still with an empty path. Skipping `B` reaches `i=2` and saves `()`. Returning to `i=1` resumes at the append: `path` becomes `['B']`, the second leaf saves `('B',)`, and `pop()` returns the path to `[]`.

Only then does control return to `i=0`. That call adds `A`, so its next child begins with `i=1, path=['A']`. The child saves `('A',)` on its skip branch, adds `B` to save `('A', 'B')`, and removes `B`. When the child returns, the outer call removes `A`. Every call returns with the path it received.

Now assemble the implementation around those operations:

```python
def subsets(items):
    pool = tuple(items)
    path = []
    answers = []

    def visit(i):
        if i == len(pool):
            answers.append(tuple(path))
            return
        visit(i + 1)
        path.append(pool[i])
        visit(i + 1)
        path.pop()

    visit(0)
    return answers

assert subsets('AB') == [(), ('B',), ('A',), ('A', 'B')]
assert subsets([]) == [()]
```

The nested function can read `pool`, `path`, and `answers` from its enclosing function. No `nonlocal` declaration is needed: it mutates the existing lists instead of assigning new values to those enclosing variable names. Each outer invocation creates fresh lists, so calls do not share accumulated answers.

Why save `tuple(path)` instead of `path`? An assignment or append of a list reference does not freeze its contents. All saved references to the working list would observe later mutations, including the final empty path. Here is the failure in isolation:

```python
working = []
broken = []
working.append('A')
broken.append(working)
working.pop()
assert broken == [[]]  # The supposedly saved A disappeared.
```

`tuple(path)` takes a snapshot of the selected references. It is a shallow snapshot: a mutable object inside it would still be the original object. These algorithms preserve container structure, not historical copies of arbitrary payload objects. Treating configuration values as immutable avoids that ambiguity.

### Why every selection appears exactly once

After following the trace, we can state the rule that holds at every call: positions before `i` have been decided, and `path` contains exactly their included items in input order. The skip branch preserves it for `i+1`; the include branch appends precisely the newly decided item. The child restores its own changes, then our pop restores ours.

Every completed selection has one unique sequence of include/skip decisions by position. Both branches are explored at each undecided position, so no sequence is missing. Neither branch repeats the other's decision at that position, so no position-based selection repeats. Increasing `i` on every recursive descent guarantees termination on a finite input.

For `n` positions there are `2**n` leaves: two choices multiplied `n` times. Every position appears in half the subsets when `n >= 1`, so the stored tuples contain `n * 2**(n-1)` element references in total. Copying those references makes materialized runtime and output space Theta(`n * 2**n`) for `n >= 1`; the empty case costs constant time and space. Theta means an upper and lower asymptotic bound of the same order. The working path, snapshot, and active calls use O(`n`) additional space. Counting only that working space and calling the whole function “linear space” would hide its output.

**Try it:** move `path.pop()` before the include call. Predict `subsets('A')`.

**Answer:** it becomes `[(), ()]`. The second call no longer sees `A`. Undo belongs after the exploration that needs the choice.

## 1.2.9.3 Permutations change the available choices

Suppose the same runner must test the stage orders `ABC`, `ACB`, and so forth using all of `ABC` exactly once. A **permutation** is an ordering of the input occurrences. The six expected results are `ABC`, `ACB`, `BAC`, `BCA`, `CAB`, and `CBA`.

Choosing freely from all three stages in each of three positions would produce 27 strings, including invalid `AAA`. Instead, make invalid reuse impossible while constructing a candidate. Keep `used[i]`, a Boolean flag saying whether input position `i` is already in `path`. At each depth, try only unused positions.

The first branch chooses position zero, `A`. State becomes `path=['A']`, `used=[True, False, False]`. The next loop skips position zero, chooses `B`, and descends with two flags set. Only `C` remains. At length three, save `ABC`.

Returning removes `C` and clears its flag. The `AB` call has no other unused choice, so it returns; its parent removes `B` and clears that flag. We are back at `path=['A']`. Now choosing `C` leaves `B` available, producing `ACB`. A single Boolean array is sufficient because every successful choice has a matching reversal.

```text
path       used positions       next event
[]         {}                   choose A at 0
[A]        {0}                  choose B at 1
[A,B]      {0,1}                choose C at 2
[A,B,C]    {0,1,2}              save ABC
[A,B]      {0,1}                C undone; return
[A]        {0}                  B undone; choose C
[A,C]      {0,2}                choose B at 1
[A,C,B]    {0,1,2}              save ACB
```

The sketch inside the candidate loop is:

```text
used[i] = True
path.append(pool[i])
visit()
path.pop()
used[i] = False
```

The two restoration lines reverse two changes. Forgetting the flag reset can suppress later valid answers even when the path itself looks correct. Checking `value in path` instead would change the contract: two equal-valued input positions would incorrectly become unusable together.

```python
def permutations(items):
    pool = tuple(items)
    used = [False] * len(pool)
    path = []
    answers = []

    def visit():
        if len(path) == len(pool):
            answers.append(tuple(path))
            return
        for i in range(len(pool)):
            if used[i]:
                continue
            used[i] = True
            path.append(pool[i])
            visit()
            path.pop()
            used[i] = False

    visit()
    return answers

assert permutations('ABC') == [
    ('A', 'B', 'C'), ('A', 'C', 'B'),
    ('B', 'A', 'C'), ('B', 'C', 'A'),
    ('C', 'A', 'B'), ('C', 'B', 'A'),
]
assert permutations([]) == [()]
```

`[False] * len(pool)` creates one flag per position. Here repeated references are harmless because Booleans are immutable and assignments replace individual list entries. At each call, the true flags correspond exactly to positions chosen along the current route. Choosing an unused position preserves that rule; undo restores it. Every legal index ordering determines one route, and every route reaches length `n` without index reuse. Those facts establish both completeness and uniqueness by position.

There are `n` choices, then `n-1`, down to one, giving **factorial** `n! = n * (n-1) * ... * 1` results. By convention `0! = 1`, matching `[()]`. Copying each length-`n` result alone costs Theta(`n * n!`) for `n >= 1`. This implementation also scans all `n` flags at internal calls. There are O(`n!`) such calls, so that scanning does not exceed the same bound. Output space is Theta(`n * n!`); additional working space is O(`n`).

For scale, ten distinct stages have `10! = 3,628,800` orders. That is a count derived from the formula, not a measured capacity claim. Each result also needs a tuple and storage in the outer list, beyond its ten item references. A faster loop cannot remove the cost of explicitly returning millions of answers.

**Try it:** how many answers does `permutations('AA')` return? Are their values different?

**Answer:** two answers, both `('A', 'A')`. Choosing position zero then one differs from choosing one then zero, although their visible values match. This is also the position-based contract of Python's `itertools.permutations`. Decide whether position or value identity matters before trying to “fix” duplicates.

## 1.2.9.4 Distinct value orderings require a symmetry rule

If two stages named `A` are interchangeable, `AAB` should have only three visible orderings: `AAB`, `ABA`, and `BAA`. Enumerating six position orderings and converting them to a set removes duplicates after paying for them. Converting the input to a set is worse: it discards the second `A` altogether and solves a different problem.

We can prevent equivalent branches instead. Sort the input, placing equal values next to each other, and require equal occurrences to be used in their sorted position order. With sorted positions `A0, A1, B2`, choosing `A1` while `A0` remains unused is forbidden. Every value ordering can still use its first `A` from position zero and its second from position one.

At the root, choose `A0`. In its child, `A1` is now legal because `A0` is already used. That branch produces `AAB`, then another child produces `ABA`. Back at the root, skip the equivalent first choice `A1`; choosing `B2` then using `A0, A1` produces `BAA`. This is not a rule against equal neighbors in the answer. Adjacent `AA` must remain possible.

The new condition inside the candidate loop is:

```text
if i > 0 and pool[i] == pool[i - 1] and not used[i - 1]:
    continue
```

It asks whether this occurrence has an equal predecessor that has not yet been chosen on this route. If so, choosing the later occurrence would create a duplicate branch at this level. `i > 0` prevents inspecting a nonexistent predecessor; Python's `and` stops evaluating once a condition is false.

```python
def unique_permutations(items):
    pool = tuple(sorted(items))
    used = [False] * len(pool)
    path = []
    answers = []

    def visit():
        if len(path) == len(pool):
            answers.append(tuple(path))
            return
        for i in range(len(pool)):
            if used[i]:
                continue
            if i > 0 and pool[i] == pool[i - 1] and not used[i - 1]:
                continue
            used[i] = True
            path.append(pool[i])
            visit()
            path.pop()
            used[i] = False

    visit()
    return answers

assert unique_permutations('ABA') == [
    ('A', 'A', 'B'), ('A', 'B', 'A'), ('B', 'A', 'A'),
]
```

This version requires sortable values with consistent ordering and equality: equal values must form adjacent groups after sorting. The earlier position-based functions do not require ordering or hashability. For payload objects with separate identities, do not silently merge objects just because a comparison key matches; define the equality contract first.

Every visible ordering has exactly one legal position representative: consume each equal-value group from left to right as that value appears. That representative proves no visible answer is lost, while disallowing every other representative prevents duplicates. If value groups have sizes `c1, c2, ...`, the number of distinct answers is `U = n! / (c1! * c2! * ...)`: all permutations of positions within each equal group have the same visible output.

The output itself requires Theta(`n * U`) references for `n >= 1`. Do not assume this exact implementation spends only that much time: it scans `n` positions at each internal call. Each depth has at most `U` different prefixes, giving a safe O(`n**2 * U + n * log(n)`) time upper bound including sorting for `n >= 2`. This is deliberately a bound, not a claim that every input reaches it. When all values are equal, only one route remains, yet the full flag scan at each depth takes Theta(`n**2`) time. A frequency-count search can instead branch over distinct values, reducing that particular wasted scanning; it introduces a different state representation.

**Try it:** replace `not used[i - 1]` with an unconditional ban on equal adjacent input values. What happens to `AA`?

**Answer:** position one can never be selected, so no complete answer is saved. We must reject interchangeable choices at one decision point, not forbid consuming the second occurrence later.

## 1.2.9.5 Prune only when a completion is impossible

Suppose the runner needs configurations containing exactly two of `ABC`. Filtering all eight subsets gives `AB`, `AC`, and `BC`, but there is no reason to continue below a partial route that cannot reach two selections. **Pruning** means cutting off such a branch before enumerating its completions.

Let `r` be the required size. At index `i`, `needed = r - len(path)` tells us how many more selections are required. `remaining = len(pool) - i` tells us how many positions remain. If `remaining < needed`, even selecting every remaining item cannot succeed. That inequality is a proof of impossibility, not a preference for a promising branch.

For `ABC`, `r=2`, skip `A` and then skip `B`. State is `i=2`, `path=[]`, `needed=2`, `remaining=1`. Reject it without deciding `C`. By contrast, skipping `A` and including `B` leaves one needed position and one available position, so that route must remain: including `C` produces `BC`.

We also stop as soon as `needed == 0`. All remaining positions must be skipped, so the current path represents exactly one size-`r` completion. The following implementation explores includes first to return `AB`, `AC`, `BC` in input-position order.

```python
def combinations_k(items, r):
    if r < 0:
        raise ValueError('r must be nonnegative')
    pool = tuple(items)
    path = []
    answers = []

    def visit(i):
        needed = r - len(path)
        if needed == 0:
            answers.append(tuple(path))
            return
        if len(pool) - i < needed:
            return
        path.append(pool[i])
        visit(i + 1)
        path.pop()
        visit(i + 1)

    visit(0)
    return answers

assert combinations_k('ABC', 2) == [
    ('A', 'B'), ('A', 'C'), ('B', 'C'),
]
assert combinations_k('ABC', 0) == [()]
assert combinations_k('ABC', 4) == []
```

`r` must be an integer. The sign check rejects negative sizes; other type validation is outside this example. Notice why `pool[i]` is safe without another end check. Reaching that line means `needed > 0` and the remaining count is at least `needed`, so `i` is still a valid index. A request larger than the input is pruned at the root. Empty input with `r=0` reaches the success case first.

The successful tuples correspond to increasing input indices, so the same selected group cannot be generated in a different order. For `0 <= r <= n`, their count is the binomial coefficient `C(n,r) = n! / (r! * (n-r)!)`. Each output tuple stores `r` references. The algorithm has at most O(`2**n`) calls, a safe upper bound inherited from the full binary decision tree, plus O(`r * C(n,r)`) copying work. This is not a tight bound for every `r`; `r=0` finishes immediately after the input snapshot. Working space remains O(`n`) including that snapshot and call stack.

A different tempting prune is “stop if a running total exceeds a target.” It is valid for a search whose future additions are all nonnegative. With values `[5, -2]` and target `3`, it would wrongly reject the path containing `5` before `-2` can repair the total. The feasibility argument must use actual input constraints, not assumptions borrowed from a similar problem.

## 1.2.9.6 Boundaries that matter in an application

A search tree can be enormous while its depth is small, or narrow while its depth is large. Exponential answer counts threaten runtime and output memory. Recursive depth threatens a separate resource: the interpreter's call stack. Python exposes a recursion limit; raising it is not a substitute for an input bound and can be unsafe at sufficiently high settings. An explicit stack, as developed in [1.2.6 Graphs](QA-1.2.6-graphs.md#topic-1-2-6), can represent the pending decisions when depth must be controlled independently of Python calls. It does not remove combinatorial work.

All restoration arguments above concern normal completion. If a child raises an exception, the remaining pop/reset statements are not automatically executed. These functions let the exception propagate; their working state is private and is discarded, and they return no partial answer list. If adapting the pattern to catch an exception and continue exploring, or to mutate state owned by a caller, place restoration in `finally` blocks so it runs during exception unwinding. Keeping state local is part of the guarantee here.

Undoing an in-memory choice also does not undo an external action. Enumerating hypothetical stage orders is safe; actually charging a card or sending a message on each branch would require application-specific recovery and authorization. Backtracking supplies no database transaction or external rollback guarantee.

For routine unconstrained enumeration, standard-library `itertools.combinations` and `itertools.permutations` are practical alternatives. They yield tuples incrementally, so a consumer need not retain every output; their position-based duplicate semantics still apply. Incremental production reduces retained output, not the number of answers a consumer requests. Our materialized implementations intentionally make completed state and copying visible. A service exposing such search should bound request size and work, and define whether cancellation or a result cap means an incomplete enumeration. Returning a prefix must not masquerade as returning every valid candidate.

| Requirement | Decision at each step | What prevents repeats? |
| --- | --- | --- |
| Every subset | Skip or include next position | Each position decided once |
| Every position permutation | Choose an unused position | Used flags on this route |
| Distinct value permutations | Choose an eligible unused position | Equal occurrences consumed in order |
| Exactly `r` selected positions | Include or skip next position | Increasing decided indices |

**Independent exercise:** a test request needs every ordering of exactly `r` distinct positions from `n` inputs. How should `permutations` change? What should empty input with `r=0` return, and how many answers should distinct inputs produce?

**Solution:** validate nonnegative `r`, return `[]` when `r > n`, and stop at `len(path) == r` instead of `n`. Retain the same used flags and choose/explore/undo sequence; reaching the target length makes unused positions irrelevant. Empty input and `r=0` give `[()]`. There are `n * (n-1) * ... * (n-r+1) = n! / (n-r)!` results. Do not copy `combinations_k`'s increasing-index restriction: that would remove different orderings of the same selected positions. Check your implementation against `itertools.permutations(items, r)` on small inputs before extending it with additional constraints.

## Complete runnable reference

The following block combines the constructed algorithms. It requires only Python 3.13 and has no dependency on earlier blocks. The growing-list baseline remains above for comparison; the reference contains the four recursive searches.

```python
def subsets(items):
    pool = tuple(items)
    path = []
    answers = []

    def visit(i):
        if i == len(pool):
            answers.append(tuple(path))
            return
        visit(i + 1)
        path.append(pool[i])
        visit(i + 1)
        path.pop()

    visit(0)
    return answers


def permutations(items):
    pool = tuple(items)
    used = [False] * len(pool)
    path = []
    answers = []

    def visit():
        if len(path) == len(pool):
            answers.append(tuple(path))
            return
        for i in range(len(pool)):
            if used[i]:
                continue
            used[i] = True
            path.append(pool[i])
            visit()
            path.pop()
            used[i] = False

    visit()
    return answers


def unique_permutations(items):
    pool = tuple(sorted(items))
    used = [False] * len(pool)
    path = []
    answers = []

    def visit():
        if len(path) == len(pool):
            answers.append(tuple(path))
            return
        for i in range(len(pool)):
            if used[i]:
                continue
            if i > 0 and pool[i] == pool[i - 1] and not used[i - 1]:
                continue
            used[i] = True
            path.append(pool[i])
            visit()
            path.pop()
            used[i] = False

    visit()
    return answers


def combinations_k(items, r):
    if r < 0:
        raise ValueError('r must be nonnegative')
    pool = tuple(items)
    path = []
    answers = []

    def visit(i):
        needed = r - len(path)
        if needed == 0:
            answers.append(tuple(path))
            return
        if len(pool) - i < needed:
            return
        path.append(pool[i])
        visit(i + 1)
        path.pop()
        visit(i + 1)

    visit(0)
    return answers

assert subsets('AB') == [(), ('B',), ('A',), ('A', 'B')]
assert len(permutations('ABC')) == 6
assert unique_permutations('ABA') == [
    ('A', 'A', 'B'), ('A', 'B', 'A'), ('B', 'A', 'A'),
]
assert combinations_k('ABC', 2) == [
    ('A', 'B'), ('A', 'C'), ('B', 'C'),
]
assert all(search([]) == [()] for search in (
    subsets, permutations, unique_permutations,
))
```

## Closing thought

A recursive call remembers where the search must resume; a matching undo makes that resumption safe. The real skill is choosing a state that describes exactly what remains possible, then rejecting a branch only when you can explain why no valid completion lives below it.

## Appendix: broader verification

Run this block after the complete reference. It compares our outputs with standard-library enumeration on small exhaustive input families, including repeated values. Order-sensitive checks apply where the traversal contracts match; subsets are compared after sorting because their enumeration orders differ. The checks also cover empty inputs, impossible sizes, negative sizes, reusable outer calls, shallow payload identity, and preservation of the input list. They support the implementations; the state arguments above explain why the mechanisms work beyond these finite cases.

```python
from itertools import combinations, permutations as library_permutations, product

families = 0
size_cases = 0
for n in range(7):
    for items in product(range(2), repeat=n):
        families += 1
        expected_subsets = [
            chosen for r in range(n + 1)
            for chosen in combinations(items, r)
        ]
        assert sorted(subsets(items)) == sorted(expected_subsets)
        assert permutations(items) == list(library_permutations(items))
        expected_unique = sorted(set(library_permutations(items)))
        assert unique_permutations(items) == expected_unique
        for r in range(n + 2):
            size_cases += 1
            assert combinations_k(items, r) == list(combinations(items, r))

# All distinct positions exercise branching without equal-value merging.
for n in range(8):
    items = tuple(range(n))
    assert permutations(items) == list(library_permutations(items))
    assert unique_permutations(items) == permutations(items)

original = ['B', 'A', 'A']
for search in (subsets, permutations, unique_permutations):
    first = search(original)
    assert search(original) == first
    assert original == ['B', 'A', 'A']
assert combinations_k(original, 2) == [('B', 'A'), ('B', 'A'), ('A', 'A')]
assert original == ['B', 'A', 'A']

try:
    combinations_k('ABC', -1)
except ValueError:
    pass
else:
    raise AssertionError('negative r was accepted')

payload = []
selected = subsets([payload])
assert selected[1][0] is payload
payload.append('changed')
assert selected[1] == (['changed'],)  # Deliberately shallow.
assert subsets('A') == [(), ('A',)]  # No state leaked across calls.
print(f'{families} binary input families; {size_cases} size cases passed')
```

## Sources

- Jeff Erickson, [*Algorithms*, Chapter 2: Backtracking](https://jeffe.cs.illinois.edu/teaching/algorithms/book/02-backtracking.pdf), first edition, June 2019. Supports the search-tree viewpoint, sequential decisions, and rejecting infeasible partial solutions. The worked feature and stage examples, invariants, and implementation-specific cost derivations here are developed for this lesson.
- Python 3.13 documentation, [`itertools`: permutations](https://docs.python.org/3.13/library/itertools.html#itertools.permutations) and [combinations](https://docs.python.org/3.13/library/itertools.html#itertools.combinations). Supports incremental tuple enumeration, position-based identity, ordering, and result counts used by the verification oracle.
- Python 3.13 tutorial, [Data Structures: More on Lists](https://docs.python.org/3.13/tutorial/datastructures.html#more-on-lists). Supports append, pop, extend, and shallow-copy behavior used to manage and snapshot paths.
- Python 3.13 documentation, [`sys.setrecursionlimit`](https://docs.python.org/3.13/library/sys.html#sys.setrecursionlimit). Supports the interpreter recursion limit and the platform-dependent risk of setting it too high.

Verification: all six guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. The appendix covered 127 binary input families, 896 fixed-size cases, and distinct inputs of lengths zero through seven. All five source URLs returned HTTP 200; the textbook PDF was retrieved directly and its relevant text inspected, and documentation fragment anchors were checked. Roadmap numbering, relative links, ASCII diagram widths, and whitespace passed checks. All ten QA files are linked from README; existing lesson files and study checkbox states were preserved. No unresolved factual verification gaps were identified.

Verified on: 2026-12-08
