<a id="topic-1-2-2"></a>

# 1.2.2 Hashing: frequency maps, two-sum family, grouping

A batch contains a million event records. You need to know how many times each status appeared, whether two amounts cancel, and which records describe the same logical item. Comparing every new record with every earlier one would repeatedly answer questions whose answers could have been remembered.

A hash map lets the next record ask a direct question about earlier records. The important design choice is what to remember. A set can answer whether something appeared; one stored position can recover a matching pair; a count can account for every occurrence. Storing the wrong kind of summary can make a fast algorithm answer the wrong question.

**Scope:** only [study unit 1.2.2](README.md#topic-1-2-2). Prerequisites are [1.1.3 Containers and hashing](QA-1.1-foundations.md#topic-1-1-3), [1.1.4 Counter and defaultdict](QA-1.1-foundations.md#topic-1-1-4), and [1.2.1 Sequence patterns and prefix sums](QA-1.2.1-arrays-and-strings.md#topic-1-2-1). The container mechanics have already been taught; here we use them to derive algorithms. All service scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Copy the Python blocks in order into one file and run `python3 filename.py` with assertions enabled. The numeric algorithms assume integer values and targets. Functions consume finite iterables unless stated otherwise; inputs are assumed to satisfy their documented types rather than being fully validated. Complexity statements use bounded-cost arithmetic, hashing, and equality with well-distributed hashes. Expected linear time includes amortized insertion work and is not a worst-case collision guarantee. Auxiliary space excludes input and returned output.

## Choose the information that must survive

The hash table in [1.1.3](QA-1.1-foundations.md#topic-1-1-3) uses a key's hash to locate candidate entries and equality to distinguish keys. The algorithm's job is to choose that key and its associated information. Ask what question the next input item will need to answer, then retain enough information to answer it.

| Required answer | Useful stored state | Information it loses |
| --- | --- | --- |
| Has this value appeared? | A set of values | Counts and positions |
| Where did it first appear? | Value to earliest index | Other occurrence positions |
| How often did it appear? | Value to count | Individual record identities |
| Which records belong together? | Group key to list of records | Nothing within a group unless transformed |

A **frequency map** associates each distinct value with its occurrence count. It represents a **multiset**, a collection in which repeated equal values matter. A set represents only membership: `['retry', 'retry', 'ok']` and `['retry', 'ok']` have the same set but different multisets.

To count occurrences, start with an empty dictionary. After processing a prefix of the input, maintain the invariant that `counts[value]` is exactly its count within that prefix. Reading zero for a missing key and adding one preserves the invariant when the next value arrives.

```python
from collections import Counter


def frequencies(values):
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


statuses = ["retry", "retry", "ok"]
assert frequencies(iter(statuses)) == {"retry": 2, "ok": 1}
assert frequencies([]) == {}
assert frequencies(statuses) == dict(Counter(statuses))
assert set(statuses) == set(["retry", "ok"])
assert Counter(statuses) != Counter(["retry", "ok"])
```

For `n` observations and `u` distinct keys, counting takes expected `O(n)` time and `O(u)` returned storage, with `O(1)` auxiliary state beyond that output. `Counter` provides the same common counting task without a manual loop. Its missing-key behavior and signed-count operations were covered in 1.1.4; a missing read returns zero without inserting a key.

Equal keys mean equal according to Python's equality rules, not necessarily according to the distinctions your application intends. For example, `1`, `1.0`, and `True` compare equal and can address the same dictionary entry. If an identifier domain requires those to be distinct, validate its types or define a key that encodes the required type distinction. A tuple only preserves distinctions present in its components' equality rules.

Exact frequency counts cannot have bounded storage for an unbounded stream of distinct keys. Reading from an iterator removes the need to materialize the input, but `u` can still grow without bound. Keeping a time window changes what is being counted; moving counts into a database moves storage and coordination elsewhere. Neither is a free replacement for the original all-history requirement.

## Two-sum: query the past before recording the present

For a current value `x`, define its **complement** as `target - x`. Instead of checking `x` against every earlier value, look up that complement. Store each earlier value with its earliest position, making the returned result deterministic: the function returns at the first matching right position and chooses the earliest stored left position for it.

```text
values: [3, 3]        target: 6

index 0: need 3 -> absent; then record 3 -> 0
index 1: need 3 -> found at 0; return (0, 1)
```

Before processing position `j`, the dictionary contains only positions smaller than `j`. Querying before insertion preserves the distinct-position requirement. Inserting first would let a lone `3` match itself when the target is `6`. A set of earlier values can detect existence, but it cannot recover positions without storing more information.

Counting every matching pair requires a frequency map rather than one saved index. If the complement has appeared `c` times, the current position completes exactly `c` pairs. Each pair is counted once, when its later endpoint arrives. Repeated values are separate observations: three copies of `3` produce three index pairs for target `6`, even though they produce only one distinct value pair `(3, 3)`.

```python
from collections import Counter


def two_sum(values, target):
    first_position = {}
    for position, value in enumerate(values):
        complement = target - value
        if complement in first_position:
            return first_position[complement], position
        first_position.setdefault(value, position)
    return None


def count_pairs(values, target):
    earlier = Counter()
    pairs = 0
    for value in values:
        pairs += earlier[target - value]
        earlier[value] += 1
    return pairs


assert two_sum([], 6) is None
assert two_sum([3], 6) is None
assert two_sum([3, 3], 6) == (0, 1)
assert two_sum([2, 2, 7], 9) == (0, 2)
assert two_sum([5, -2, 8], 6) == (1, 2)
assert count_pairs([3, 3, 3], 6) == 3
assert count_pairs([1, 1, 2, 2], 3) == 4
assert count_pairs([-2, 0, 2], 0) == 1
```

`setdefault` inserts a position only when the key is absent. Replacing it with unconditional assignment would still find a valid pair, but would change which duplicate position is returned. That would violate this function's stated earliest-left-position policy.

Both functions take expected `O(n)` time and `O(u)` auxiliary space, where `u` is the number of distinct input values seen. Counting pairs returns one integer even when the answer is `n*(n-1)/2`. Actually listing every matching pair would require output work proportional to the number of pairs; an `O(n)` counting algorithm cannot establish an `O(n)` enumeration guarantee.

For already-sorted input, [1.2.1's two-pointer scan](QA-1.2.1-arrays-and-strings.md#topic-1-2-1) uses constant auxiliary space to find any pair. Sorting unsorted input first provides another route, with `O(n log n)` sorting work, but positions must travel with their original values if the answer needs original indices. Hashing trades additional memory for avoiding that initial sort. Three-sum can fix one element and solve a two-sum subproblem on the remainder; duplicate-value output rules then need separate handling. Repeatedly applying two-sum does not make that expanded problem linear.

## Prefix sums turn contiguous ranges into lookup questions

The previous lesson established that a range sum is the difference between two prefix totals. If the current total is `s` and the desired range sum is `target`, its earlier boundary must have prefix total `s - target`. Counting how many such boundaries occurred is another frequency-map problem.

Initialize the earlier-prefix counts with `{0: 1}`. This represents the empty prefix before the first input value, allowing ranges that begin at position zero. At each position, query the count needed for the current endpoint, then insert the current prefix. That ordering counts only nonempty ranges.

```text
values: [0, 0]                 target: 0
start: count of prefix 0 = 1   answer = 0
first: add 1 matching prefix   answer = 1; count becomes 2
next:  add 2 matching prefixes answer = 3; count becomes 3
```

The three ranges are the first zero, the second zero, and both zeros together. A set of prefix totals would collapse the earlier boundaries and undercount them.

```python
from collections import Counter


def count_ranges(values, target):
    prefixes = Counter({0: 1})
    total = matches = 0
    for value in values:
        total += value
        matches += prefixes[total - target]
        prefixes[total] += 1
    return matches


assert count_ranges([], 0) == 0
assert count_ranges([0, 0], 0) == 3
assert count_ranges([1, -1, 1], 1) == 3
assert count_ranges([4, -3], 1) == 1
assert count_ranges([2, 2], 1) == 0
```

The invariant is that, before inserting a newly computed prefix, the map contains every strictly earlier prefix boundary with its multiplicity. Every earlier matching boundary yields one distinct range ending here, and every valid range ending here has exactly one such boundary. Adding those counts at successive endpoints counts every nonempty valid range exactly once.

This takes expected `O(n)` time and up to `O(n)` auxiliary space. It handles negative values because the proof uses an arithmetic identity, not a monotonic sum condition. It counts matches without retaining their start and end positions. To enumerate ranges instead, store lists of prefix positions and account for the potentially quadratic output.

If a hypothetical accounting batch contains refunds, representing them as negative integers does not invalidate this range-counting mechanism. Real monetary values still need an explicit unit and representation: the examples use integer arithmetic and do not establish reliable exact-equality behavior for binary floating-point money calculations.

## Grouping: the key must encode the intended equivalence

Suppose words belong together when they contain the same code points with the same multiplicities. A **canonical representation** gives every member of one group the same key and gives different groups different keys. Sorting the code points into a tuple provides that representation for anagrams: `"eat"`, `"tea"`, and `"ate"` all become `('a', 'e', 't')`.

The tuple is hashable because its components are hashable strings. A list returned directly by `sorted` would not be a valid dictionary key. A set of code points would be hashable only after an additional conversion such as `frozenset`, but would still express the wrong grouping rule: `"ab"` and `"abb"` have the same distinct characters and different multiplicities.

```python
from collections import defaultdict
from unicodedata import normalize


def group_anagrams(words):
    groups = defaultdict(list)
    for word in words:
        key = tuple(sorted(word))
        groups[key].append(word)
    return list(groups.values())


assert group_anagrams([]) == []
assert group_anagrams(["eat", "tea", "tan", "ate"]) == [
    ["eat", "tea", "ate"], ["tan"]
]
assert group_anagrams(["ab", "abb", "ba", "", ""]) == [
    ["ab", "ba"], ["abb"], ["", ""]
]
assert group_anagrams(["A", "a"]) == [["A"], ["a"]]
assert group_anagrams(["\u00e9", "e\u0301"]) == [["\u00e9"], ["e\u0301"]]
assert normalize("NFC", "e\u0301") == "\u00e9"
```

`defaultdict(list)` creates a fresh list for each missing group, as established in [1.1.4](QA-1.1-foundations.md#topic-1-1-4). Group members retain input order. Groups appear in the order their keys are first encountered because dictionaries preserve insertion order; no explicit sorting of the groups occurs. These ordering promises are part of this function's behavior, not a consequence of anagrams themselves.

The function compares exact code-point multisets. **Unicode normalization** transforms text to a selected standardized representation; the example uses NFC, the form that performs canonical decomposition followed by composition. It shows that a precomposed accented letter and a letter followed by a combining accent can be normalized to the same string, even though the grouping function keeps their original representations separate. Normalization is not applied implicitly. Case folding, a transformation intended for caseless matching, is another separate policy. If a product needs either transformation, define when it is applied and whether original text remains in the output.

For `m` words with lengths `L1, ..., Lm`, key construction and expected dictionary work together take `O(m + sum(Li * log(Li+1)))` time under bounded-cost code-point comparisons and ordinary hashing assumptions. The `m` term matters for empty words. Hashing or comparing a tuple signature can inspect its contents; it is not constant-time merely because it is a tuple. Peak additional storage is `O(m + sum(Li))`: group lists hold input-string references while signatures can hold code-point references. This is an upper bound; equivalent signatures are not all retained as separate dictionary keys.

For a fixed, explicitly restricted alphabet of size `A`, a tuple of `A` character counts is another canonical representation. Building and looking up such keys costs expected `O(sum(Li) + m*A)` time and requires checking the alphabet constraint. Treating `A` as constant is justified for lowercase ASCII letters, not arbitrary Unicode input. Sorting signatures is a simpler general baseline when the alphabet is not restricted.

Sorting all records by canonical key is an alternative when hash-table memory is undesirable or grouped output can be processed sequentially. That introduces sorting costs and may change group order. For data that does not fit in memory, changing the storage and processing model is more important than replacing one dictionary expression with another.

## A collision is different from an incorrect grouping key

A hash collision means unequal keys have the same hash. Python dictionaries retain the keys and use equality to distinguish them; equal hashes alone do not make records equivalent. By contrast, using a lossy canonical representation can create equal keys for records that should differ. No dictionary implementation can repair that application-level mistake.

This experiment deliberately gives every key the same hash while preserving meaningful equality. The labels must not be mutated while the objects are used as keys.

```python
class CollidingKey:
    def __init__(self, label):
        self.label = label

    def __hash__(self):
        return 0

    def __eq__(self, other):
        if not isinstance(other, CollidingKey):
            return NotImplemented
        return self.label == other.label


left, right = CollidingKey("left"), CollidingKey("right")
assert hash(left) == hash(right)
assert left != right
mapping = {left: "L", right: "R"}
assert len(mapping) == 2
assert mapping[CollidingKey("left")] == "L"
assert mapping[CollidingKey("right")] == "R"
```

`__hash__` supplies the hash and `__eq__` supplies equality. Returning `NotImplemented` for an unrelated type allows Python's comparison protocol to handle the unsupported comparison. The experiment proves that these collisions do not merge the entries; it does not measure lookup performance. Collision-heavy workloads can require much more probing, including expensive rebuilds, as qualified in 1.1.3. Arbitrary user-defined hashing and equality methods can add their own work or exceptions.

A key whose equality-relevant state changes after insertion can become inconsistent with its table placement. Prefer stable immutable key components and obey the rule that equal keys have equal hashes. Python's built-in `hash()` is also not a persistent record identifier: string hashes are salted by default and are not predictable across separate interpreter invocations. Storing only `hash(canonical_key)` would discard the equality information that distinguishes collisions and can additionally break cross-process identity assumptions.

Operational limits remain necessary. Bound externally controlled key lengths and distinct-key counts where the workload requires limits; expected constant-time table work does not bound normalization, key construction, or retained payload sizes. If a batch fails halfway through, these local maps provide no resume checkpoint or recovery log. Retrying the entire batch may be acceptable for a pure function, but replaying updates to an external counter needs an explicit duplicate-handling design.

## Try it yourself: keep customer scopes separate

A hypothetical reconciliation service receives `(tenant_id, amount)` events. A tenant is an independently authorized customer group. Count all pairs of distinct input positions whose amounts sum to a target, but only when both events belong to the same tenant. Repeated identical events count as repeated observations; this exercise does not deduplicate event identities.

Before reading the solution, decide what must be in the lookup key. Predict the answer for `[("a", 3), ("b", 3)]` at target `6`, then for `[("a", 3), ("a", 3), ("a", 3)]`. Explain why using a global amount count is wrong even when the arithmetic is correct.

### Solution and reasoning

Store counts under `(tenant_id, amount)`, and query `(tenant_id, target - amount)` before inserting the new event. The earlier-occurrence invariant is the same as in `count_pairs`, but it is now scoped by customer. The two examples have answers zero and three respectively.

```python
from collections import Counter


def count_tenant_pairs(events, target):
    earlier = Counter()
    pairs = 0
    for tenant_id, amount in events:
        pairs += earlier[(tenant_id, target - amount)]
        earlier[(tenant_id, amount)] += 1
    return pairs


assert count_tenant_pairs([("a", 3), ("b", 3)], 6) == 0
assert count_tenant_pairs([("a", 3)] * 3, 6) == 3
assert count_tenant_pairs(
    [("a", 1), ("b", 2), ("a", 2), ("b", 1)], 3
) == 2
assert count_tenant_pairs([], 0) == 0
```

Tenant IDs are assumed to be strings, and amounts and targets integers. Expected processing time is `O(n)` for bounded-length IDs, and auxiliary space is `O(u)`, where `u` counts distinct `(tenant_id, amount)` keys. Long identifiers add hashing and equality work. Counts remain local to this invocation and disappear when it finishes.

Including a tenant ID in a key prevents accidental cross-tenant matching in this computation. It does not authenticate the sender or establish permission to read those events. Application authorization must supply trusted tenant scope. Similarly, dictionary read-modify-write steps do not provide an indivisible transaction across concurrent writers or coordinate different processes; those guarantees must come from an appropriate concurrency and storage design.

## Verify against independent small searches

A **test oracle** is a separate way to compute an expected result. Enumerating all pairs and all contiguous ranges is slow but straightforward on short inputs. The following checks compare optimized lookup algorithms with those enumerations, and verify grouping against character multiplicities rather than sorted signatures. Append this block after the preceding definitions.

```python
from collections import Counter
from itertools import product

for length in range(6):
    for values in product((-2, 0, 2, 3), repeat=length):
        assert frequencies(iter(values)) == {
            value: values.count(value) for value in set(values)
        }
        for target in range(-4, 7):
            pairs = [
                (i, j)
                for i in range(length)
                for j in range(i + 1, length)
                if values[i] + values[j] == target
            ]
            pair = two_sum(iter(values), target)
            if pairs:
                expected = min(pairs, key=lambda pair: (pair[1], pair[0]))
                assert pair == expected
            else:
                assert pair is None
            assert count_pairs(iter(values), target) == len(pairs)
            ranges = sum(
                sum(values[left:right]) == target
                for left in range(length)
                for right in range(left + 1, length + 1)
            )
            assert count_ranges(iter(values), target) == ranges

word_choices = ("", "a", "ab", "ba", "abb", "bba", "A")
for length in range(5):
    for words in product(word_choices, repeat=length):
        expected_groups = []
        for word in words:
            for group in expected_groups:
                if Counter(word) == Counter(group[0]):
                    group.append(word)
                    break
            else:
                expected_groups.append([word])
        assert group_anagrams(iter(words)) == expected_groups

choices = (("a", 0), ("a", 2), ("b", 0), ("b", 2))
for length in range(6):
    for events in product(choices, repeat=length):
        for target in (0, 2, 4):
            expected = sum(
                events[i][0] == events[j][0]
                and events[i][1] + events[j][1] == target
                for i in range(length)
                for j in range(i + 1, length)
            )
            assert count_tenant_pairs(iter(events), target) == expected

try:
    frequencies([[1], [1]])
except TypeError:
    pass
else:
    raise AssertionError("list keys must be rejected as unhashable")
```

These checks cover empty inputs, duplicate values, negative amounts, absent matches, exact pair-selection policy, empty strings, group ordering, and customer separation. The final check makes the hashability precondition observable rather than silently coercing a value into a different identity. The searches verify finite cases; the invariants explain why the algorithms generalize. No timing or memory benchmark is implied.

## Closing thought

A hash map remembers answers only to the questions encoded in its keys and values. Choose that representation carefully, and repeated searching becomes lookup; choose it carelessly, and the algorithm loses distinctions no amount of speed can recover.

## Sources

- [Python 3.13: collections — Counter and defaultdict](https://docs.python.org/3.13/library/collections.html#collections.Counter) — counting, missing counts, insertion order, and group-list factories. The prerequisite foundations lesson covers their runtime cost qualifications.
- [Python 3.13: Built-in Types — Mapping Types, dict](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict) — hashable keys, equal numeric keys, insertion order, `get`, and `setdefault`; the same document defines strings and case folding.
- [Python 3.13 Data Model: object.__hash__](https://docs.python.org/3.13/reference/datamodel.html#object.__hash__) — hash/equality contracts, custom key behavior, and default string hash salting across processes.
- [Python 3.13: unicodedata.normalize](https://docs.python.org/3.13/library/unicodedata.html#unicodedata.normalize) — canonical normalization, NFC, and equivalent composed/decomposed text representations.

Verification evidence: all seven Python blocks were executed in order with assertions enabled on CPython 3.13.11. They passed, including 15,015 numeric sequence/target cases checked against pair and range enumeration, 2,801 word sequences checked against count-based grouping, and 4,095 tenant sequence/target cases checked against scoped pair enumeration. Relative links, roadmap ID, ASCII diagram widths, and the four source documents were checked. These are correctness experiments, not timing or memory measurements; no unresolved factual verification gap was identified within the stated scope.

Verified on: 2026-12-08
