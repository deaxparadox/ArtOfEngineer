<a id="topic-1-6-6"></a>

# 1.6.6 Selected Hard problems: explain correctness rather than memorize templates

You recognize “shortest contiguous segment” and reach for a sliding window. The first example passes. Then a negative value appears, and removing the leftmost element makes the sum smaller instead of larger. The familiar loop no longer has the property that justified its pointer movement.

Harder exercises are useful when they force this distinction into the open. A solution is not established by recognizing a pattern name. It is established by explaining why a candidate can be discarded, why every relevant answer remains represented, and why the maintained state answers the actual contract.

**Scope:** only [study unit 1.6.6](README.md#topic-1-6-6). We use two selected problems: minimum covering window with repeated requirements, and shortest sum-qualified subarray with signed values. Their publishers classify them as Hard. We adapt their return conventions and some boundaries explicitly; the runnable implementations are developed for this lesson. All conversations and engineering applications are hypothetical.

**Prerequisites:** [1.2.1 Windows and prefix sums](QA-1.2.1-arrays-and-strings.md#topic-1-2-1), [1.2.3 Monotonic candidate structures](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), [1.1.2 Amortized work](QA-1.1-foundations.md#topic-1-1-2), and [1.4.3 Correctness arguments](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3). We construct the new count invariant and dominance rule rather than assuming either advanced solution is familiar.

**Setup:** CPython 3.13, standard library only. Partial fragments use `text` fences. The complete reference is self-contained; the appendix uses its definitions. Both functions return half-open bounds `(start,end)` into the original input, where the start is included and end excluded. They return `None` if no valid segment exists, and prefer the earliest start among equally short answers. Inputs remain unchanged during sequential calls. No service, external model, or UI calls this lesson code.

## 1.6.6.1 Select difficulty for a learning purpose

The roadmap makes harder selections conditional on the target assessment. Confirm the actual format and constraints from the target's published instructions or direct communication; a problem platform's label does not establish how often any employer asks it. The two problems here are author-selected practice examples, not hiring-frequency claims or a universal required list.

The preparation objective is reconstructability. Begin with a correct slow approach, find the repeated work or lost information, derive a discard rule on small inputs, and then make the implementation express that rule. After a hint or solution reference, close it and solve a variation that changes one of its assumptions. Reading or writing the page alone does not establish mastery.

These two examples share a surface description—find a short contiguous segment—but need different arguments. The first can maintain one left boundary because removing characters has a predictable effect on coverage. The second retains several possible starts because signed sums destroy that simple monotonic behavior. Treating both as “the sliding-window template” hides the distinction this unit is intended to teach.

## 1.6.6.2 Count missing occurrences, not just missing character kinds

First find the shortest substring of a source containing all occurrences required by a target. Order within the target does not matter. For source `ABAACB` and target `AABC`, we require two A characters, one B, and one C. The answer under our earliest-start tie policy is bounds `(1,5)`, spelling `BAAC`. Bounds `(2,6)` spell another length-four optimum, `AACB`, but start later.

A correct baseline enumerates every substring, counts its characters, and compares those counts with the requirements. It can establish small expected results, but repeatedly counts overlapping content. Keep counts as the window changes instead.

Let `need[c]` equal the required number of character c minus its current count in the window, for characters present in the target. A positive value is a **deficit**, meaning still missing occurrences. Zero means exactly covered; a negative value means surplus. Let `missing` be the total positive deficit across those required characters, counting occurrences rather than distinct kinds.

Initially the window is empty:

```text
character       A   B   C
need            2   1   1
missing         4
```

When A arrives, its positive deficit falls from two to one, and missing falls from four to three. When a third A arrives after the first two have been covered, its deficit goes from zero to minus one, while missing stays unchanged. Extra A characters do not compensate for a missing C.

The partial arrival update is:

```text
if char in need:
    if need[char] > 0:
        missing -= 1
    need[char] -= 1
```

Only target characters need stored counts. Unrelated characters still occupy positions and can later be removed from the left, but do not create dictionary entries. This keeps count state tied to the required vocabulary rather than every distinct source character.

**Try it:** target is `AAB` and the current window is `AB`. Are all required character kinds present? Is the window valid?

**Answer:** both kinds are present, but one A occurrence is missing. A set-membership check would accept the wrong window. The positive-deficit total remains one, so `missing == 0` is false.

## 1.6.6.3 Shrink a valid covering window until the next removal matters

In `ABAACB`, the arrival of C at position four first makes the window valid. Its deficits are `A:-1, B:0, C:0`. Record the candidate `[0,5)`, length five, before changing the left boundary.

Remove the A at position zero. Its deficit rises from minus one to zero, so the window remains valid. The new `[1,5)` candidate has length four and becomes best. Next remove B at position one. Its deficit rises from zero to one; coverage becomes invalid, and shrinking stops at left position two.

```text
window bounds   contents   decision
[0,5)           ABAAC      valid; record length 5
[1,5)           BAAC       valid; improve to length 4
[2,5)           AAC        missing B; stop shrinking
```

The next B arrives at position five. `[2,6)` becomes valid with length four. Preserve the earlier optimum rather than overwriting an equal-length answer. Removing its left A would leave only one A, so shrinking becomes invalid again.

The removal update is the inverse of the occurrence accounting:

```text
if outgoing in need:
    need[outgoing] += 1
    if need[outgoing] > 0:
        missing += 1
left += 1
```

The state invariant is precise: `need` describes required counts minus current window counts, and `missing` is the sum of its positive entries. An arrival can lower that sum by one only if it fills an actual deficit. A removal can raise it by one only if it creates a deficit. Thus zero missing occurrences is exactly the validity condition.

Why may we discard a left boundary after recording a valid window? Any future right endpoint with that same start would produce a longer segment than the valid candidate just examined. It cannot improve the current best. When removing a required occurrence makes the window invalid, stop: that new boundary has not yet produced a valid candidate and may matter after another arrival.

Every optimal candidate is therefore either examined or dominated by an earlier examined candidate with the same start. Each right endpoint enters once and each left position leaves at most once. The nested while loop does not imply quadratic pointer movement; the total number of removals is bounded by the source length.

Empty target is a deliberate local extension: return `(0,0)`, the earliest zero-length covering segment. Nonempty targets with no solution return `None`. Strings are compared as supplied by code point, without case folding or normalization. The publisher's interface returns a substring and assumes a unique answer; our bounds and tie policy make different application choices explicit.

## 1.6.6.4 Find the assumption that signed values break

Now find the shortest **nonempty** contiguous subarray whose sum is at least a threshold. A **subarray** occupies consecutive input positions. Values may be negative. For `[1,-1,3]` with threshold three, the correct answer is `[2,3)`, containing only the final three.

A tempting positive-value window reaches sum three at the final position and records the entire length-three segment. It removes the first one, reducing the sum to two, then stops because the window is no longer valid. It misses that removing the next minus one would restore validity and leave the length-one answer.

```text
candidate       sum    positive-only shrink behavior
[1,-1,3]        3      valid; record length 3
[-1,3]          2      invalid; stops too early
[3]             3      valid optimum was never examined
```

Signed values make “continue shrinking while valid” insufficient for this sum objective. That does not invalidate the covering-window algorithm: removing a required character cannot *increase* its coverage, whereas removing a negative number can increase a sum. The proof's property, not the shared appearance of the loop, determines reuse.

A direct baseline enumerates all starts and ends and checks each sum. Prefix sums avoid recounting values, but still leave quadratically many intervals unless we discover which starts can be discarded.

## 1.6.6.5 Compare possible starts through their prefix totals

Let `P[j]` be the sum of the first j values, so `P[0] = 0`. The sum of `[i,j)` is `P[j] - P[i]`; its length is `j - i`. For each new end j we seek a suitably small earlier prefix total at as late a start as possible.

Keep candidate starts as pairs `(index,prefix_total)`. Suppose two candidates have `i1 < i2` and `P[i2] <= P[i1]`. For every future end j:

```text
P[j] - P[i2] >= P[j] - P[i1]
j - i2       < j - i1
```

The later candidate gives at least as large a sum and a strictly shorter interval. The earlier one is **dominated**: it cannot be the best future start while the later one exists. Remove dominated candidates from the back as each new prefix arrives. Equal prefix totals also favor the later index.

After those removals, candidate indices increase from front to back, and their prefix totals strictly increase too. This is a **monotonic deque**: an ordered sequence of candidates supporting removal at either end. A deque is a double-ended queue; Python's `collections.deque` supplies the necessary operations without shifting an entire list.

There is another discard rule at the front. If the current end j forms a valid segment with the oldest candidate i, record it. Any later end paired with that same i would be longer, so i cannot improve the recorded best in the future. Remove it and test the next front, which has a later start and may give a shorter valid segment now.

The ends have different meanings: front removals finalize candidates already made useful; back removals eliminate candidates made inferior by a newer start. Neither removal is an arbitrary memory-saving shortcut.

**Try it:** two candidate starts have equal prefix total zero, at positions zero and two. Which is preferable for a future end five?

**Answer:** position two. Both produce the same segment sum, but lengths are five and three. Keeping the earlier one alone would lose the better start. This is why the back-removal comparison includes equality.

## 1.6.6.6 Trace both kinds of deletion before writing the loop

For `[84,-37,32,40,95]` and threshold 167, prefix totals are `[0,84,47,79,119,214]`. Candidate contents evolve as follows:

```text
end total action                    deque after
0   0     seed empty prefix         0:0
1   84    append                    0:0, 1:84
2   47    back: drop dominated 1    0:0, 2:47
3   79    append                    0:0, 2:47, 3:79
4   119   append                    0:0, 2:47, 3:79, 4:119
5   214   front: [0,5) length 5     2:47, 3:79, 4:119
5   214   front: [2,5) length 3     3:79, 4:119
5   214   stop front; append        3:79, 4:119, 5:214
```

The notation `2:47` means prefix index two with total 47. At end five, `214 - 47 = 167`, so `[2,5)` qualifies exactly. The next front total is 79, giving only 135, so front removals stop. The result is `(2,5)`, covering `[32,40,95]`.

Process feasible fronts before removing dominated backs and before appending the current prefix. Appending last prevents using a start equal to the current end, which would be an empty segment. The front-first order also supports our extension to nonpositive thresholds.

For one value `[-1]` and threshold minus two, the valid nonempty answer is `(0,1)`. At end one, prefix minus one makes start zero feasible. Record it first. If we instead removed start zero as dominated by the smaller new prefix before testing feasibility, we would lose this only answer. The publisher's threshold is positive; our broader integer-threshold contract requires this ordering to be justified and tested.

Use only strict best-length improvement when recording candidates. Ends are scanned in increasing order; equal-length candidates found later have later starts. Keeping the first therefore implements the earliest-start tie policy. Empty input always returns `None`, even if the threshold is zero or negative, because this problem requires a nonempty segment.

## 1.6.6.7 Run the complete implementations and focused tests

The covering function validates ordinary strings. The signed-sum function accepts an ordinary list or tuple of ordinary integers and an ordinary integer threshold; Booleans and other types raise `TypeError`. It validates the complete input before searching. Neither function mutates its caller's data, and each invocation owns fresh state. Resource exhaustion and concurrent input changes are excluded.

The sum implementation accumulates prefix totals rather than storing a separate full prefix array; only its useful candidate pairs stay in the deque. The deque is unbounded: assigning an arbitrary `maxlen` could silently evict a still-needed start and violate the proof.

Save the following self-contained program as `selected_hard.py`, then run `python3 selected_hard.py`.

```python
from collections import deque
import unittest


def minimum_cover(source, target):
    if type(source) is not str or type(target) is not str:
        raise TypeError("source and target must be strings")
    if not target:
        return (0, 0)
    need = {}
    for char in target:
        need[char] = need.get(char, 0) + 1
    missing = len(target)
    left = 0
    best = None
    for end, char in enumerate(source, start=1):
        if char in need:
            if need[char] > 0:
                missing -= 1
            need[char] -= 1
        while missing == 0:
            if best is None or end - left < best[1] - best[0]:
                best = (left, end)
            outgoing = source[left]
            if outgoing in need:
                need[outgoing] += 1
                if need[outgoing] > 0:
                    missing += 1
            left += 1
    return best


def shortest_at_least(values, threshold):
    if type(values) not in (list, tuple):
        raise TypeError("values must be a list or tuple")
    if type(threshold) is not int:
        raise TypeError("threshold must be an integer")
    if any(type(value) is not int for value in values):
        raise TypeError("values must contain integers")
    candidates = deque([(0, 0)])
    total = 0
    best = None
    for end, value in enumerate(values, start=1):
        total += value
        while candidates and total - candidates[0][1] >= threshold:
            start, _ = candidates.popleft()
            if best is None or end - start < best[1] - best[0]:
                best = (start, end)
        while candidates and candidates[-1][1] >= total:
            candidates.pop()
        candidates.append((end, total))
    return best


class SelectedHardTests(unittest.TestCase):
    def test_cover_worked_trace_and_tie(self):
        self.assertEqual(minimum_cover("ABAACB", "AABC"), (1, 5))
        self.assertEqual("ABAACB"[1:5], "BAAC")
        self.assertEqual(minimum_cover("ABAB", "AB"), (0, 2))

    def test_cover_repeated_requirements_and_unrelated_characters(self):
        self.assertIsNone(minimum_cover("AB", "AAB"))
        self.assertEqual(minimum_cover("AAAB", "AAB"), (1, 4))
        self.assertEqual(minimum_cover("XXABYY", "AB"), (2, 4))
        self.assertIsNone(minimum_cover("AAAA", "B"))

    def test_cover_empty_and_exact_code_point_identity(self):
        self.assertEqual(minimum_cover("anything", ""), (0, 0))
        self.assertEqual(minimum_cover("", ""), (0, 0))
        self.assertIsNone(minimum_cover("", "A"))
        self.assertIsNone(minimum_cover("a", "A"))
        self.assertEqual(minimum_cover("\u00e9x\u00e9", "\u00e9\u00e9"),
                         (0, 3))

    def test_signed_sum_worked_trace_and_window_counterexample(self):
        self.assertEqual(shortest_at_least([84, -37, 32, 40, 95], 167),
                         (2, 5))
        self.assertEqual(shortest_at_least([1, -1, 3], 3), (2, 3))
        self.assertEqual(shortest_at_least([2, -1, 2], 3), (0, 3))

    def test_nonpositive_thresholds_still_require_nonempty_segments(self):
        self.assertEqual(shortest_at_least([-1], -2), (0, 1))
        self.assertEqual(shortest_at_least([0, 0], 0), (0, 1))
        self.assertEqual(shortest_at_least([-5, -2], -3), (1, 2))
        self.assertIsNone(shortest_at_least([], 0))

    def test_sum_absence_ties_and_equal_prefix_totals(self):
        self.assertIsNone(shortest_at_least([1, 2], 4))
        self.assertEqual(shortest_at_least([3, 3], 3), (0, 1))
        self.assertEqual(shortest_at_least([0, 0, 3], 3), (2, 3))
        self.assertIsNone(shortest_at_least([-3, -2], 1))

    def test_invalid_input_types(self):
        for source, target in [(None, "a"), ("a", b"a")]:
            with self.assertRaises(TypeError):
                minimum_cover(source, target)
        for values, threshold in [([True], 1), ([1.5], 1),
                                  ([1], True), ([1], 1.0), (iter([1]), 1)]:
            with self.assertRaises(TypeError):
                shortest_at_least(values, threshold)

    def test_preserved_inputs_fresh_calls_and_large_integers(self):
        values = [1, -1, 3]
        before = values[:]
        self.assertEqual(shortest_at_least(values, 3), (2, 3))
        self.assertEqual(values, before)
        self.assertIsNone(shortest_at_least(values, 10))
        self.assertIsNone(minimum_cover("A", "B"))
        self.assertEqual(minimum_cover("B", "B"), (0, 1))
        huge = 10 ** 100
        self.assertEqual(shortest_at_least((huge, -huge, huge), huge),
                         (0, 1))


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`; elapsed time and formatting may vary. A caller wanting the publisher's length convention for the sum problem can translate a returned pair to `end - start` and `None` to minus one. A covering substring can be sliced once after the winning bounds are known. Repeatedly slicing candidate windows inside the search would introduce avoidable copying.

## 1.6.6.8 State what each discarded candidate can no longer improve

For covering windows, the deficit invariant supplies validity. Removing a start only after recording its valid window proves it cannot improve at a later end. Retaining the first invalid new start preserves the next opportunity for expansion. These statements establish soundness and completeness in the terminology of 1.4.3; advancing the endpoints within the finite source establishes termination.

For signed sums, candidates have increasing indices and strictly increasing prefix totals after each insertion. A dominated back candidate loses to a later start for every future end. A feasible front candidate is recorded at its earliest currently examined qualifying end and cannot become shorter at a later one. Because totals increase along the deque, if the front fails the threshold then every later candidate fails at that same end too. Conversely, repeatedly testing feasible fronts reaches every retained start that can improve the current answer.

These are different completeness arguments. “The deque is sorted” is not enough: state what order it has, why both removal rules are safe, and how they preserve a potential optimum. Likewise, “the window is valid” says nothing about whether discarded starts could lead to a better answer.

For source length n, target length m, and u distinct target characters, covering takes expected O(n + m) dictionary/pointer work with O(u) count entries. This assumes bounded-cost hashing and comparisons for characters and bounded-cost count arithmetic. It does not retain counts for all unrelated source characters. Returning bounds uses constant result space; creating the final substring is a separate output cost.

For n numeric values, each prefix candidate is appended once and removed at most once, from either end. The sum routine therefore performs O(n) deque work in total and can retain O(n) candidate pairs. Its amortized bound is deterministic under the constant-cost arithmetic model, not an expected hashing argument. Prefix totals use Python integers; very large values add arithmetic and storage costs. The large-integer test establishes arithmetic correctness for that case, not constant-time addition for hundred-digit numbers.

## 1.6.6.9 Use variations to expose whether the proof was learned

A useful follow-up changes a property that justified discarding state. Do not start by rewriting the same loop from memory; first state which part of the argument survives.

**Try it:** the sum problem now asks for the *number* of qualifying subarrays, not the shortest one. Can dominated starts still be removed using the same rule?

**Answer:** no. Two different starts represent two distinct intervals, even if one is worse for the shortest-length objective. Removing one loses part of the count. The dominance proof depended on optimizing one segment, not enumerating or counting all feasible segments. A counting solution needs to retain the relevant multiplicities and compare prefix totals under a different query contract; the reference does not implement it.

For another variation, require target characters in order rather than merely in the window's counts. Source `BA` covers target multiset `AB`, but contains no ordered subsequence `AB`. **Solution direction:** frequency deficits cannot represent partial order progress. Return to a baseline that tracks how much of the target has been matched and derive suitable states before optimizing; the existing cover loop is not an answer to this changed problem.

Finally, constrain a hypothetical event segment to remain within one tenant and one processing session. A mathematical optimum across boundary-crossing events is not a valid application segment. Partition or reset state at a boundary whose meaning the application defines, then re-establish initialization and tie behavior. A global prefix total or character count does not enforce these business boundaries by itself.

To assess your own preparation, use a fresh input, explain the first non-obvious discard before coding, and create a counterexample to the nearest incorrect rule. Then implement one variation with an independent oracle. Those actions provide evidence of understanding beyond familiarity with a difficulty label; no number of saved lessons substitutes for them.

Harder problems reward the same discipline as foundational ones: identify exactly what the state means and what a discarded candidate can never do again. The advanced structure should emerge from that argument. When the requirement changes, return to the argument before reusing the code.

## Verification appendix: exhaustive independent interval oracles

Run this block after loading the complete reference, with assertions enabled. The covering oracle enumerates substrings and directly counts each required character; it checks 5,460 source/target pairs, including repeated requirements and empty targets. The sum oracle enumerates every nonempty interval; it checks 19,680 sequence/threshold combinations, including negative and zero thresholds. Both select by length and earliest start, independently of pointer or deque rules.

```python
from itertools import product


def brute_cover(source, target):
    if not target:
        return (0, 0)
    candidates = []
    for start in range(len(source)):
        for end in range(start + 1, len(source) + 1):
            window = source[start:end]
            if all(window.count(char) >= target.count(char)
                   for char in set(target)):
                candidates.append((end - start, start, end))
    return min(candidates)[1:] if candidates else None


def brute_sum(values, threshold):
    candidates = []
    for start in range(len(values)):
        for end in range(start + 1, len(values) + 1):
            if sum(values[start:end]) >= threshold:
                candidates.append((end - start, start, end))
    return min(candidates)[1:] if candidates else None


sources = ["".join(chars) for length in range(6)
           for chars in product("ABX", repeat=length)]
targets = ["".join(chars) for length in range(4)
           for chars in product("AB", repeat=length)]
cover_cases = 0
for source in sources:
    for target in targets:
        cover_cases += 1
        assert minimum_cover(source, target) == brute_cover(source, target)

sum_cases = 0
for length in range(8):
    for values in product((-2, 0, 3), repeat=length):
        for threshold in (-3, -1, 0, 1, 3, 5):
            sum_cases += 1
            assert shortest_at_least(values, threshold) == brute_sum(
                values, threshold
            )

assert (cover_cases, sum_cases) == (5460, 19680)
print(f"{cover_cases} covering cases; {sum_cases} signed-sum cases passed")
```

These finite cases support the implementation and tie conventions; they do not prove every possible input or establish performance measurements. The discard arguments above supply the general reasoning.

## Sources

- LeetCode, [76. Minimum Window Substring](https://leetcode.com/problems/minimum-window-substring/), publisher statement and Hard classification checked on the verification date. Supports the covering objective with repeated requirements. This lesson returns bounds, permits an empty target, and defines an earliest-start tie rule rather than adopting the statement's substring return and unique-answer assumption.
- LeetCode, [862. Shortest Subarray with Sum at Least K](https://leetcode.com/problems/shortest-subarray-with-sum-at-least-k/), publisher statement and Hard classification checked on the verification date. Supports the signed-array, shortest-nonempty-subarray objective. This lesson returns bounds and additionally handles empty arrays and nonpositive integer thresholds; those extensions are justified and tested here. Publisher statements are not citations for hiring frequency or for this page's independently developed correctness arguments.
- Python Software Foundation, [Python 3.13: `collections.deque`](https://docs.python.org/3.13/library/collections.html#collections.deque). Supports efficient end operations, endpoint indexing, and bounded-deque automatic discarding, which explains why arbitrary `maxlen` is inappropriate for retaining candidates. The amortized candidate-removal proof is developed in the lesson.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all eight unittest tests passed. The appendix passed 5,460 covering cases and 19,680 signed-sum cases against independent interval-enumeration oracles, including duplicate requirements, absent results, earliest-start ties, empty inputs, and nonpositive thresholds with nonempty-segment semantics. Focused tests also cover both worked traces, the positive-window counterexample, equal prefix totals, exact code-point identity, invalid input types, fresh invocation state, unchanged numeric inputs, and large-integer arithmetic. Both publisher statements and Hard classifications were inspected successfully through the browser tool; separate direct HTTP requests to those pages received HTTP 403. Python deque documentation was inspected, returned HTTP 200, and its fragment was checked. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty-three QA files passed checks. One over-width trace table was narrowed before the final diagram check. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No hiring-frequency claim, timing or memory benchmark, counting or ordered-target variation, tenant/session policy, application service, or UI was implemented or tested; those discussions identify boundaries rather than claiming such guarantees.

Verified on: 2026-12-09
