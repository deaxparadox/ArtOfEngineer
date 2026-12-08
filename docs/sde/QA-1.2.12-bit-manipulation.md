<a id="topic-1-2-12"></a>

# 1.2.12 Bit manipulation: XOR tricks and masks

A workflow runner has four optional capabilities. A set of names such as `{'search', 'generate'}` is a clear representation. Another component, however, expects one integer describing the same choices. Which number represents those two capabilities, how do we add one without disturbing the others, and what happens when an unfamiliar bit arrives?

The arithmetic is small; the meaning deserves care. A bit pattern can represent a set of independent choices, a bounded binary field, or the parity of repeated values. We will construct those interpretations before using the short expressions they make possible. An expression that is correct for one interpretation can be wrong for another.

**Scope:** only [study unit 1.2.12](README.md#topic-1-2-12): binary representation, flag masks, Python integer-width behavior, XOR cancellation, useful set-bit operations, and subset enumeration by masks. Prerequisites are [1.1.1 Complexity](QA-1.1-foundations.md#topic-1-1-1), [1.2.2 Hashing and frequency maps](QA-1.2.2-hashing.md#topic-1-2-2), and [1.2.9 Subsets and backtracking](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9). Basic Python arithmetic, functions, loops, and lists are assumed. The workflow scenario is hypothetical; capability bits here describe data and do not establish authorization.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled. Partial sketches use `text` fences; the complete reference later is self-contained. Inputs have the documented integer types; functions validate signs, width, and conflicting updates where shown, rather than implementing general type validation. Mask values are nonnegative unless a section explicitly examines negative integers. Inputs are finite and not concurrently mutated. The initial cost model treats bounded-width integer operations as constant-cost; the later cost section states the limits of that model in Python.

## 1.2.12.1 Give every independent choice its own position

A **bit** is a binary digit, either zero or one. Decimal notation assigns positions values `1, 10, 100, ...`; binary notation assigns them `1, 2, 4, 8, ...`. Number positions from zero at the right. A one at position `i` contributes `2**i` to a nonnegative integer's value.

For four capability positions, assign search to zero, fetch to one, generate to two, and audit to three:

```text
position       3         2          1       0
meaning        audit     generate   fetch   search
place value    8         4          2       1
selected       0         1          0       1
```

The selected row is binary `0101`, whose decimal value is `4 + 1 = 5`. Leading zeros help us see the four-position field but do not change the integer. In Python, `0b0101` is a binary integer literal, not a string.

A **mask** is a bit pattern used to select or describe positions. A single-bit mask identifies one position. Shifting `1` left by `i`, written `1 << i`, creates the value `2**i`, placing its only one at that position. Name these masks rather than scattering unexplained numbers through application code.

```python
SEARCH = 1 << 0
FETCH = 1 << 1
GENERATE = 1 << 2
AUDIT = 1 << 3

flags = SEARCH | GENERATE
assert flags == 0b0101 == 5
assert format(flags, '04b') == '0101'
```

We will explain `|` next. The format specification `'04b'` asks for binary digits with at least four positions, padded with zeros. It changes presentation, not the integer's range: formatting a larger value does not truncate it.

Why not assign consecutive labels `1,2,3,4`? If each capability is independent, a combined value must reveal exactly which ones were selected. Label three already has binary pattern `0011`, indistinguishable from combining labels one and two. Distinct powers of two avoid that collision.

A set of names remains preferable when clarity and a changing collection of names matter more than integer interchange. A mask becomes useful when the position mapping is stable and the surrounding system explicitly uses that representation. Compactness alone does not justify an undocumented encoding.

## 1.2.12.2 The operators act on each position separately

For one position, AND keeps a one only when both inputs have one. OR keeps a one when either has one. **Exclusive OR**, abbreviated **XOR**, keeps a one when the inputs differ. Python writes them `&`, `|`, and `^`.

| Left bit | Right bit | AND `&` | OR `\|` | XOR `^` |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 | 1 |
| 1 | 0 | 0 | 1 | 1 |
| 1 | 1 | 1 | 1 | 0 |

Apply that table independently across aligned positions:

```text
existing       0101   search and generate
add fetch      0010
OR result      0111

existing       0101
test generate  0100
AND result     0100   nonzero: generate is present

existing       0101
toggle search  0001
XOR result     0100   search changed from present to absent
```

OR is suitable for setting a flag because setting it twice leaves it set. XOR is suitable for toggling, meaning changing a zero to one or a one to zero. Applying a toggle twice restores the original pattern; it does not express “make this enabled.” That distinction matters when an update is retried.

```python
assert (flags | FETCH) == 0b0111
assert (flags & GENERATE) != 0
assert (flags & FETCH) == 0
assert ((flags | FETCH) | FETCH) == (flags | FETCH)
assert ((flags ^ FETCH) ^ FETCH) == flags
```

The Boolean operators `and` and `or` are different. They decide which operand to return based on truth, rather than combining corresponding integer bits. For example, `flags and FETCH` returns `FETCH` because `flags` is nonzero, even though fetch is absent. Use the bitwise operators for mask algebra.

A multi-position requirement introduces another distinction. Testing any requested flag asks whether the intersection is nonempty. Testing all requested flags asks whether the intersection equals the entire requested mask.

```python
required = SEARCH | FETCH
assert (flags & required) != 0        # At least search is present.
assert (flags & required) != required # Fetch is missing.
assert (flags & 0) == 0               # No requirements are unmet.
```

Thus `(flags & required) == required` checks all, while `(flags & required) != 0` checks any. For `required=0`, the all test is true and the any test is false. This is consistent: every member of an empty requirement set is present, but there is no requested member to find.

Use parentheses to make those comparisons visible. In particular, Python's `&` binds more tightly than `|`; `flags & SEARCH | FETCH` means `(flags & SEARCH) | FETCH`, not an intersection with both requested positions. For a combined requirement, write `flags & (SEARCH | FETCH)` explicitly.

**Try it:** with `flags=0b0101`, what does `flags & (SEARCH | AUDIT)` produce? Does that mean both requested capabilities are present?

**Answer:** it produces `0b0001`, because search is present and audit is absent. A nonzero intersection proves any, not all. The combined required mask is `0b1001`, which differs from that result.

## 1.2.12.3 Clearing a flag exposes Python's width model

To clear generate, we want to keep every position except position two. **Complement**, written `~x`, flips the conceptual bits of an integer. AND with the complement of the bit to remove preserves every other position:

```python
assert (flags & ~GENERATE) == SEARCH
assert (flags & ~GENERATE & ~GENERATE) == SEARCH
```

The displayed low four positions explain the intended operation:

```text
flags          0101
keep positions 1011   low four bits of ~GENERATE
AND result     0001
```

There is a trap in calling `1011` the entire value of `~GENERATE`. Python integers do not have a default four-, thirty-two-, or sixty-four-bit width. Their bitwise behavior is defined as if signed integers used **two's complement with infinitely many sign bits**. In a finite two's-complement field, negative numbers have a leading sign bit set; extending a negative value to a wider field repeats that leading one. Python's model behaves as if that extension never ends. This is a definition of results, not a claim about an infinite physical allocation.

For Python integers, `~x == -x - 1`. Consequently `~4` is `-5`, not eleven, and `~0` is `-1`. AND with a nonnegative `flags` still clears correctly: positions above its highest one contribute zeros, so the negative complement cannot introduce higher set positions.

To invert a field with exactly `width` positions, first define its universe. `full = (1 << width) - 1` has ones precisely in positions zero through `width-1`. Within that universe, `(~flags) & full` flips the selected field and discards conceptual higher positions. Equivalently, `flags ^ full` flips every allowed position, provided `flags` already fits the field.

We should reject unknown positions when the contract requires a bounded field. Checking `mask.bit_length()` tells us how many positions a nonnegative value needs; zero needs zero. That check avoids constructing a potentially enormous `full` mask just to discover that an input fits.

```python
def checked_mask(mask, width):
    if width < 0:
        raise ValueError('width must be nonnegative')
    if mask < 0 or mask.bit_length() > width:
        raise ValueError('mask must fit the unsigned field')
    return mask


def invert_width(mask, width):
    checked_mask(mask, width)
    full = (1 << width) - 1
    return mask ^ full

assert ~0b0101 == -6
assert invert_width(0b0101, 4) == 0b1010
assert invert_width(0, 0) == 0
```

A zero-width field accepts only zero. For four positions, `checked_mask(16, 4)` rejects binary `10000` rather than quietly hiding an unfamiliar position. This is an application validation choice; Python itself happily represents sixteen.

Right shift also needs a signed interpretation. For a nonnegative integer, `x >> k` removes the lowest `k` positions, equivalent to integer division by `2**k` rounded down. For negative integers, Python still rounds down: `-3 >> 1` is `-2`, not `-1`. It does not shift zeros into a fixed-width sign position. A negative shift count raises `ValueError`.

```python
assert (0b1101 >> 2) == 0b0011
assert (-3 >> 1) == -2
assert ((-3 & 0b1111) >> 1) == 0b0110
```

The last expression first keeps the low four bits, turning the value into nonnegative `1101`, and then shifts that unsigned field. It illustrates an explicit width interpretation, not a general replacement for signed division. When crossing a binary protocol boundary, width, signedness, and byte order must all be agreed separately; writing an integer as binary digits does not specify them.

### Make updates express the intended operation

We can now implement a bounded flag update. The caller supplies masks to enable and disable; a position requested in both is rejected instead of receiving an implicit priority. Validate the existing field and both requested masks before changing anything.

```python
def update_flags(flags, *, enable=0, disable=0, width=4):
    checked_mask(flags, width)
    checked_mask(enable, width)
    checked_mask(disable, width)
    if enable & disable:
        raise ValueError('a flag cannot be enabled and disabled together')
    return (flags | enable) & ~disable

assert update_flags(flags, enable=FETCH, disable=GENERATE) == 0b0011
assert update_flags(0b0011, enable=FETCH, disable=GENERATE) == 0b0011
```

The `*` makes the following parameters keyword-only, so a call says which mask it enables and which it disables. OR establishes the requested ones; AND with the complement establishes the requested zeros. Since the validated masks fit the same universe, the result cannot introduce an out-of-range position. The repeated assertion demonstrates an **idempotent** operation: applying the same update again has the same result. Toggling would not have that property.

This is a pure computation on an integer. It does not make a read-modify-write update in shared storage atomic. Two workers reading the same old flags can still overwrite each other's changes unless the storage update provides the needed concurrency guarantee.

**Try it:** why not clear a bit with subtraction? Use `flags=1` and the absent `FETCH=2`.

**Answer:** `1 - 2` becomes `-1`, affecting the entire numeric value. Clearing an absent bit should leave the field unchanged; `1 & ~2` remains one. Addition and subtraction include carries or borrows, while masks target positions independently.

## 1.2.12.4 Subtracting one reveals the lowest set bit

Some bit expressions look mysterious because they compress a simple state change. Let `x=12`, binary `1100`. Subtracting one borrows through the trailing zeros: the lowest one becomes zero, and all lower zeros become ones.

```text
x              1100
x - 1          1011
x & (x - 1)    1000
```

Higher positions are unchanged by that borrow. AND keeps those shared positions but removes the lowest one; lower positions are zero in `x` anyway. Therefore `x & (x-1)` clears exactly one set bit when `x > 0`.

A positive power of two has exactly one set bit. Clearing it leaves zero, giving a compact test. Zero also satisfies the unguarded expression, so positivity is part of the test, not an optional qualification.

```python
def is_power_of_two(value):
    return value > 0 and (value & (value - 1)) == 0

assert is_power_of_two(16)
assert not is_power_of_two(0)
assert not is_power_of_two(-8)
assert not is_power_of_two(12)
```

To identify rather than remove the lowest set position, use `x & -x`. Why? In Python's two's-complement model, `-x` equals `~x + 1`. Complementing makes the trailing zeros into ones; adding one carries through them, leaving zeros below the first original one and a one at that position. Above it, the bits are opposite to those of `x`, so AND removes them.

For `12`, the result is `0100`, a single one at position two. For the remaining `1000`, it is `1000`, at position three. A single-bit positive integer's `bit_length()` is its position plus one. Combining the isolate and clear steps lists selected positions without examining every empty position.

The partial loop is:

```text
lowest = remaining & -remaining
positions.append(lowest.bit_length() - 1)
remaining &= remaining - 1
```

`&=` assigns the result of AND back to the variable. Integers are immutable: the variable is rebound to a resulting integer, rather than having its digits modified in place.

```python
def set_bit_positions(mask):
    if mask < 0:
        raise ValueError('mask must be nonnegative')
    positions = []
    remaining = mask
    while remaining:
        lowest = remaining & -remaining
        positions.append(lowest.bit_length() - 1)
        remaining &= remaining - 1
    return positions

assert set_bit_positions(0b1100) == [2, 3]
assert set_bit_positions(0b0101) == [0, 2]
assert set_bit_positions(0) == []
```

The loop state for twelve is `1100 -> 1000 -> 0000`. Each iteration removes one one, so it terminates after exactly the original number of set bits and returns positions in increasing order. Negative input is rejected: repeatedly clearing the lowest one of `-1` would produce `-2, -4, -8, ...` without reaching zero under Python's sign-extension model.

If only the count is needed, Python's `mask.bit_count()` is clearer than constructing positions. It counts ones in the binary representation of the integer's **absolute value**. In particular, `(-3).bit_count()` is two; it is not a count of infinitely many conceptual sign bits, nor the population of an arbitrary four-bit representation. Validate a nonnegative mask or apply an explicit field mask before interpreting the count as selected flags.

**Try it:** trace `remaining &= remaining - 1` for `0b10110`. How many iterations occur?

**Answer:** `10110 -> 10100 -> 10000 -> 00000`, so three iterations. It visits set positions one, two, and four; it does not perform five iterations merely because the number needs five positions.

## 1.2.12.5 XOR cancellation solves a very specific counting problem

A data exercise supplies `[6,3,6,5,3]` and promises that exactly one integer occurs once while every other distinct integer occurs twice. The expected answer is five. A frequency map, taught in [1.2.2](QA-1.2.2-hashing.md#topic-1-2-2), can count all values and validate that promise. If the promise is already guaranteed and only the exceptional value is needed, XOR can retain less information.

From the bit truth table, `a ^ a == 0` and `a ^ 0 == a`. XOR is associative and commutative: regrouping or reordering operands does not change its value, because at each position the output is one exactly when an odd number of input bits are one. Equal pairs therefore cancel regardless of their positions in the sequence.

```text
next value   accumulator before   accumulator after
6            000                  110
3            110                  101
6            101                  011
5            011                  110
3            110                  101
```

The intermediate accumulator is not “the unique value seen so far.” It is the XOR of the entire processed prefix. After every pair has canceled in the full input, only the promised singleton remains.

```python
def xor_singleton(values):
    answer = 0
    for value in values:
        answer ^= value
    return answer

assert xor_singleton([6, 3, 6, 5, 3]) == 5
assert xor_singleton([-2, 7, -2]) == 7
assert xor_singleton([4, 0, 4]) == 0
```

This function deliberately does not validate multiplicities. `xor_singleton([])` returns zero, and `[1,2,3]` also XORs to zero, although neither satisfies the promise. Even `[1,2,4]` returns seven, a value absent from the input. XOR preserves each bit's **parity**, meaning whether its number of ones is even or odd; it discards full counts. An apparently plausible answer cannot recover the lost evidence.

Negative integers obey the same cancellation laws in Python, so the singleton function does not need an arbitrary machine width. That does not turn XOR into a general duplicate detector. If other values occur three times, or several values have odd counts, this contract no longer identifies one answer. A frequency map is preferable when the input promise must be checked or the counts themselves matter.

### Two singletons need a separating position

A deeper variation promises two distinct values occurring once, with every other value occurring exactly twice. For `[1,2,1,3,2,5]`, the expected pair is `(3,5)`, with order unimportant initially. The full XOR is `3 ^ 5 = 6`, binary `110`; it is not either answer.

Because the two answers differ, their XOR has at least one set position. Choose its lowest set bit: `6 & -6 = 2`, binary `010`. The two singleton values disagree at that position. Partition inputs according to whether they have that bit set, and XOR within each group.

Here `1,1,5` have the bit clear, giving five after the pair cancels. `2,3,2` have it set, giving three. Every duplicated value goes into the same group as its equal copy, so its cancellation survives partitioning. The two exceptional values go into different groups, so each group has one singleton.

```python
def xor_two_singletons(values):
    pool = tuple(values)
    combined = xor_singleton(pool)
    if combined == 0:
        raise ValueError('two distinct singletons must have nonzero XOR')
    separator = combined & -combined
    left = 0
    right = 0
    for value in pool:
        if value & separator:
            left ^= value
        else:
            right ^= value
    return tuple(sorted((left, right)))

assert xor_two_singletons([1, 2, 1, 3, 2, 5]) == (3, 5)
assert xor_two_singletons([-4, 0, 7, 7]) == (-4, 0)
```

The tuple snapshot supports two passes even when the caller supplies an iterator. A replayable sequence could avoid that copy, but this interface accepts a general finite iterable, so its actual additional storage is O(`n`). Two accumulators alone would not justify calling this implementation constant-space. We sort just the two answers to make their returned order deterministic.

The zero-XOR guard detects one impossible condition for valid promised input; it is not full validation. Other malformed inputs can produce nonzero XOR and a spurious pair. For negative singleton values, the separator still isolates a position where their infinitely sign-extended representations differ, and equal duplicates still partition together. The same argument applies.

**Try it:** may you split the two-singleton input by odd versus even value without first inspecting the combined XOR?

**Answer:** not reliably. Singleton values three and five are both odd and would enter the same group. The chosen separator must be a position where the two unknown values differ; a set bit of their combined XOR proves exactly that.

## 1.2.12.6 A mask is also a path through subset decisions

For three candidates `['A','B','C']`, assign input position zero to bit zero, position one to bit one, and position two to bit two. Each integer from zero through seven describes one include/skip decision per position.

```text
mask   selected input positions   result
000    none                      ()
001    0                         (A)
010    1                         (B)
011    0,1                       (A,B)
100    2                         (C)
101    0,2                       (A,C)
110    1,2                       (B,C)
111    0,1,2                     (A,B,C)
```

Bit zero represents `A` even though it is the rightmost written digit. This is why `001`, not `100`, selects `A`. When reading selected items we still walk input positions from left to right, preserving their original order within each subset.

The backtracking lesson explored an equivalent decision tree. Here the integer is the complete path description, so we can enumerate paths using a loop instead of recursive calls. There are `2**n` such descriptions for `n` input positions, written `1 << n` in the loop bound.

```python
def subsets_by_mask(items):
    pool = tuple(items)
    answers = []
    for mask in range(1 << len(pool)):
        selected = []
        for i, item in enumerate(pool):
            if mask & (1 << i):
                selected.append(item)
        answers.append(tuple(selected))
    return answers

assert subsets_by_mask('AB') == [(), ('A',), ('B',), ('A', 'B')]
assert subsets_by_mask([]) == [()]
assert subsets_by_mask('AA') == [(), ('A',), ('A',), ('A', 'A')]
```

The repeated `A` example is intentional: masks select positions, so the two one-item selections have equal visible values but different identities. There is one empty subset, represented by zero, including when the input itself is empty. The outer loop ends before `1 << n`; including that endpoint would introduce an out-of-range position and another visible empty selection in this implementation.

Every position-based subset has exactly one mask because its selected positions uniquely determine the binary digits. The nested scan inspects all `n` positions per mask, taking O(`n * 2**n`) time for `n >= 1` under bounded-width bit operations. Materialized output stores the same number of element references as the recursive version, Theta(`n * 2**n`), with constant empty-input cost. Masks remove recursion overhead; they do not remove the exponential number of answers. Returning an iterator could reduce retained output, but consuming every subset still incurs the output work.

**Independent exercise:** generate only subsets containing exactly two positions. How could a mask filter express the condition, and does that make the search polynomial?

**Solution:** keep a candidate mask only when `mask.bit_count() == 2`, then decode its positions. This still visits all `2**n` masks before filtering, so it remains exponential in general. When exactly `r` items are needed, the earlier [fixed-size backtracking construction](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9) can prune impossible branches, and `itertools.combinations(items, r)` directly enumerates combinations. The number of required results, not merely the representation, determines the useful approach.

## 1.2.12.7 Keep the cost model and the boundary explicit

Under a fixed-width model, an operation on a mask fits in a bounded number of machine operations. Then flag updates are constant-time, `xor_singleton` is O(`n`) time with a constant number of accumulator slots, and the set-position loop has one iteration per selected position. Those are useful algorithmic counts when the width really is bounded.

Python integers can span many internal digits. Let `B` be at least one and at least the maximum bit length of values involved, and let `k` be the number of selected positions. Bitwise operations and constructing intermediate integers can depend on `B`; do not describe operations on a million-bit integer as constant-time. A conservative digit-processing view gives O(`n * B`) bit-work bounds for the XOR folds and O(`k * B`) for repeated isolate-and-clear operations, rather than promising one CPU instruction per iteration. The actual runtime depends on the interpreter and operand sizes; no timing measurement is claimed here. In particular, constructing `1 << width` allocates a value whose size grows with `width`.

Mask helpers that accept a width should therefore have a caller-enforced maximum when exposed to untrusted requests. A validity check that the value fits does not by itself bound a requested allocation: `invert_width(0, huge_width)` would still construct a huge field. Subset enumeration needs a separate input-size bound because even small integers can describe an infeasible number of subsets.

For a stable application encoding, record the meaning of each position and how unknown positions are handled. Our field validator rejects positions outside the configured contiguous width. If only some positions within that width are assigned, also reject `flags & ~KNOWN_FLAGS` where `KNOWN_FLAGS` is the OR of assigned masks; a width check alone cannot identify reserved holes. Silently reusing a retired bit can cause old persisted values to acquire a new meaning.

Python's `enum.IntFlag` offers named integer flags that combine with bitwise operators. It can improve readability when a public application model needs those names. It is not automatically strict about unknown positions: its default boundary policy keeps unknown bits, so choose a boundary policy or validate explicitly when rejection is required. The plain constants in this lesson keep the mechanics visible without introducing an enumeration class hierarchy.

Finally, a capability bitmap is not evidence that a caller is entitled to those capabilities. Validate the representation and establish authority through the application's trusted policy and storage. Nor is XOR a cryptographic integrity check: collisions such as `1 ^ 2 ^ 3 == 0` show how many different inputs share a result. These algorithms provide local arithmetic guarantees, not authorization, authentication, or protection against intentional alteration.

## Complete runnable reference

The following block collects the functions developed above. It requires only Python 3.13 and runs without earlier blocks. The named capability constants and focused checks make the field contract visible at the entry points.

```python
SEARCH = 1 << 0
FETCH = 1 << 1
GENERATE = 1 << 2
AUDIT = 1 << 3


def checked_mask(mask, width):
    if width < 0:
        raise ValueError('width must be nonnegative')
    if mask < 0 or mask.bit_length() > width:
        raise ValueError('mask must fit the unsigned field')
    return mask


def invert_width(mask, width):
    checked_mask(mask, width)
    full = (1 << width) - 1
    return mask ^ full


def update_flags(flags, *, enable=0, disable=0, width=4):
    checked_mask(flags, width)
    checked_mask(enable, width)
    checked_mask(disable, width)
    if enable & disable:
        raise ValueError('a flag cannot be enabled and disabled together')
    return (flags | enable) & ~disable


def is_power_of_two(value):
    return value > 0 and (value & (value - 1)) == 0


def set_bit_positions(mask):
    if mask < 0:
        raise ValueError('mask must be nonnegative')
    positions = []
    remaining = mask
    while remaining:
        lowest = remaining & -remaining
        positions.append(lowest.bit_length() - 1)
        remaining &= remaining - 1
    return positions


def xor_singleton(values):
    answer = 0
    for value in values:
        answer ^= value
    return answer


def xor_two_singletons(values):
    pool = tuple(values)
    combined = xor_singleton(pool)
    if combined == 0:
        raise ValueError('two distinct singletons must have nonzero XOR')
    separator = combined & -combined
    left = 0
    right = 0
    for value in pool:
        if value & separator:
            left ^= value
        else:
            right ^= value
    return tuple(sorted((left, right)))


def subsets_by_mask(items):
    pool = tuple(items)
    answers = []
    for mask in range(1 << len(pool)):
        selected = []
        for i, item in enumerate(pool):
            if mask & (1 << i):
                selected.append(item)
        answers.append(tuple(selected))
    return answers

assert update_flags(SEARCH | GENERATE, enable=FETCH, disable=GENERATE) == 3
assert invert_width(0b0101, 4) == 0b1010
assert is_power_of_two(16) and not is_power_of_two(0)
assert set_bit_positions(0b1100) == [2, 3]
assert xor_singleton([6, 3, 6, 5, 3]) == 5
assert xor_two_singletons([1, 2, 1, 3, 2, 5]) == (3, 5)
assert subsets_by_mask('AB') == [(), ('A',), ('B',), ('A', 'B')]
```

## Closing thought

A bit trick becomes understandable when you can say what each position means and trace exactly which information an operation preserves. Keep that meaning, the width, and the input promise beside the expression; a short formula is useful only while its assumptions remain true.

## Appendix: independent verification

Run this block after the complete reference. Small fields are checked against sets of selected positions, singleton folds against promised frequency patterns, and subset enumeration against standard-library combinations. The tests exercise malformed inputs where a check is promised; they also demonstrate that XOR's multiplicity promise is not validated by its result.

```python
from itertools import combinations, permutations, product

field_cases = 0
update_cases = 0
for width in range(7):
    full = (1 << width) - 1
    for mask in range(full + 1):
        positions = {i for i in range(width) if (mask // (2 ** i)) % 2}
        assert set_bit_positions(mask) == sorted(positions)
        assert mask.bit_count() == len(positions)
        assert invert_width(mask, width) == full - mask
        assert invert_width(invert_width(mask, width), width) == mask
        assert is_power_of_two(mask) == (len(positions) == 1)
        field_cases += 1

for flags, enable, disable in product(range(16), repeat=3):
    if enable & disable:
        try:
            update_flags(flags, enable=enable, disable=disable)
        except ValueError:
            pass
        else:
            raise AssertionError('conflicting update accepted')
        continue
    original = set(set_bit_positions(flags))
    added = set(set_bit_positions(enable))
    removed = set(set_bit_positions(disable))
    result = update_flags(flags, enable=enable, disable=disable)
    assert set(set_bit_positions(result)) == (original | added) - removed
    assert update_flags(result, enable=enable, disable=disable) == result
    update_cases += 1

single_cases = 0
for unique in range(-3, 4):
    others = [x for x in range(-3, 4) if x != unique]
    for duplicated in combinations(others, 2):
        data = [unique, *duplicated, *duplicated]
        for order in set(permutations(data)):
            assert xor_singleton(iter(order)) == unique
            single_cases += 1

two_cases = 0
for a, b in combinations(range(-3, 4), 2):
    duplicate = next(x for x in range(-3, 4) if x not in (a, b))
    for order in set(permutations((a, b, duplicate, duplicate))):
        assert xor_two_singletons(iter(order)) == (a, b)
        two_cases += 1

subset_cases = 0
for n in range(7):
    for items in product((0, 1), repeat=n):
        expected = [part for size in range(n + 1)
                    for part in combinations(items, size)]
        assert sorted(subsets_by_mask(items)) == sorted(expected)
        subset_cases += 1

invalid_calls = [
    lambda: checked_mask(-1, 4),
    lambda: checked_mask(16, 4),
    lambda: checked_mask(0, -1),
    lambda: invert_width(1, 0),
    lambda: update_flags(0, enable=16),
    lambda: update_flags(0, disable=-1),
    lambda: set_bit_positions(-1),
    lambda: xor_two_singletons([2, 2]),
]
for call in invalid_calls:
    try:
        call()
    except ValueError:
        pass
    else:
        raise AssertionError('invalid argument accepted')

assert xor_singleton([1, 2, 4]) == 7  # Not validation of a singleton promise.
assert xor_singleton([]) == 0
assert not is_power_of_two(-8)
assert set_bit_positions((1 << 200) | 1) == [0, 200]
assert xor_singleton([1 << 200, 9, 1 << 200]) == 9
assert invert_width(1, 201) == (1 << 201) - 2
print(f'{field_cases} field cases; {update_cases} valid updates; '
      f'{single_cases} singleton orders; {two_cases} two-singleton orders; '
      f'{subset_cases} subset inputs passed')
```

The 201-position checks confirm that the examples do not silently assume a machine-word limit. They are correctness checks, not evidence of constant-cost arithmetic at arbitrary widths. The exhaustive families include zero, negative XOR operands, repeated values, and empty subset input; they do not test undocumented types or claim to validate arbitrary malformed XOR multiplicities.

## Sources

- Python 3.13 documentation, [Built-in Types: Bitwise Operations on Integer Types](https://docs.python.org/3.13/library/stdtypes.html#bitwise-operations-on-integer-types), [`int.bit_length`](https://docs.python.org/3.13/library/stdtypes.html#int.bit_length), and [`int.bit_count`](https://docs.python.org/3.13/library/stdtypes.html#int.bit_count). Supports integer shifts, infinite-sign two's-complement semantics, width measurements, and absolute-value population counts.
- Python 3.13 language reference, [Expressions: Binary Bitwise Operations](https://docs.python.org/3.13/reference/expressions.html#binary-bitwise-operations) and [Operator Precedence](https://docs.python.org/3.13/reference/expressions.html#operator-precedence). Supports the operator meanings and grouping distinctions used in mask expressions.
- Sean Eron Anderson, [Bit Twiddling Hacks: Counting bits set, Brian Kernighan's way](https://graphics.stanford.edu/~seander/bithacks.html#CountBitsSetKernighan), author's reference collection. Supports clearing the lowest set bit with `x & (x-1)`. Its examples use C integer conventions; this lesson derives the Python sign and width qualifications separately from Python's documentation.
- Python 3.13 documentation, [`enum.IntFlag`](https://docs.python.org/3.13/library/enum.html#enum.IntFlag) and [`enum.FlagBoundary`](https://docs.python.org/3.13/library/enum.html#enum.FlagBoundary). Supports named integer flags and the default policy that preserves unknown bits for `IntFlag`.

Verification: all twelve guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. Checks covered 127 field cases, all 4,096 four-position update combinations including 1,296 valid updates, 3,150 promised-singleton orders, 252 two-singleton orders, and 127 subset inputs. Explicit failure cases and 201-position integer examples also passed. All eight source URLs returned HTTP 200 and their fragment anchors were checked. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All thirteen QA files are linked from README. Existing lesson files and study checkbox states were preserved. No unresolved factual verification gaps were identified. These are lesson-code and document checks; no application backend or UI was changed or tested.

Verified on: 2026-12-08
