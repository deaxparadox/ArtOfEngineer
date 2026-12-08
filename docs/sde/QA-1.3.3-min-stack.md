<a id="topic-1-3-3"></a>

# 1.3.3 Min-stack

A search routine keeps scores along its current path. It adds a score when it explores another choice and removes that score when it backtracks. The routine also needs the smallest score still on the path. Scanning the whole path after every change works, but repeatedly rediscovers information that was already known one step earlier.

Keeping one variable named `smallest` looks like the obvious fix. Pushing a smaller value updates it easily. Popping that value is harder: what was the minimum before it arrived? A min-stack saves just enough history to answer that question without rescanning.

**Scope:** only [study unit 1.3.3](README.md#topic-1-3-3), min-stack design and its correctness. Prerequisites are [1.2.3 Stack behavior](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), [1.2.9 Backtracking](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9), and [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2). We rely on last-in-first-out removal and explain the extra information needed for minimum queries. The search example is hypothetical; no external system or benchmark is implied.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled; partial sketches use `text` fences. The later complete reference includes both implementations and has no dependency on earlier blocks. Pushed values must be exact Python integers; Boolean and other types are rejected before changing state. Operations are single-threaded and non-reentrant. Memory-allocation failure recovery is outside the teaching implementations' guarantee. Initial complexity counts assume bounded-cost integer comparisons; arbitrary-size integers are discussed later.

## 1.3.3.1 Specify the extra question, not a different removal order

A stack pushes and pops at its top, removing the most recently pushed item first. A **min-stack** adds a query for the smallest value anywhere in that stack while preserving the usual removal order. It is not a priority queue: `pop()` still removes the top, even when some deeper value is smaller.

| Operation | Behavior |
| --- | --- |
| `push(value)` | Add one value at the top; return `None` |
| `pop()` | Remove and return the top value |
| `top()` | Return the top value without removing it |
| `minimum()` | Return the smallest retained value without removing it |
| `len(stack)` | Return the number of retained values |

On an empty stack, `pop`, `top`, and `minimum` raise `IndexError`. Zero and negative integers are valid values, so zero cannot stand for an empty result. Choosing an exception also avoids an invented minimum for the empty set.

Start with a list that directly stores the values, bottom on the left and top on the right:

```python
values = [5, 2, 2, 4]
assert values[-1] == 4
assert min(values) == 2
assert values.pop() == 4
assert values.pop() == 2
assert values == [5, 2]
assert min(values) == 2
```

After removing the second copy of two, the earlier two still makes the minimum two. Only after removing that earlier copy should it return to five. The stack order matters just as much as the smallest value.

A `min(values)` call inspects the retained values to find the minimum, taking O(`n`) comparisons for `n` entries. Pushing `n` values and asking for the minimum after every push can therefore perform `1 + 2 + ... + n` inspected elements, giving Theta(`n**2`) total work. Theta means matching asymptotic upper and lower bounds. The stack operations themselves did not require that repeated search.

**Try it:** for values `[5,2,4]`, what should `top`, `minimum`, and `pop` return, in that order?

**Answer:** four, two, and four. The minimum query observes the stack and leaves its order untouched. A solution that pops two has implemented a different data structure.

## 1.3.3.2 Save the answer for every depth

Before pushing four onto `[5,2,2]`, the minimum is already two. Adding four makes the new minimum `min(2,4)`, still two. Before pushing the first two onto `[5]`, the old minimum was five; the new answer became two. That older five remains useful because popping back to depth one must restore it.

Store a pair for each pushed value: `(value, minimum_through_this_entry)`. The second component is the minimum of the prefix from the bottom through this entry. A **prefix** here means the first one, two, or more stack entries, not a range chosen arbitrarily.

```text
push sequence: 5, 2, 2, 4

bottom                               top
(5,5) -> (2,2) -> (2,2) -> (4,2)
 value    value    value    value
 minimum through each entry is the second component
```

Each pair is an immutable tuple. Popping the final pair removes four and its saved summary together, exposing the answer for the previous depth. Popping the next pair removes one occurrence of two, but the exposed pair still records minimum two. Popping that pair finally exposes `(5,5)`.

```text
operation   stored pairs                         minimum
push 5      [(5,5)]                               5
push 2      [(5,5), (2,2)]                        2
push 2      [(5,5), (2,2), (2,2)]                 2
push 4      [(5,5), (2,2), (2,2), (4,2)]          2
pop -> 4    [(5,5), (2,2), (2,2)]                 2
pop -> 2    [(5,5), (2,2)]                        2
pop -> 2    [(5,5)]                               5
```

We have not found an inverse of the `min` operation. Knowing only the current minimum and the value being removed cannot generally recover the old minimum: both `[5,2]` and `[9,2]` have current minimum two and remove two, yet their next minima differ. We preserve the old answer instead of attempting to reconstruct information that a single scalar discarded.

The push logic, shown as a partial method sketch, uses the old top's summary before adding anything:

```text
if the stack is empty:
    new_minimum = value
else:
    new_minimum = min(value, old_top.minimum)
append (value, new_minimum)
```

For empty input, the first value supplies both components. Otherwise, one comparison extends the existing summary. There is no need to update older pairs: their prefix contents have not changed.

```python
class MinStack:
    def __init__(self):
        self._entries = []

    def __len__(self):
        return len(self._entries)

    def push(self, value):
        if type(value) is not int:
            raise TypeError('value must be an integer')
        smallest = value if not self._entries else min(value, self._entries[-1][1])
        self._entries.append((value, smallest))

    def pop(self):
        if not self._entries:
            raise IndexError('pop from empty min-stack')
        return self._entries.pop()[0]

    def top(self):
        if not self._entries:
            raise IndexError('top from empty min-stack')
        return self._entries[-1][0]

    def minimum(self):
        if not self._entries:
            raise IndexError('minimum of empty min-stack')
        return self._entries[-1][1]

stack = MinStack()
for value in (5, 2, 2, 4):
    stack.push(value)
assert stack.top() == 4 and stack.minimum() == 2
assert stack.pop() == 4 and stack.minimum() == 2
assert stack.pop() == 2 and stack.minimum() == 2
assert stack.pop() == 2 and stack.minimum() == 5
```

`self._entries[-1]` accesses the last pair. Component zero is the pushed value; component one is the saved minimum. `list.pop()` returns the pair it removed, and `[0]` extracts the value that our public `pop` promises. `__len__` connects `len(stack)` to the retained count. The exact type check intentionally rejects `True`, even though Python treats Boolean values as integer subclasses.

The implementation computes its new pair before appending it. With the documented integer inputs, comparing values cannot invoke a user-defined ordering callback. Internal storage is private by convention: changing `_entries` directly would bypass the invariant and void the result guarantee.

### Why the saved summary remains correct

At every index `i`, the second component equals the minimum of all value components at indices zero through `i`. This is the **representation invariant**, a statement that must hold after every completed operation.

An empty stack satisfies it because there are no entries. A first push stores the only value as the minimum. Every later push combines the minimum of the old prefix with the new value, which gives exactly the new prefix minimum; all older pairs stay correct. A pop removes only the final pair, so every remaining prefix and its summary are unchanged. Therefore the final pair, whenever present, always supplies the whole stack's minimum.

Equal values require no special branch in this design. Every depth stores its own correct answer, even when several neighboring answers are the same. Empty queries raise before mutation, and `top` and `minimum` never change state.

**Try it:** after pushing `4,-1,3,-1`, what minima should be observed while repeatedly popping until empty?

**Answer:** before any pop the minimum is minus one. After removing the top minus one it is still minus one; after removing three it is still minus one; after removing the earlier minus one it becomes four. Removing four leaves an empty stack, whose minimum query must raise instead of returning a stale four.

## 1.3.3.3 Keep only new minimum events, but retain equal ones

The pair design repeats the minimum at every depth. If we push `5,8,9,10`, the summary five appears four times. We can instead keep the ordinary value stack and a second stack recording only values that establish a new or equal minimum.

For `5,2,2,4`, the value stack and auxiliary minimum stack evolve as follows. The auxiliary stack's top is always the current minimum.

```text
operation    values bottom -> top    minimum events
push 5       [5]                     [5]
push 2       [5,2]                   [5,2]
push 2       [5,2,2]                 [5,2,2]
push 4       [5,2,2,4]               [5,2,2]
pop 4        [5,2,2]                 [5,2,2]
pop 2        [5,2]                   [5,2]
pop 2        [5]                     [5]
```

The condition on push must be `value <= current_minimum`, not merely `<`. Otherwise the second two would create no auxiliary record. Popping it would remove the only recorded two even though another two remained in the value stack, leaving an incorrect minimum five.

On pop, first obtain the top data value. If it equals the auxiliary top, remove one minimum record too. If it is larger, leave the minimum history alone. A larger top cannot be responsible for the current minimum, so removing it changes no minimum event.

The partial push decision is:

```text
record_minimum = no minimum events or value <= minimum top
append value to the data stack
if record_minimum:
    append value to the minimum-event stack
```

Compute the decision from the old auxiliary state before extending the stacks. This formulation also makes the first push's behavior explicit.

```python
class SparseMinStack:
    def __init__(self):
        self._values = []
        self._mins = []

    def __len__(self):
        return len(self._values)

    def push(self, value):
        if type(value) is not int:
            raise TypeError('value must be an integer')
        record_minimum = not self._mins or value <= self._mins[-1]
        self._values.append(value)
        if record_minimum:
            self._mins.append(value)

    def pop(self):
        if not self._values:
            raise IndexError('pop from empty min-stack')
        value = self._values.pop()
        if value == self._mins[-1]:
            self._mins.pop()
        return value

    def top(self):
        if not self._values:
            raise IndexError('top from empty min-stack')
        return self._values[-1]

    def minimum(self):
        if not self._values:
            raise IndexError('minimum of empty min-stack')
        return self._mins[-1]

sparse = SparseMinStack()
for value in (5, 2, 2, 4):
    sparse.push(value)
assert sparse._mins == [5, 2, 2]
assert sparse.pop() == 4 and sparse.minimum() == 2
assert sparse.pop() == 2 and sparse.minimum() == 2
assert sparse.pop() == 2 and sparse.minimum() == 5
```

The auxiliary records are nonincreasing from bottom to top: each new record is no greater than the previous one. More precisely, they are exactly the data entries that were new or equal prefix minima while scanning the current stack from its bottom. That stronger statement explains which records must disappear when data is popped. Removing the top event removes one auxiliary record; removing any other top value leaves those events intact.

This can save auxiliary references when most pushes exceed the current minimum. It does not guarantee sublinear extra space. A decreasing sequence records every push, and an all-equal sequence does too. Worst-case additional storage remains O(`n`). The pair design often has a simpler invariant and one container to update; the sparse design has fewer summaries on some inputs but two containers to keep consistent.

**Try it:** how could the sparse design avoid storing a separate event for every repeated minimum without losing correctness?

**Answer:** store an occurrence count alongside each distinct active minimum event. Pushing a value equal to the current minimum increments that count; popping it decrements the count and removes the event only when the count reaches zero. This requires carefully distinguishing equal-minimum pushes from new strictly smaller minima. It saves records for repeats but still needs O(`n`) records for a strictly decreasing input, so it does not improve the worst-case space bound.

## 1.3.3.4 State the Python performance guarantee accurately

Both implementations perform a bounded number of comparisons, endpoint accesses, and endpoint list operations per public call. The minimum query itself reads one saved integer reference, taking O(1) structural time. `top` and `len` also take O(1) structural time. No query scans retained entries.

Python lists use resizable storage. An append can allocate a larger underlying array and copy references; a pop can encounter a shrink. CPython's proportional over-allocation supports constant amortized endpoint-update cost over operation sequences, as covered in [1.1.2](QA-1.1-foundations.md#topic-1-1-2). Thus `push` and `pop` here are O(1) **amortized** under bounded-cost comparisons, not a promise that every individual call has identical latency or never reallocates. The min-stack augmentation adds a constant amount of work to the underlying stack operations.

A linked-node implementation can put the value, prefix minimum, and next reference in each node, making push and pop change a fixed number of references without resizing a list. That changes the representation and allocation pattern, but still does not establish a real-time wall-clock guarantee in Python. Memory allocation, runtime scheduling, and the surrounding execution environment remain outside the abstract operation count.

The pair stack stores `n` values and `n` minimum references, together with tuple and list overhead. Repeated summaries can refer to the same immutable integer; this is not necessarily a deep copy of the integer's digits at each depth. The sparse version stores `n` values and up to `n` minimum references in two lists. Both use O(`n`) space in the number of entries. For integers with very large bit lengths, retained digit storage and comparison costs also matter; comparisons are not universally constant-time in numeric size.

An arithmetic encoding sometimes replaces explicit minimum records with formulas such as storing `2*x-old_min` for a new minimum `x`. With `old_min=5` and `x=2`, that encoded value is minus one, below the new minimum; decoding must recover both the original value and the former minimum on pop. This is an alternative algorithm with a different proof obligation, not the implementation above. Fixed-width arithmetic can overflow, and Python's growing integers can require additional bits. A constant number of named variables alone does not demonstrate a constant bit budget or make the scheme easier to maintain. Prefer the explicit saved-summary design unless those trade-offs serve a real constraint.

## 1.3.3.5 Understand why the history trick fits a stack

The saved minima are correct because removal happens at the same end where new summaries are attached. Each pop restores an earlier prefix exactly. Arbitrary deletion would invalidate summaries above the deleted entry; modifying an older value in place would do the same. Neither operation belongs to this interface.

A queue removes from the other end. If values arrive as `2,5,4`, removing the oldest two should leave minimum four, but a prefix-minimum history attached to the newest end does not directly provide that new suffix answer. A minimum queue needs its own construction, such as combining two augmented stacks; that extension must account for transfers and their amortized work rather than inheriting this stack's proof unchanged.

Do not confuse the sparse auxiliary history with the next-greater monotonic stack in [1.2.3](QA-1.2.3-stacks-and-queues.md#topic-1-2-3). That earlier algorithm discards candidates when it can prove their pending answers have been settled. A min-stack must preserve every pushed value until its own top removal occurs. Sharing an ordering property does not make their mutation rules interchangeable.

The same saved-summary idea extends to other prefix aggregates, meaning summaries formed by combining all values in a prefix. For a maximum stack, store the greatest value through each entry. A stack tracking both extremes stores both. For a running sum, save the sum through each depth if that history serves the interface; integer addition has its own numeric-size cost. The useful pattern is to preserve the old summary alongside the new state when it cannot be recovered cheaply after removal.

In the hypothetical search routine, this supports cheap observations along the **current** exploration path. It does not report the smallest value ever visited across abandoned branches, nor the minimum of all concurrently active searches. Each independent path needs appropriately owned state. The classes make no database updates, perform no external I/O, and provide no transaction rollback for outside effects.

Concurrent calls can also violate the relationship between data and summaries, especially when two lists are updated separately. A shared-instance design needs synchronization around the entire logical operation. Even with correct synchronization, applications should bound input depth and value size where requests can consume untrusted amounts of memory. Empty-stack errors and invalid-value errors are explicit contract failures; the cache lessons' eviction policies do not apply to this stack because silently discarding older values would change which later pops are valid.

**Independent exercise:** extend the pair design with `maximum()` while keeping the same push/pop order. What should a stored entry contain, and what state must pop update? Test your reasoning with `3,1,3`.

**Solution:** store `(value, minimum_through_entry, maximum_through_entry)`. On push, combine the old saved minimum and maximum with the new value; for the first entry, both equal that value. Pop removes the entire triple, automatically exposing both older summaries. For `3,1,3`, entries are `(3,3,3), (1,1,3), (3,1,3)`. Popping the final three leaves minimum one and maximum three; popping one leaves both extremes at three. No scan or inverse operation is needed, and duplicate extremes remain correct because each depth carries its own summary.

## Complete runnable reference

This block repeats both constructed implementations with focused checks. Save it as a Python file and run it with Python 3.13 and assertions enabled. It requires no earlier block or third-party package.

```python
class MinStack:
    def __init__(self):
        self._entries = []

    def __len__(self):
        return len(self._entries)

    def push(self, value):
        if type(value) is not int:
            raise TypeError('value must be an integer')
        smallest = value if not self._entries else min(value, self._entries[-1][1])
        self._entries.append((value, smallest))

    def pop(self):
        if not self._entries:
            raise IndexError('pop from empty min-stack')
        return self._entries.pop()[0]

    def top(self):
        if not self._entries:
            raise IndexError('top from empty min-stack')
        return self._entries[-1][0]

    def minimum(self):
        if not self._entries:
            raise IndexError('minimum of empty min-stack')
        return self._entries[-1][1]


class SparseMinStack:
    def __init__(self):
        self._values = []
        self._mins = []

    def __len__(self):
        return len(self._values)

    def push(self, value):
        if type(value) is not int:
            raise TypeError('value must be an integer')
        record_minimum = not self._mins or value <= self._mins[-1]
        self._values.append(value)
        if record_minimum:
            self._mins.append(value)

    def pop(self):
        if not self._values:
            raise IndexError('pop from empty min-stack')
        value = self._values.pop()
        if value == self._mins[-1]:
            self._mins.pop()
        return value

    def top(self):
        if not self._values:
            raise IndexError('top from empty min-stack')
        return self._values[-1]

    def minimum(self):
        if not self._values:
            raise IndexError('minimum of empty min-stack')
        return self._mins[-1]

for stack_type in (MinStack, SparseMinStack):
    stack = stack_type()
    for value in (5, 2, 2, 4):
        stack.push(value)
    assert stack.top() == 4 and stack.minimum() == 2
    assert stack.pop() == 4 and stack.minimum() == 2
    assert stack.pop() == 2 and stack.minimum() == 2
    assert stack.pop() == 2 and stack.minimum() == 5
    assert stack.pop() == 5 and len(stack) == 0
```

## Closing thought

A pop cannot recover a minimum that the representation forgot. Saving the right answer at each depth turns removal into restoration, and the same idea becomes useful whenever a changing structure returns to an earlier state.

## Appendix: model and invariant verification

Run this block after the complete reference. A plain Python list is the independent behavioral model, with `min` used only in the oracle. After every operation, checks compare returned values, empty errors, and both representations' internal summaries. Exhaustive short sequences exercise interleaved pushes and removals, not just push-then-drain examples.

```python
from itertools import product


def check_state(stack, values):
    assert len(stack) == len(values)
    if isinstance(stack, MinStack):
        expected = [(value, min(values[:i + 1]))
                    for i, value in enumerate(values)]
        assert stack._entries == expected
    else:
        assert stack._values == values
        events = []
        for value in values:
            if not events or value <= events[-1]:
                events.append(value)
        assert stack._mins == events


operations = [('push', value) for value in (-1, 0, 2)]
operations += [('pop', None), ('top', None), ('minimum', None)]
sequences = 0
steps = 0
for length in range(7):
    for sequence in product(operations, repeat=length):
        sequences += 1
        stacks = [MinStack(), SparseMinStack()]
        values = []
        for kind, value in sequence:
            steps += 1
            if kind == 'push':
                values.append(value)
                for stack in stacks:
                    assert stack.push(value) is None
            else:
                if not values:
                    expected = ('error', {
                        'pop': 'pop from empty min-stack',
                        'top': 'top from empty min-stack',
                        'minimum': 'minimum of empty min-stack',
                    }[kind])
                elif kind == 'pop':
                    expected = ('value', values.pop())
                elif kind == 'top':
                    expected = ('value', values[-1])
                else:
                    expected = ('value', min(values))
                for stack in stacks:
                    try:
                        actual = ('value', getattr(stack, kind)())
                    except IndexError as error:
                        actual = ('error', str(error))
                    assert actual == expected
            for stack in stacks:
                check_state(stack, values)

for stack_type in (MinStack, SparseMinStack):
    stack = stack_type()
    stack.push(5)
    for bad in (None, True, 1.5, '2'):
        try:
            stack.push(bad)
        except TypeError:
            pass
        else:
            raise AssertionError('non-integer value accepted')
        check_state(stack, [5])
    assert stack.pop() == 5
    large = 1 << 200
    for value in (large, -large, -large, 0):
        stack.push(value)
    assert stack.pop() == 0 and stack.minimum() == -large
    assert stack.pop() == -large and stack.minimum() == -large
    assert stack.pop() == -large and stack.minimum() == large
    assert stack.pop() == large and len(stack) == 0

print(f'{sequences} operation sequences; {steps} model steps passed')
```

The oracle deliberately uses scans and slices to make the expected summary inspectable; its cost is not attributed to the min-stack methods. The exhaustive alphabet includes duplicate minima, negative values, zero, and empty operations. Large-integer checks confirm correctness beyond fixed machine widths without claiming constant comparison cost. Concurrency and allocation-failure behavior are not tested or promised.

## Sources

- Python 3.13 tutorial, [Data Structures: Using Lists as Stacks](https://docs.python.org/3.13/tutorial/datastructures.html#using-lists-as-stacks). Supports list-end push/pop behavior and the underlying last-in-first-out representation.
- Brown University, [CS 16, Spring 2020: Optional Homework 2 Solutions](https://cs.brown.edu/courses/cs016/static/files/assignments/optional_sol/optional_hw2_sol.pdf), minimum-stack problem and solution. Supports the auxiliary minimum-stack construction, including equal-minimum handling on push and synchronized removal on pop.
- CPython [3.13.11 `Objects/listobject.c`](https://github.com/python/cpython/blob/v3.13.11/Objects/listobject.c), `list_resize` and list endpoint operations. Supports proportional list over-allocation, resizing, and why the Python implementations' update guarantee is amortized rather than an unconditional no-resize bound.

Verification: all three guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. The appendix checked 55,987 operation sequences and 324,726 model steps against both implementations, validating internal summaries after every step. Checks covered duplicate minima, negative and zero values, interleaved pushes and pops, empty-operation errors, rejected non-integer pushes without mutation, and large integers. All three source URLs returned HTTP 200; the Brown solution and CPython resizing discussion were inspected, and the documentation fragment anchor was checked. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All sixteen QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. Concurrency and memory-allocation-failure recovery were not tested or promised; no application backend or UI was changed.

Verified on: 2026-12-08
