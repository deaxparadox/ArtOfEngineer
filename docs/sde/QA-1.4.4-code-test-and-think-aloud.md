<a id="topic-1-4-4"></a>

# 1.4.4 Code, test, and think aloud

The approach is agreed and its reasoning is sound. Then the implementation checks whether a remembered index is true rather than whether a match exists. Index zero is false in Python, so the first ordinary test fails. Understanding an algorithm and translating it faithfully are different tasks.

An interview implementation should make that translation visible. Write small meaningful pieces, explain the decision each piece protects, and test the places where the code could depart from the contract. When an observation contradicts your expectation, use that evidence to locate the mistake before changing the solution.

**Scope:** only [study unit 1.4.4](README.md#topic-1-4-4): implementing the chosen approach, targeted testing, local debugging, and concise verbal explanation. We continue the contract and proof from [1.4.1](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1), [1.4.2](QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2), and [1.4.3](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3). General strategies for being stuck belong to 1.4.5. All dialogue and interview scenarios here are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled; incomplete code fragments use `text` fences and are labeled. The complete reference later is independently runnable. Inputs are finite lists or tuples of ordinary integers, with an integer target and no concurrent mutation. The routine assumes that domain instead of defining a public request-validation API. It returns one valid pair of original positions or `None`, preserves the input, and starts with fresh state on every call. For this Python interface, we choose a two-item tuple as the pair representation; this convention does not impose a new rule about which valid pair must be selected. No database, network, or UI is involved; the callers here are the lesson's examples and tests.

## 1.4.4.1 Carry the contract into the function boundary

Before writing the loop, state the function's result and the state it will own. We need a value-to-earlier-position map that belongs to this invocation. A global map or a mutable default argument would allow one call's history to leak into the next.

A suitable opening explanation is:

> I will return an index pair or `None`. The map will be local to the call and hold earlier original positions. I will read the input without sorting or modifying it.

This sentence identifies what the code must preserve. It also establishes why repeated calls are independent. It does not reopen the whole algorithm discussion or promise a new validation policy.

The first partial fragment is:

```text
def two_sum(values, target):
    seen = {}
    for index, value in enumerate(values):
        needed = target - value
        ...
```

`enumerate` supplies each value together with its zero-based input position. `index` is the current position; `needed` is the complement required to reach the target. The new dictionary is empty at the first iteration, establishing the empty-prefix state from the proof.

For `[4,6]` and target ten, the first iteration has `index=0`, `value=4`, and `needed=6`. Nothing has been remembered yet. The loop must not fabricate an earlier partner for this first occurrence.

Next add the match decision, still as a partial fragment:

```text
if needed in seen:
    return seen[needed], index
```

Membership tests whether the complement has an entry. The stored position can legitimately be zero. Returning the remembered position with the current position produces a tuple; neither value is the current number itself.

Only after an unsuccessful lookup may we remember the current occurrence:

```text
if value not in seen:
    seen[value] = index
```

Keeping the first position for a repeated value matches the invariant chosen in 1.4.3. An any-pair contract could allow another earlier position, but changing that detail is unnecessary here. Once the scan ends without a match, return `None` explicitly.

Now combine those pieces:

```python
def two_sum(values, target):
    seen = {}
    for index, value in enumerate(values):
        needed = target - value
        if needed in seen:
            return seen[needed], index
        if value not in seen:
            seen[value] = index
    return None

assert two_sum([4, 6], 10) == (0, 1)
assert two_sum([3], 6) is None
assert two_sum([3, 3], 6) == (0, 1)
```

These three checks exercise a stored index zero, rejection of self-pairing, and acceptance of equal values at distinct positions. The assertions do not replace the preceding explanation: each checks a different translation risk.

## 1.4.4.2 Narrate the state changes that matter

A useful explanation accompanies a consequential decision rather than every character typed. For example:

> Before this lookup, `seen` contains only earlier occurrences. I check for `needed` now so I cannot pair the current value with itself. If no match exists, I add this occurrence for later iterations.

Walk through `[8,1,6,4]` with target ten, using the actual variable names:

```text
index   value   needed   seen before lookup
0       8       2        {}
1       1       9        {8:0}
2       6       4        {8:0, 1:1}
3       4       6        {8:0, 1:1, 6:2}
```

At position three, six is a key whose stored position is two. The function returns `(2,3)` before inserting four. No later iteration is needed because the contract asks for any one valid pair. If the scan instead exhausted the sequence, control would reach the `return None` after the loop.

Thinking aloud need not mean uninterrupted speech. State a local goal, take a short focused coding pause when useful, and then report what changed or what you are checking. If you need to inspect a failing case, name the disputed state: “The output is missing despite an earlier four, so I am checking how the lookup treats its position.” That gives the interviewer an observable line of reasoning without claiming certainty you do not have.

The exact delivery is a practice recommendation, not an employer-mandated script. Microsoft's public interview guidance emphasizes clean code, problem-solving communication, and testing before declaring the solution finished. It does not establish that one style of continuous narration is required in every interview.

**Try it:** after writing the final `return None`, what small placement check should you perform before running anything?

**Answer:** verify that it is outside the loop. Inside the loop, it would stop after the first unsuccessful value and miss later pairs. On `[8,1,6,4]`, returning after the first row would discard the whole remaining search. Indentation is part of Python's control flow, so inspect it against the intended stopping condition.

## 1.4.4.3 Test the promised result rather than an incidental answer

A **test oracle** is the rule or reference used to decide whether observed behavior is acceptable. For a unique pair, an exact expected tuple is convenient. When several pairs are valid, requiring one arbitrary tuple can reject a correct implementation under our any-pair contract.

For `[2,4,3,3]` and target six, `(0,1)` and `(2,3)` are both acceptable. Check that the result contains two valid, distinct positions whose values have the required sum. Do not require every possible pair or invent a new tie rule simply because the implementation currently returns the first match it encounters.

Successful examples also cannot test the absence path. Include inputs with no pair, preserve a copy of the caller's list to check non-mutation, and call the function more than once to check that history is not shared. These checks follow from the contract and the code's boundaries, not from a fixed quota of test cases.

The following focused suite uses Python's standard `unittest` module. A **test case** checks particular behavior; a **test runner** executes cases and reports failures. A class inheriting from `unittest.TestCase` provides assertion methods that report useful differences. Methods named `test_...` become individual tests.

Before reading the class, understand its helper. It first checks that a result is a two-item tuple, then that its elements are integer positions inside the input. Only after those checks does it index into `values` and compare the sum. This ordering makes a malformed answer fail at the relevant assertion rather than produce an unrelated indexing error.

The examples table uses a Boolean to say whether a pair should exist. For absence we assert `None`; for presence we assert the contract through the helper. `subTest` labels table rows so a failure identifies the input involved while the runner can continue checking other rows.

```python
import unittest


class TwoSumTests(unittest.TestCase):
    def assert_pair(self, values, target, answer):
        self.assertIsInstance(answer, tuple)
        self.assertEqual(len(answer), 2)
        left, right = answer
        self.assertIs(type(left), int)
        self.assertIs(type(right), int)
        self.assertTrue(0 <= left < len(values))
        self.assertTrue(0 <= right < len(values))
        self.assertNotEqual(left, right)
        self.assertEqual(values[left] + values[right], target)

    def test_examples(self):
        cases = [
            ([], 10, False),
            ([3], 6, False),
            ([3, 3], 6, True),
            ([4, 6], 10, True),
            ([-2, 5], 3, True),
            ([0, 0], 0, True),
            ([1, 2], 9, False),
            ([8, 1, 6, 4], 10, True),
        ]
        for values, target, exists in cases:
            with self.subTest(values=values, target=target):
                answer = two_sum(values, target)
                if exists:
                    self.assert_pair(values, target, answer)
                else:
                    self.assertIsNone(answer)

    def test_any_valid_pair(self):
        values = [2, 4, 3, 3]
        self.assert_pair(values, 6, two_sum(values, 6))

    def test_input_unchanged(self):
        for values, target in [([8, 1, 6, 4], 10), ([5, 4, 3], 99)]:
            before = values.copy()
            two_sum(values, target)
            self.assertEqual(values, before)

    def test_calls_are_independent(self):
        self.assertIsNone(two_sum([4], 10))
        self.assertIsNone(two_sum([6], 10))
        self.assert_pair([3, 3], 6, two_sum([3, 3], 6))
```

The helper name does not begin with `test`, so it supports the tests without becoming a separately reported test method. `assertIsNone` checks the actual absence object, while `assertNotEqual` rejects a pair that repeats one position. The exact integer-type checks prevent Boolean values from passing as positions merely because Python's Boolean type is related to integers.

The four test methods cover different obligations. Table rows inside `test_examples` are subtests, not eight separately counted test methods. Passing the suite is useful evidence, but it is not proof for all inputs, a latency benchmark, or an evaluation of interview performance.

Run the focused suite explicitly while following the guided blocks:

```python
suite = unittest.defaultTestLoader.loadTestsFromTestCase(TwoSumTests)
result = unittest.TextTestRunner(verbosity=1).run(suite)
assert result.wasSuccessful()
```

Expect the runner to report four tests and `OK`; elapsed time depends on the environment. The complete reference later uses the conventional command-line entry point instead. For the small standalone algorithm, these unit-level contract checks exercise its whole observable behavior. There is no database or web layer to integrate; a production endpoint using this helper would need additional boundary and integration checks.

## 1.4.4.4 Debug a contradiction by tracing the smallest failing state

Suppose a draft implementation contains this incorrect fragment in place of the membership branch:

```text
earlier = seen.get(needed)
if earlier:
    return earlier, index
```

The focused input `[4,6]`, target ten, should return positions zero and one, but this version reaches the end and returns `None`. Keep that expected outcome unchanged while investigating. Weakening the test to accept `None` would conceal the defect rather than repair the implementation.

Trace only the variables needed to explain the mismatch:

```text
index   value   needed   seen       earlier   condition
0       4       6        {}         None      false
1       6       4        {4:0}      0         false
```

The second lookup found a valid earlier position. The branch rejected it because zero is false in Python. The underlying approach still has a valid witness; the translation of “present in the map” into a Boolean condition is wrong.

A useful spoken diagnosis is:

> The lookup found position zero, but this condition treats zero as absence. I will test membership explicitly, then rerun the same index-zero case and the duplicate and no-solution cases.

The repair is the original `if needed in seen:` branch. A `None` absence convention could also work because this particular map stores integer positions, but there is no need to introduce a second representation when explicit membership matches the invariant directly.

After repairing a specific case, rerun the focused suite. The duplicate case checks that the change did not accidentally forbid equal-valued occurrences; the one-item case checks that it did not move insertion ahead of lookup. A **regression check** repeats an established expectation to catch a previously correct behavior becoming wrong after a change. It is not the claim that every possible regression has been excluded.

The same disciplined sequence applies to a syntax error: read the actual error, identify the affected statement, make the local correction, and execute again. Do not report a successful run before seeing one. If execution is unavailable in the interview environment, distinguish a manual trace from an executed test rather than saying “all tests pass.”

```text
expected behavior
      |
      v
observed contradiction
      |
      v
small trace identifies the faulty state transition
      |
      v
local correction -> repeat the failing check -> focused suite
```

This is local debugging of an understood design. If the approach itself lacks a needed invariant or violates a newly discovered constraint, a local edit may not be enough. The next study unit addresses recovering when the larger reasoning is stuck.

**Try it:** a proposed repair inserts the current value before lookup so the complement is “definitely in the map.” What should the test `[3]`, target six, reveal?

**Answer:** the current three becomes its own partner, producing `(0,0)` even though no two distinct occurrences exist. The defect is an invalid state boundary, not absence of data. Fix the lookup condition while preserving lookup-before-insertion order.

## 1.4.4.5 Add broader evidence without confusing it with proof

An **independent oracle** solves a small case through a different direct method. For two-sum, enumerate distinct position pairs and ask whether any has the target sum. This is slower than the selected approach but simple enough for bounded exhaustive comparison. For a returned result, still check its own positions and sum; matching an existence flag alone cannot detect a fabricated pair.

The optional appendix enumerates short integer inputs and targets. It compares the function with pair enumeration and checks input preservation. Such an experiment can expose combinations missed by hand-picked examples. Its finite scope does not replace the correctness argument in 1.4.3, establish a performance bound, or prove behavior for inputs outside the agreed domain.

You do not need to build an exhaustive harness during every short interview. The focused contract cases usually communicate more than a large unexplained test loop. The appendix is preparation evidence: it lets you investigate the implementation after the concise interview-sized checks are understood.

Tests also need an honest boundary in a backend or GenAI task. A local response-builder test can check the request fields it produces without proving that a real provider accepts the request. A model answer's nonempty citation field can establish an output shape without establishing that its cited text supports the answer. A **citation** identifies supporting material; verifying actual support requires a stronger oracle than checking a string's presence. State what was substituted, what actually executed, and what remains to be evaluated.

For this lesson, the function has no external dependency and the examples call the real function directly. No integration with a model, database, or service is hidden behind the passing unit tests. The deliberately wrong variants in the appendix are negative controls: known defects that our contract checks should reject. They are not alternative production implementations.

## 1.4.4.6 Close the loop with a factual status statement

After the focused run, report the result, the important cases, and any boundary of the evidence. A useful hypothetical close-out is:

> The function returns one valid original-position pair or `None` without changing the input. I ran the focused suite covering ordinary matches, index zero, duplicates, absence, input preservation, and repeated calls; it passed. The earlier proof supplies the general correctness argument, and the cost remains expected/amortized linear under the stated hashing assumptions. I have not measured performance at the maximum input size.

Use that wording only if the run happened. When only a manual trace was possible, say which cases you traced and what they showed. A test count alone does not describe coverage, and one good output does not justify claiming the rest were checked.

Avoid broad refactoring after a successful focused check unless a remaining problem requires it. A rename or compact rewrite can change indentation, mutation order, or state scope. If you do change the implementation, verify the resulting version rather than relying on an earlier run of different code. Conversely, do not broaden testing indefinitely once the authorized scope and required evidence have been satisfied; use the remaining interview time to answer questions and explain limitations.

**Independent exercise:** a function returns `(2,3)` for `[2,4,3,3]`, target six. A test expects exactly `(0,1)` and fails. Decide whether to change the implementation, the test, or the contract. Explain what evidence you need before editing.

**Solution:** consult the agreed output rule. Under our any-valid-pair contract, `(2,3)` is correct because the positions differ and both values are three. The exact tuple assertion overconstrains the result, so replace it with a contract-based pair check and retain the absence check separately. If the interviewer had required a specific tie rule, that would instead be a real implementation requirement. A failing assertion identifies a disagreement; it does not by itself establish which side is wrong.

## Complete runnable reference

Copy this block into `two_sum_interview.py` and run `python3 two_sum_interview.py` with CPython 3.13. It includes the implementation and focused tests, with no earlier-block dependency. Its command-line runner should report four test methods and `OK`. Keep assertions enabled for the small inline and appendix checks; Python can omit plain `assert` statements when optimization is requested. Explicit input validation, if required by a wider API, should not rely on those optional assertions.

```python
import unittest


def two_sum(values, target):
    seen = {}
    for index, value in enumerate(values):
        needed = target - value
        if needed in seen:
            return seen[needed], index
        if value not in seen:
            seen[value] = index
    return None


class TwoSumTests(unittest.TestCase):
    def assert_pair(self, values, target, answer):
        self.assertIsInstance(answer, tuple)
        self.assertEqual(len(answer), 2)
        left, right = answer
        self.assertIs(type(left), int)
        self.assertIs(type(right), int)
        self.assertTrue(0 <= left < len(values))
        self.assertTrue(0 <= right < len(values))
        self.assertNotEqual(left, right)
        self.assertEqual(values[left] + values[right], target)

    def test_examples(self):
        cases = [
            ([], 10, False),
            ([3], 6, False),
            ([3, 3], 6, True),
            ([4, 6], 10, True),
            ([-2, 5], 3, True),
            ([0, 0], 0, True),
            ([1, 2], 9, False),
            ([8, 1, 6, 4], 10, True),
        ]
        for values, target, exists in cases:
            with self.subTest(values=values, target=target):
                answer = two_sum(values, target)
                if exists:
                    self.assert_pair(values, target, answer)
                else:
                    self.assertIsNone(answer)

    def test_any_valid_pair(self):
        values = [2, 4, 3, 3]
        self.assert_pair(values, 6, two_sum(values, 6))

    def test_input_unchanged(self):
        for values, target in [([8, 1, 6, 4], 10), ([5, 4, 3], 99)]:
            before = values.copy()
            two_sum(values, target)
            self.assertEqual(values, before)

    def test_calls_are_independent(self):
        self.assertIsNone(two_sum([4], 10))
        self.assertIsNone(two_sum([6], 10))
        self.assert_pair([3, 3], 6, two_sum([3, 3], 6))

if __name__ == '__main__':
    unittest.main()
```

## Closing thought

Code is where an agreed idea becomes a sequence of state changes, and tests make selected parts of that translation observable. Explain the decisions that protect the contract, investigate mismatches without moving the goalposts, and report only the evidence the final version actually earned.

## Appendix: oracle comparison and known-defect detection

Run this block after loading the complete reference without running its command-line guard, or append it after the class definitions and before the guard when using a single script. The guide's focused runner can also be used independently. The appendix calls the function directly; it does not count generated inputs as additional `unittest` test methods.

```python
from itertools import combinations, product

checker = TwoSumTests('test_examples')
comparisons = 0
for size in range(7):
    for items in product((-1, 0, 2), repeat=size):
        for target in range(-3, 5):
            comparisons += 1
            values = list(items)
            before = values.copy()
            exists = any(values[i] + values[j] == target
                         for i, j in combinations(range(size), 2))
            answer = two_sum(values, target)
            if exists:
                checker.assert_pair(values, target, answer)
            else:
                checker.assertIsNone(answer)
            checker.assertEqual(values, before)
            tuple_answer = two_sum(items, target)
            if exists:
                checker.assert_pair(items, target, tuple_answer)
            else:
                checker.assertIsNone(tuple_answer)


def truthiness_bug(values, target):
    seen = {}
    for index, value in enumerate(values):
        earlier = seen.get(target - value)
        if earlier:
            return earlier, index
        if value not in seen:
            seen[value] = index
    return None


def insertion_order_bug(values, target):
    seen = {}
    for index, value in enumerate(values):
        seen[value] = index
        if target - value in seen:
            return seen[target - value], index
    return None


def premature_return_bug(values, target):
    seen = {}
    for index, value in enumerate(values):
        if target - value in seen:
            return seen[target - value], index
        seen[value] = index
        return None
    return None

# Expected assertion failures demonstrate that each defect is detected.
with checker.assertRaises(AssertionError):
    checker.assert_pair([4, 6], 10, truthiness_bug([4, 6], 10))
with checker.assertRaises(AssertionError):
    checker.assert_pair([3], 6, insertion_order_bug([3], 6))
with checker.assertRaises(AssertionError):
    checker.assert_pair([8, 1, 6, 4], 10,
                        premature_return_bug([8, 1, 6, 4], 10))

large = 1 << 200
checker.assert_pair([large, 5, -large], 0,
                    two_sum([large, 5, -large], 0))
print(f'{comparisons} oracle comparisons passed; three known defects detected')
```

`assertRaises` expects the specified exception from its block; here that exception is the contract assertion rejecting a deliberately defective result. An unexpected result that slips through would make the negative-control experiment fail. The large-integer example checks arithmetic correctness beyond a fixed machine width; it is not evidence of constant-cost arithmetic for arbitrary integer sizes. No wall-clock benchmark or external-system behavior is claimed.

## Sources

- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), current guidance checked on the verification date, Problem solving, Coding, and Testing sections. Supports planning, clear implementation, and testing before declaring completion. The narration examples are author-created practice suggestions.
- Python 3.13 documentation, [`unittest`](https://docs.python.org/3.13/library/unittest.html), including [`TestCase.subTest`](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.subTest). Supports test discovery naming, assertion methods, subtests, suite loading, and runner reporting used here.
- Python 3.13 documentation, [Built-in Types: Mapping Types, `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict) and [Truth Value Testing](https://docs.python.org/3.13/library/stdtypes.html#truth-value-testing). Support dictionary membership and `get`, zero's false truth value, and the distinction between a valid stored index and absence.
- Python 3.13 documentation, [Built-in Functions: `enumerate`](https://docs.python.org/3.13/library/functions.html#enumerate), and language reference, [The `assert` statement](https://docs.python.org/3.13/reference/simple_stmts.html#the-assert-statement). Support original-position iteration and the qualification that plain assertions may be omitted under optimization.

Verification: all three guided Python blocks executed successfully with assertions enabled on CPython 3.13.11. The focused unittest runner reported four passing test methods. The complete reference was also saved to a temporary Python file and executed independently, reporting four tests and OK with a successful exit status. The reference-plus-appendix checks passed 8,744 oracle-comparison cases for both list and tuple inputs and detected all three deliberately defective variants through expected assertion failures. Checks covered index zero, duplicate and negative values, zero, absence, input preservation, independent calls, and a large-integer pair. All seven primary-source URLs returned HTTP 200 and documentation anchors were checked. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All twenty-two QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No maximum-size timing benchmark, external integration, backend or UI flow, model-quality evaluation, or interview outcome was tested; those are not supplied by this standalone function lesson.

Verified on: 2026-12-09
