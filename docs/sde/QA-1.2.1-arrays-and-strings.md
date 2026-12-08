<a id="topic-1-2-1"></a>

# 1.2.1 Arrays/strings: two pointers, sliding window, prefix sums

A request-history endpoint must total the work recorded between two positions. It scans those records for every query. Meanwhile, another endpoint checks every pair of sorted values for a match, and a text processor repeatedly rescans substrings for duplicates. Each repeats work that a carefully maintained boundary or summary could eliminate.

This lesson develops three ways to exploit sequence structure: move two indices when ordering rules out candidates, maintain a valid contiguous window, and subtract stored cumulative totals. The central question is the same in each case: what information makes it safe to avoid scanning again?

**Scope:** only [study unit 1.2.1](README.md#topic-1-2-1). Prerequisites are [1.1.1 Complexity](QA-1.1-foundations.md#topic-1-1-1), [1.1.3 Containers](QA-1.1-foundations.md#topic-1-1-3), and [1.1.5 Sorting and slicing](QA-1.1-foundations.md#topic-1-1-5). No later study unit is assumed. The service examples are hypothetical.

**Setup:** CPython 3.13, standard library only. Copy the Python blocks in order into one file and run `python3 filename.py`, without optimization flags so assertions execute. Numeric costs assume bounded-cost integer operations. Dictionary costs use the hashing assumptions established in 1.1.3; expected linear time is not a worst-case collision guarantee. Auxiliary space excludes the input and returned output.

An **invariant** is a condition that remains true as an algorithm progresses. To justify an algorithm, establish that condition initially, show each step preserves it, and connect termination to the required answer. Pointer movement needs this argument just as much as a more complicated data structure does.


## Choose the sequence and its units

Here an array means an indexed sequence; a Python list provides the needed indexed access. A string is an immutable sequence of Unicode code points. A code point is a numbered Unicode value, which is not necessarily an entire displayed character: a letter and a combining accent can occupy separate positions. The string examples compare code points exactly and perform no linguistic normalization.

## Two pointers: discard candidates by proof

Suppose an ascending list of numbers must contain two distinct positions whose values sum to a target. Put one index at each end. If their sum is too small, the leftmost value cannot participate in any solution still under consideration: even pairing it with the largest remaining value was insufficient. Discard it. If the sum is too large, the rightmost value cannot work with any remaining value, so discard that instead.

```text
values:  1   3   4   7   9       target: 10
         L               R       1 + 9 = 10

candidate interval: [L, R]
small sum -> advance L
large sum -> decrease R
```

The invariant is that every undiscarded solution lies within the current index interval. The proof relies on sorted order; on an arbitrary list, moving a pointer this way can discard the only solution. Sorting first is an option, but costs `O(n log n)` and changes positions unless original indices are retained. Hashing offers another option, covered separately in [roadmap 1.2.2](README.md#topic-1-2-2).

## Sliding windows: maintain a valid interval

A **sliding window** maintains a contiguous interval while moving its boundaries. For the longest substring without repeated code points, keep the latest position of each code point. On seeing a repeat inside the current window, move the left boundary just beyond its previous position. Use `max` so a repeat outside the window cannot move the boundary backward. Each right position is visited once, giving expected `O(n)` time and `O(u)` auxiliary space for `u` distinct code points encountered.

A sum-based window needs a different argument. With nonnegative numbers, enlarging a window cannot decrease its sum, so repeatedly shrinking an over-budget window is safe. Negative values break that monotonic behavior. In `[4, -3]`, shrinking immediately when the budget is `2` would discard a valid length-two window whose eventual sum is `1`. “Contiguous” alone is not sufficient justification for sliding windows.

## Prefix sums: cancel shared work

**Prefix sums** store cumulative totals: `prefix[i]` is the sum of positions before `i`, with `prefix[0] = 0`. Then a half-open range `[left, right)`, including `left` and excluding `right`, sums to `prefix[right] - prefix[left]`. Every term before `left` cancels. Negative values are harmless to this identity. Building the array costs `O(n)` time and space; each valid range query then costs `O(1)` under the numeric cost model.

## Runnable implementations

The numeric functions below assume integer values and integer range boundaries. The pair function requires an ascending indexed sequence. The substring function accepts a Python string, and prefix construction can consume a finite iterable. `range_sum` expects the complete prefix array produced by `prefix_sums`.

```python
def sorted_pair(values, target):
    left, right = 0, len(values) - 1
    while left < right:
        total = values[left] + values[right]
        if total == target:
            return left, right
        if total < target:
            left += 1
        else:
            right -= 1
    return None


def longest_unique(text):
    last = {}
    left = best = 0
    for right, char in enumerate(text):
        left = max(left, last.get(char, -1) + 1)
        last[char] = right
        best = max(best, right - left + 1)
    return best


def prefix_sums(values):
    prefix = [0]
    for value in values:
        prefix.append(prefix[-1] + value)
    return prefix


def range_sum(prefix, left, right):
    if not 0 <= left <= right < len(prefix):
        raise ValueError("range must lie within the original sequence")
    return prefix[right] - prefix[left]


assert sorted_pair([], 3) is None
assert sorted_pair([3], 6) is None  # cannot reuse one position
assert sorted_pair([3, 3], 6) == (0, 1)
assert sorted_pair([-4, -1, 2, 5], 1) == (0, 3)
assert longest_unique("") == 0
assert longest_unique("abba") == 2  # left must not move backward
assert longest_unique("abcabcbb") == 3
prefix = prefix_sums([4, -3, 8])
assert range_sum(prefix, 0, 2) == 1
assert range_sum(prefix, 2, 2) == 0
assert range_sum(prefix, 1, 3) == 5
```

The pair scan is `O(n)` time and `O(1)` auxiliary space. None of these functions verifies sortedness or string normalization for you. Prefix sums also describe the sequence at construction time: changing the original values makes the stored totals stale. In a hypothetical request-history service, preserving the correct snapshot matters as much as computing the difference correctly.

## Try it yourself: find the broken boundary

Before reading the explanation, predict why replacing `max(left, ...)` with assignment in `longest_unique` fails for `"abba"`. **Explanation.** When the final `a` arrives, its old occurrence is already outside the valid window; moving left to position one would reintroduce both `b` occurrences. State remembered for lookup must still be interpreted relative to current boundaries.

## Apply the mechanism to a batch budget

A hypothetical worker groups adjacent jobs into a batch whose total size cannot exceed a budget. Job sizes are nonnegative integers, and jobs cannot be reordered or skipped inside a batch. Find the maximum number of adjacent jobs that fit. Returning zero is valid when no nonempty batch fits.

Maintain the sum of the current window. Adding a job extends the right boundary; while the sum exceeds the budget, subtract jobs from the left. Because sizes are nonnegative, any start position discarded for exceeding the budget cannot become feasible by extending the same right boundary farther. After shrinking, the window is the longest feasible window ending at this right position. The largest length encountered is therefore the answer.

```python
def longest_with_budget(sizes, budget):
    if budget < 0 or any(size < 0 for size in sizes):
        raise ValueError("budget and job sizes must be nonnegative")
    left = total = best = 0
    for right, size in enumerate(sizes):
        total += size
        while total > budget:
            total -= sizes[left]
            left += 1
        best = max(best, right - left + 1)
    return best


assert longest_with_budget([], 2) == 0
assert longest_with_budget([0, 0], 0) == 2
assert longest_with_budget([5], 2) == 0
assert longest_with_budget([2, 1, 3, 1, 1], 5) == 3
try:
    longest_with_budget([4, -3], 2)
except ValueError:
    pass
else:
    raise AssertionError("negative sizes invalidate this window proof")
```

The function requires a reusable indexed sequence, since validation scans it and shrinking reads earlier positions. Each boundary advances at most `n` times, so validation and processing together take `O(n)` time and `O(1)` auxiliary space. The inner `while` does not make the algorithm quadratic: it charges each removal to a distinct position. It validates the sign constraint, but assumes callers supply integers as stated.

Rejecting negative sizes makes a failed assumption visible instead of returning a plausible wrong answer. If the real requirement includes refunds or corrections represented by negative values, this implementation must change. Prefix sums still compute any specified range correctly, but finding the longest qualifying range then needs an additional search strategy; the prefix identity alone is not that algorithm.

Prefix sums suit a different workload: many queries over one stable batch. For values `[4, -3, 8]`, construction gives the following state:

```text
position:        0    1    2    3
prefix total:    0    4    1    9

original range [1, 3): -3 + 8
prefix[3] - prefix[1] = 9 - 4 = 5
```

Answering `q` ranges by scanning can take `O(n*q)` time; building prefix totals and answering all ranges takes `O(n+q)` under the integer cost model, using `O(n)` stored totals. A single tiny query may not justify preprocessing. Frequent updates change the trade-off: altering one original value changes every later prefix total, so this representation needs up to `O(n)` update work. More specialized data structures can support updates without rebuilding all totals, but their mechanisms belong in later lessons.

For the text example, the counted unit is a code point, not a displayed character. For example, `"e\u0301"` contains two code points representing a letter followed by an accent. Combining marks and multi-code-point symbols require a segmentation policy when the product requirement concerns user-perceived characters. The algorithm cannot infer that policy from the word “character.”

## Check the algorithms against exhaustive small cases

A **test oracle** is an independent way to compute the expected answer. Straightforward exhaustive searches are slow on large inputs but useful for short sequences: they make fewer structural assumptions than the optimized implementations. Append this block after the implementations above.

```python
from itertools import combinations_with_replacement, product

# Sorted pair search: verify existence and any returned positions.
for length in range(6):
    for values in combinations_with_replacement((-2, 0, 1, 3), length):
        for target in range(-5, 8):
            expected = any(
                values[i] + values[j] == target
                for i in range(length) for j in range(i + 1, length)
            )
            pair = sorted_pair(values, target)
            assert (pair is not None) == expected
            if pair is not None:
                i, j = pair
                assert 0 <= i < j < length
                assert values[i] + values[j] == target

# Unique substrings: compare every contiguous substring.
for length in range(7):
    for chars in product("abc", repeat=length):
        text = "".join(chars)
        expected = max(
            (right - left
             for left in range(length + 1)
             for right in range(left, length + 1)
             if len(set(text[left:right])) == right - left),
            default=0,
        )
        assert longest_unique(text) == expected

# Prefix totals: include negatives and every empty/nonempty range.
for length in range(5):
    for values in product((-2, 0, 3), repeat=length):
        prefix = prefix_sums(values)
        for left in range(length + 1):
            for right in range(left, length + 1):
                assert range_sum(prefix, left, right) == sum(values[left:right])

# Budget windows: compare with all contiguous ranges.
for length in range(6):
    for sizes in product((0, 1, 3), repeat=length):
        for budget in range(5):
            expected = max(
                right - left
                for left in range(length + 1)
                for right in range(left, length + 1)
                if sum(sizes[left:right]) <= budget
            )
            assert longest_with_budget(sizes, budget) == expected

for left, right in ((-1, 1), (2, 1), (0, 4)):
    try:
        range_sum(prefix_sums([1, 2, 3]), left, right)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid range must fail")
```

The pair checks cover duplicates and distinct-index requirements; substring checks include repeats both inside and outside the current window. Prefix checks test cancellation with negatives, while budget checks test zeros, oversize individual jobs, and empty ranges. These finite experiments support the implementation; the invariants explain why it works beyond the tested sizes. They are not performance benchmarks.

## Closing thought

A boundary is useful only when moving it has a proof. Sorted order, a valid-window condition, and cumulative cancellation each supply a different proof, so choose the mechanism from the requirement rather than from the appearance of the input.

## Sources

- [Python 3.13: Built-in Types — Text Sequence Type, str](https://docs.python.org/3.13/library/stdtypes.html#text-sequence-type-str) — strings as immutable sequences of Unicode code points, sequence indexing, and slicing semantics. Operation-cost assumptions are inherited from the linked foundations lesson.
- [Python 3.13: itertools.accumulate](https://docs.python.org/3.13/library/itertools.html#itertools.accumulate) — cumulative totals and the initial-value convention; the explicit prefix implementation makes those totals available for indexed subtraction.
- [Unicode Standard Annex #29: Grapheme Cluster Boundaries](https://www.unicode.org/reports/tr29/#Grapheme_Cluster_Boundaries) — the distinction between code points and user-perceived characters. No segmentation library or Unicode-version-specific segmentation result is assumed here.

Verification evidence: all three Python blocks were executed in order with assertions enabled on CPython 3.13.11. The examples, exhaustive small-input comparisons, and invalid-range checks passed. Relative links, roadmap references, ASCII diagram widths, and source documents were checked. No timing or memory measurements are claimed.

Verified on: 2026-12-08
