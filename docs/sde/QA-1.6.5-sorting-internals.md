<a id="topic-1-6-5"></a>

# 1.6.5 Sorting internals

Two records have the same priority. Yesterday's arrival order should decide which appears first, but a new sorting implementation reverses them. The output priorities are correctly ordered; the application still behaves incorrectly. Sorting has preserved one property and lost another.

A second surprise appears in profiling: sorting an already ordered batch can require far less comparison work than sorting a shuffled batch of the same size. Understanding both observations requires looking below the API at how elements move, how sorted pieces are combined, and which existing order the implementation notices.

**Scope:** only [study unit 1.6.5](README.md#topic-1-6-5): stable insertion and merge mechanisms, comparison-sort bounds, CPython's adaptive run-based sorting, key caching, merge scheduling, and practical alternatives and failure boundaries. Two teaching implementations expose the mechanisms; they are not replacements for Python's built-in sort.

**Prerequisites:** [1.1.5 Sorting APIs and key functions](QA-1.1-foundations.md#topic-1-1-5), [1.1.1 Complexity](QA-1.1-foundations.md#topic-1-1-1), [1.2.7 Binary search](QA-1.2.7-binary-search.md#topic-1-2-7), and [1.2.8 Heaps](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8). We assume Python lists, tuples, iterables, and basic classes. We explain runs, stability decisions, merge passes, and adaptive behavior before relying on them.

**Setup and version boundary:** executable examples use CPython 3.13.11, standard library only. Public behavior is checked against Python 3.13 documentation; implementation details are pinned to the CPython v3.13.11 source. The foundations page separately discusses Python 3.14 and pins its source claims to v3.14.0; this page does not imply the interpreter used here is 3.14 or that every Python implementation shares CPython's internals. Partial fragments use `text` fences. The full reference is self-contained, and appendix checks use its definitions.

The teaching functions consume a finite iterable and return a new ascending list. Optional keys are computed once per consumed item during a successful call. Keys must support a consistent ordering through `<`; comparisons and key extraction must not mutate or reenter the input/algorithm. NaN-like inconsistent orders and resource exhaustion are outside the guarantees. Records are returned by reference. No service, UI, external model, or concurrent mutation is involved.

## 1.6.5.1 Define sortedness and stability separately

An ascending result has no later key that should precede an earlier one. **Stability** additionally preserves the input's relative order among records whose keys are equivalent under the ordering. With a consistent strict order, equivalence means neither key is less than the other; it need not require a user-defined equality method.

Use records labeled by arrival, with numeric priority:

```text
input:          2:A   1:B   2:C   1:D
stable result:  1:B   1:D   2:A   2:C
```

The letters are payload labels, not secondary sorting keys. B must remain before D, and A before C. A tuple key such as `(priority, label)` would define another ordering rather than demonstrate stability by priority alone.

Python's built-in `sorted` and `list.sort` are stable, including when `reverse=True`. The earlier API lesson explains their return and mutation conventions. Here we ask which local decisions make stability survive a complete algorithm.

A common shortcut fails: ascending stable sort followed by reversing the entire output reverses equal-key groups too. Descending *stable* sorting is not the same as reversing an ascending stable result. We will test that distinction with the built-in API rather than silently add reverse support to the ascending teaching functions.

**Try it:** if two records have equal priority and incomparable dictionary payloads, must a priority sort compare their payloads to break the tie?

**Answer:** no. A stable key-based sort can preserve arrival order without inspecting either payload. Comparing whole `(key, payload)` tuples accidentally adds a payload-comparison requirement and can raise an error on an otherwise valid input.

## 1.6.5.2 Insert one record into a sorted prefix

Begin with a workable approach: keep the prefix already processed in order, then insert the next record into its correct position. Save that next record, shift larger predecessors one position to the right, and place the saved record into the resulting gap. This is **insertion sort**.

Trace the four records:

```text
processed record   state after insertion
2:A                2:A
1:B                1:B   2:A
2:C                1:B   2:A   2:C
1:D                1:B   1:D   2:A   2:C
```

For D, save `1:D`, shift `2:C` from position two to three, then shift `2:A` from one to two. Stop at `1:B`: D is not strictly smaller than B, so B stays before D. Place D at position one.

The decisive partial loop is:

```text
entry = data[index]
position = index
while position > 0 and entry[0] < data[position - 1][0]:
    data[position] = data[position - 1]
    position -= 1
data[position] = entry
```

Each `data` entry stores `(cached_key, record)`. The comparison explicitly uses only the key at index zero. We shift references, not copies of record objects. Saving `entry` first protects it from being overwritten while its predecessors move.

If the condition instead moved equal predecessors too, a newly arriving equal-key record would cross earlier ones and break stability. Strictly moving only larger predecessors preserves the input order of ties. Before each insertion the processed prefix is stably sorted; inserting this way extends that invariant by one item.

Already ordered input requires a short check per new record and no shifts, so this implementation has linear best-case work under bounded key/comparison costs. Reverse-ordered distinct input shifts one record past every earlier record: `1 + 2 + ... + (n-1)` shifts, a quadratic total. A binary search could reduce position-finding comparisons, but shifting the same references would still cost quadratic work in that worst case. Comparison count and movement count are different resources.

## 1.6.5.3 Merge two sorted pieces without reordering ties

Insertion repeatedly moves a growing prefix. Another approach sorts smaller contiguous pieces and combines them. A **merge** compares the first unconsumed key from each sorted piece and emits the one that belongs next.

After sorting the first and second halves of our input, merge `[1:B,2:A]` with `[1:D,2:C]`:

```text
left front   right front   choose   output
1:B          1:D           left     1:B
2:A          1:D           right    1:B  1:D
2:A          2:C           left     1:B  1:D  2:A
empty        2:C           tail     1:B  1:D  2:A  2:C
```

On equal keys, choose the left record because its piece came earlier in the original input. Assuming each piece was already stable, this preserves ties both within pieces and across their boundary.

To require only `<`, phrase the choice as:

```text
if right_key < left_key:
    take from right
else:
    take from left
```

The `else` includes equivalence. Writing `left_key <= right_key` can be correct for ordinary numbers, but unnecessarily requires a `<=` method from custom key objects. The teaching implementation uses only the operation its contract requires.

Each choice consumes one entry, and once one piece is empty the other tail can be copied directly. Merging a total of k records takes O(k) structural work and cannot lose or duplicate a record if every consumed entry is written once.

Build a **bottom-up merge sort** by starting with width-one pieces, merging adjacent pieces into width-two pieces, then width-four pieces, and so on. Every singleton is already sorted. After each pass, each resulting piece is a stable sort of its original contiguous segment.

```text
width 1: [2:A] [1:B] [2:C] [1:D]
width 2: [1:B 2:A]   [1:D 2:C]
width 4: [1:B 1:D 2:A 2:C]
```

There are O(log n) merge passes for n records, each processing O(n) entries. The worst-case bound is O(n log n) structural work. This simple version does not discover pre-existing long runs, so it still performs its scheduled passes on sorted input. It uses an O(n) scratch array and returns a new list.

**Try it:** if the merge chooses the right record whenever keys tie, can individually stable halves rescue the final result?

**Answer:** no. In the first row above, D would cross B. Stability must survive the merge boundary, not merely hold inside each input piece.

## 1.6.5.4 Construct runnable algorithms from those decisions

Compute each key before moving entries and store it beside its record. Neither teaching function sorts those pairs through ordinary tuple comparison; every consequential comparison selects the cached key explicitly. This both avoids recomputing keys and prevents payload comparisons on ties.

In merge sort, `start`, `middle`, and `end` delimit two half-open segments: `[start,middle)` and `[middle,end)`. Half-open means the first index is included and the last excluded. Index `left` consumes the first segment; `right` consumes the second; `out` selects the next scratch position. `min` clips incomplete pieces at the end of the list. Copying both possible tails ensures every position in the pass is written, even when the last piece has no right partner.

At the end of a pass, swap the data and scratch names. The completed scratch becomes the next pass's input; the old array becomes reusable output storage. Doubling width progresses until one piece covers the whole input. This design avoids recursive calls and repeated sublist slicing.

Save the complete reference as `sorting_internals.py`, then run `python3 sorting_internals.py`.

```python
import unittest


def stable_insertion_sort(items, key=None):
    key_function = (lambda item: item) if key is None else key
    data = [(key_function(item), item) for item in items]
    for index in range(1, len(data)):
        entry = data[index]
        position = index
        while position > 0 and entry[0] < data[position - 1][0]:
            data[position] = data[position - 1]
            position -= 1
        data[position] = entry
    return [item for _, item in data]


def stable_merge_sort(items, key=None):
    key_function = (lambda item: item) if key is None else key
    data = [(key_function(item), item) for item in items]
    size = len(data)
    scratch = [None] * size
    width = 1
    while width < size:
        for start in range(0, size, 2 * width):
            middle = min(start + width, size)
            end = min(start + 2 * width, size)
            left, right, out = start, middle, start
            while left < middle and right < end:
                if data[right][0] < data[left][0]:
                    scratch[out] = data[right]
                    right += 1
                else:
                    scratch[out] = data[left]
                    left += 1
                out += 1
            while left < middle:
                scratch[out] = data[left]
                left += 1
                out += 1
            while right < end:
                scratch[out] = data[right]
                right += 1
                out += 1
        data, scratch = scratch, data
        width *= 2
    return [item for _, item in data]


class LTOnly:
    def __init__(self, value):
        self.value = value

    def __lt__(self, other):
        return self.value < other.value

    def __le__(self, other):
        raise AssertionError("the sort must not require <=")


class SortingTests(unittest.TestCase):
    def test_basic_shapes(self):
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            for values in ([], [1], [1, 2, 3], [3, 2, 1],
                           [2, 1, 2, 0, -1], [5] * 7):
                with self.subTest(algorithm=algorithm.__name__, values=values):
                    self.assertEqual(algorithm(values), sorted(values))

    def test_stable_worked_records(self):
        records = [(2, "A"), (1, "B"), (2, "C"), (1, "D")]
        expected = [(1, "B"), (1, "D"), (2, "A"), (2, "C")]
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            self.assertEqual(algorithm(records, key=lambda pair: pair[0]),
                             expected)

    def test_keys_once_and_generator_input(self):
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            calls = []
            records = [(2, "A"), (1, "B"), (2, "C")]
            def extract(record):
                calls.append(record[1])
                return record[0]
            result = algorithm(iter(records), key=extract)
            self.assertEqual(calls, ["A", "B", "C"])
            self.assertEqual(result, [records[1], records[0], records[2]])

    def test_only_less_than_and_no_payload_comparison(self):
        records = [{"rank": 2}, {"rank": 1}, {"rank": 2}]
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            result = algorithm(records, key=lambda item: LTOnly(item["rank"]))
            self.assertIs(result[0], records[1])
            self.assertIs(result[1], records[0])
            self.assertIs(result[2], records[2])

    def test_original_order_and_shared_record_identity(self):
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            first = {"rank": 2, "notes": []}
            second = {"rank": 1, "notes": []}
            records = [first, second]
            result = algorithm(records, key=lambda item: item["rank"])
            self.assertIs(records[0], first)
            self.assertIs(result[0], second)
            result[0]["notes"].append("shared")
            self.assertEqual(second["notes"], ["shared"])

    def test_key_failure_preserves_input_list_order(self):
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            records = [3, 1, 2]
            def extract(value):
                if value == 2:
                    raise ValueError("bad record")
                return value
            with self.assertRaises(ValueError):
                algorithm(records, key=extract)
            self.assertEqual(records, [3, 1, 2])

    def test_builtin_reverse_preserves_tie_order(self):
        records = [(2, "A"), (1, "B"), (2, "C"), (1, "D")]
        expected = [(2, "A"), (2, "C"), (1, "B"), (1, "D")]
        self.assertEqual(sorted(records, key=lambda pair: pair[0], reverse=True),
                         expected)
        wrong = list(reversed(sorted(records, key=lambda pair: pair[0])))
        self.assertNotEqual(wrong, expected)

    def test_builtin_key_calls_and_api_return(self):
        records = [3, 1, 2]
        calls = []
        result = records.sort(key=lambda value: calls.append(value) or value)
        self.assertIsNone(result)
        self.assertEqual(calls, [3, 1, 2])
        self.assertEqual(records, [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`; elapsed time and formatting may vary. The key-failure test is about these out-of-place teaching functions and a non-mutating callback. It is not a promise that a failed built-in in-place sort restores its original order, or that callback side effects can be undone.

## 1.6.5.5 Let existing order become work already completed

CPython's list sort is a stable, adaptive, natural merge sort traditionally called Timsort. **Adaptive** means it can exploit structure already present; **natural** means it discovers ordered stretches in the input instead of starting exclusively from singleton pieces. Such a stretch is a **run**.

In the pinned v3.13.11 implementation, the main loop identifies the next run, normalizes descending order into ascending order, extends short runs using stable binary insertion sort, and schedules adjacent merges. This combines the mechanisms we have just built while adding implementation decisions our teaching functions deliberately omit.

Conceptually, `[1,2,7,3,4,9,0,5,8]` contains ascending stretches `[1,2,7]`, `[3,4,9]`, and `[0,5,8]`. These illustrate available order, not the actual run stack produced for that tiny input: short-run extension can combine those boundaries before merging. Do not infer a full built-in execution trace merely by drawing visible monotonic segments.

Already ascending input may form one run, avoiding merge passes. A descending run can be reversed, but stability constrains that operation. Naively reversing `5:A,5:B,3:C` produces `3:C,5:B,5:A`, reversing the equal fives.

Older descriptions often solve this by recognizing only strictly decreasing runs for reversal. The pinned source handles non-increasing runs too: it reverses equal-key subruns during detection, then reverses the complete run. The two reversals restore the original tie order. For this example:

```text
original:               5:A  5:B  3:C
reverse equal block:    5:B  5:A  3:C
reverse whole run:      3:C  5:A  5:B
```

This version-specific detail is a reason to read the pinned source rather than promote an old run-detection description into a timeless Python guarantee. The guarantee applications depend on is stable output, not a particular internal detection sequence.

## 1.6.5.6 Separate run extension, merge order, and merge speed

Short runs create overhead if every tiny piece is managed separately. CPython extends a short detected run to a chosen target length called **minrun**, or to the remaining input length if shorter. It uses binary insertion into the already sorted prefix. Binary search reduces comparisons for locating the gap, while shifting references still does the physical insertion work. The target keeps these local tasks bounded rather than applying insertion sort to an arbitrarily large random list.

The next decision is which runs to merge. Merging a huge run repeatedly with tiny neighbors can copy the huge run many times. Stability also constrains merges to preserve original contiguous order: arbitrarily joining nonadjacent equal-key runs before the intervening run would need additional information to recover original tie order.

A **merge tree** records the merge plan: its leaves are the original runs, and each internal node combines its two child pieces. For consecutive runs of lengths 100, one, and one, plain full merges `(A+B)+C` process 101 plus 102 entries; `A+(B+C)` processes two plus 102. Both preserve original contiguous order, but the second plan avoids processing the large run twice. These are illustrative merge-work counts, not a trace of CPython's trimming optimizations.

The pinned CPython version uses the **Powersort merge strategy**. It computes a priority from adjacent runs' positions and lengths, interpretable as a depth in an ideal merge tree, and manages pending runs accordingly. Its role is choosing a good merge tree for the discovered run distribution. Powersort does not replace key extraction, stable merging, or run detection. This page does not reproduce its full scheduling proof or claim that the old Timsort run-stack inequalities describe the pinned implementation.

A third decision is how to accelerate a merge when one side repeatedly wins. **Galloping** first probes increasing distances to locate a region boundary and then uses binary search inside that bracket. It can copy a block of already-determined winners rather than compare every next pair individually. CPython adjusts when it enters and leaves that mode; it is not universally better for alternating winners.

For example, if one run's next hundred keys are all smaller than the other run's front key, a boundary search can identify that whole winning prefix. Stable boundaries still matter: whether equal keys belong before or after a copied block depends on which original run they came from. Bulk movement does not relax the tie-order contract.

These are three separate improvements: extend tiny runs, choose merge order, and accelerate winning stretches within a merge. Distinguishing them makes “Python uses Timsort” an explanation with mechanisms rather than just an algorithm label.

## 1.6.5.7 Account for key cost, scratch storage, and failure

The built-in key function is evaluated once per record during a successful key-based sort. Pinned source shows a key array retained while records are rearranged. Comparisons use those cached keys; key extraction is not repeated at every comparison.

If extracting one key costs K and comparing two keys costs C, a conservative CPython worst-case time model is O(nK + n log n C), plus reference-management work. A comparison of long strings or a callback performing expensive work can dominate the pointer movement. Partial ordering in the input can reduce comparisons without reducing key extraction below one call per input record.

“In place” specifies which list receives the result, not constant auxiliary space. CPython may use linear temporary reference storage for merging, and key-based sorting retains keys too. `sorted` additionally builds the result list. Neither operation deep-copies all record payloads. Our teaching insertion sort also uses linear decorated storage even though its shifting loop itself needs only a saved entry; distinguish the bare algorithm's working state from this key-caching interface.

Do not mutate the list from a key or comparison callback. In the pinned implementation, the list is temporarily made to appear empty during sorting and detected mutation can produce `ValueError`. That mechanism is an implementation safeguard, not an invitation to observe or exploit intermediate state. A comparison failure can leave an in-place sort partially reordered; callers should not rely on transactional rollback. Validate ordering inputs and keep application callbacks free of external effects.

A reproducible comparison-count experiment appears in the appendix. It counts calls to a key object's `<` method; it does not measure elapsed time, memory traffic, or total CPU work. Source inspection establishes the internal mechanisms; one input's observed count cannot prove an asymptotic bound.

## 1.6.5.8 Compare alternatives without mixing their guarantees

Why is O(n log n) so common? For n distinct inputs, a comparison-based algorithm may need to distinguish n-factorial possible orders. A binary comparison-decision tree must have enough leaves for those orders, requiring worst-case depth at least `log2(n!)`, which grows as Omega(n log n). This is a worst-case comparison lower bound for arbitrary distinct keys, not a statement that every particular input needs that many comparisons. Linear behavior on a detected sorted run does not contradict it.

**Quicksort** chooses a pivot, partitions records around it, then sorts the resulting regions. A consistently very unbalanced split can create quadratic work; randomized pivoting or shuffling gives an expected O(n log n) analysis under the corresponding randomness assumptions. Common in-place partition schemes are unstable because swaps can move equal-key records across one another. Three-way partitioning treats less-than, equal-to, and greater-than regions separately, which is useful when many keys repeat. Those properties describe particular algorithm families, not the CPython list implementation.

**Heapsort** uses a heap to repeatedly place an extreme element into its final region. Its usual array-based form has O(n log n) worst-case work and constant extra array storage, but is not stable. The heap lesson develops the ordering mechanism; bounded storage alone does not establish stable ties or adaptive run behavior.

Non-comparison algorithms use extra structure in the keys. For integer keys in a small range of K possible values, counting occurrences and assigning positions can give O(n + K) work; that assumes a practical range and a representation for those counts. Radix sorting groups keys by successive digits under an explicit digit/base policy. Neither method contradicts the comparison lower bound because digit inspection and indexed counting reveal information beyond binary comparisons. They need their own handling of signed values, text encodings, stability, and memory costs.

| Need | Reasonable starting point | Main qualification |
| --- | --- | --- |
| General Python record ordering | Built-in `sorted` or `list.sort` | Correct keys, ordering, and memory budget |
| Understand stable tie handling | Insertion and merge mechanisms here | Teaching code omits runtime optimizations |
| Few largest or smallest records | Bounded heap from 1.2.8 | Define rank and output order |
| Data too large for one memory-resident list | Sorted chunks and external merging | Account for storage, I/O, and failure recovery |

An **external merge** combines sorted chunks stored outside the working memory budget. It is related to merging runs, but adds storage and operational constraints. The local functions here materialize all input records and do not implement external sorting.

## 1.6.5.9 Practice the tie decision that makes the guarantee real

**Try it:** modify the teaching merge to prefer the right record on ties. Find the smallest tagged input that exposes the stability failure while leaving numeric sortedness correct.

**Answer:** two records with the same key suffice: `[(1,"A"),(1,"B")]`. The first merge sees equal singleton keys and emits B before A. Numeric order is unchanged, but arrival order is reversed. Fix the choice so the right record wins only when its key is strictly smaller.

For independent practice, add a stable descending mode without reversing equal-key groups. **Solution direction:** reverse the key comparison direction while preserving the left-on-equivalence merge rule and the “do not cross equivalent predecessors” insertion rule. Test `2:A,1:B,2:C,1:D` against `2:A,2:C,1:B,1:D`. Do not implement the feature by reversing the final ascending result. The reference functions intentionally remain ascending-only.

A hypothetical GenAI ranking service has another tie problem: a stable sort preserves *the supplied input order*, not a universal deterministic order across independently fetched batches. If a backend's input order varies, stable sorting alone will not give reproducible equal-score output. Define an explicit secondary rank when reproducibility requires one, and enforce authorization before returning ranked records. Sorting a score does not verify its relevance or permission to disclose its payload.

Sorting internals explain how local movement decisions become global guarantees. Strict insertion and left-first stable merging preserve history, while adaptive runs reduce work the input has already done. Keep those guarantees separate from version-specific scheduling and from the application's definition of a valid order.

## Verification appendix: bounded inputs and observed comparisons

Run the first block after loading the complete reference definitions, with assertions enabled. It checks all 3,280 sequences of lengths zero through seven over three numeric keys, tagging each position so stability remains observable. Python's documented stable sort is the independent result oracle; both algorithms must also preserve each original record reference.

```python
from itertools import product

cases = 0
for length in range(8):
    for keys in product((0, 1, 2), repeat=length):
        cases += 1
        records = [(key, position) for position, key in enumerate(keys)]
        expected = sorted(records, key=lambda pair: pair[0])
        for algorithm in (stable_insertion_sort, stable_merge_sort):
            result = algorithm(records, key=lambda pair: pair[0])
            assert result == expected
            assert all(item is records[item[1]] for item in result)

assert cases == 3280
print(f"{cases} tagged input sequences passed")
```

The identity assertion uses each output tuple's original position to locate the original object. It complements value equality; a sort that copied records unnecessarily could pass equality and still fail the reference-ownership contract.

The following experiment is independently runnable. It wraps integer keys so `<` calls can be counted, then compares three orderings of the same 128 values. `Random(0)` fixes the shuffled input for this recorded runtime; the experiment asserts output correctness separately.

```python
from random import Random


class ComparisonKey:
    calls = 0

    def __init__(self, value):
        self.value = value

    def __lt__(self, other):
        ComparisonKey.calls += 1
        return self.value < other.value


def count_comparisons(values):
    ComparisonKey.calls = 0
    result = sorted(values, key=ComparisonKey)
    assert result == sorted(values)
    return ComparisonKey.calls


ordered = list(range(128))
shuffled = ordered[:]
Random(0).shuffle(shuffled)
counts = {"ascending": count_comparisons(ordered),
          "descending": count_comparisons(ordered[::-1]),
          "shuffled": count_comparisons(shuffled)}
print(counts)
```

Observed on CPython 3.13.11: ascending input used 127 key comparisons, descending input used 127, and the fixed shuffled input used 737. Each input contained the same 128 values. These observations are consistent with exploiting the long existing runs in the first two cases; they do not establish a general speed ratio.

These are observed key-comparison counts for this experiment, not cross-version guarantees or timing results. The experiment does not instrument run detection or merge scheduling directly, so those descriptions remain source-verified implementation facts.

## Sources

- Python Software Foundation, [Python 3.13: Sorting Techniques](https://docs.python.org/3.13/howto/sorting.html). Supports stable key-based sorting, reverse stability, one key call per record, return/mutation conventions, and application-level ordering practices.
- CPython contributors, [v3.13.11 `Objects/listsort.txt`](https://github.com/python/cpython/blob/v3.13.11/Objects/listsort.txt), Runs, Computing minrun, The Merge Pattern, and galloping discussion. Primary design evidence for adaptive stable merging, equal-subrun reversal, binary insertion extension, Powersort scheduling, and temporary storage. Historical performance tables in that document are not used as measurements of this lesson's runtime.
- CPython contributors, [v3.13.11 `Objects/listobject.c`](https://github.com/python/cpython/blob/v3.13.11/Objects/listobject.c), `count_run`, `binarysort`, `found_new_run`, `powerloop`, and `list_sort_impl`. Primary implementation evidence for cached keys, run normalization and extension, merge scheduling, stable reverse handling, temporary list state, and failure cleanup. Source inspection is distinguished from the executable Python teaching algorithms.
- Robert Sedgewick and Kevin Wayne, [Algorithms, 4th Edition: 2.3 Quicksort](https://algs4.cs.princeton.edu/23quicksort/). Supports partition-based sorting, unbalanced quadratic cases, randomized expected behavior, and three-way treatment of duplicate keys. The insertion and bottom-up merge examples are developed for this lesson.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all eight unittest tests passed. The first appendix passed 3,280 tagged input sequences against Python's stable sort, checking both order and original record identity. The separate comparison experiment executed independently and observed 127, 127, and 737 key comparisons for its ascending, descending, and fixed shuffled inputs respectively. Focused tests cover stable ties, sorted/reversed/duplicate inputs, key calls, generator consumption, less-than-only keys, incomparable payloads, shallow ownership, input-list preservation after a non-mutating key failure, and documented built-in return/reverse behavior. All four references were inspected; pinned CPython source files, Python sorting documentation, and the Princeton chapter were retrieved successfully with HTTP 200, with raw CPython files used for detailed source inspection. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty-two QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No timing or memory benchmark, full Timsort/Powersort implementation, reverse-mode teaching implementation, external sort, application service, or UI was implemented or tested; source-verified runtime mechanisms are distinguished from executed teaching code.

Verified on: 2026-12-09
