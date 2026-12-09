<a id="topic-2-1-4"></a>

# 2.1.4 Dict-key hash/equality rules, hashability, and collisions

A cache stores one record under key `1`, then another under key `True`. Its length remains one. Elsewhere, two deliberately different keys have the same hash, yet the dictionary stores both correctly. Equal hashes and equal keys are not the same relationship, and confusing them breaks both correctness and performance reasoning.

The contract has two cooperating parts. Hashing helps locate candidate entries; equality determines which logical key a lookup means. The hash must remain stable, and equal keys must agree on it. The dictionary supplies collision handling, but it cannot repair a key class that violates those rules.

**Scope:** only [study unit 2.1.4](README.md#topic-2-1-4): hashability, equality and identity in lookup, collisions, custom-class hash behavior, mutable-key failures, insertion order, qualified costs, and explicit composite-key design. We extend the [container mechanics](QA-1.1-foundations.md#topic-1-1-3) and [hashing algorithms](QA-1.2.2-hashing.md#topic-1-2-2) rather than repeat frequency maps or two-sum.

**Prerequisites:** [2.1.1 References and mutation](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1) and [2.1.3 Tuple structure and hashability](QA-2.1.3-list-vs-tuple.md#topic-2-1-3). Basic classes, dictionaries, tuples, and exceptions are assumed. We introduce `__eq__`, `__hash__`, and `NotImplemented` before relying on their behavior; broader special-method design follows later in the curriculum.

**Setup:** CPython 3.13, standard library only. Source-specific lookup discussion is pinned to CPython v3.13.11. Small Python experiments are independently runnable, and the complete reference is self-contained. Valid custom keys keep their equality-relevant state unchanged and use non-reentrant, side-effect-free hash/equality methods. One deliberately invalid key is isolated and labeled as a failure experiment. No service, persistent cache, UI, or concurrency guarantee is implemented.

## 2.1.4.1 Equal keys name one entry, even across numeric types

A dictionary maps unique keys to values. Reusing an equal key replaces the associated value rather than creating another logical key. Equality follows the participating types' rules, not the spelling of the literal or the caller's intended domain.

```python
records = {}
records[1] = "integer input"
records[True] = "Boolean input"
records[1.0] = "floating input"
assert len(records) == 1
assert records[1] == records[True] == records[1.0] == "floating input"
assert 1 == True == 1.0
assert hash(1) == hash(True) == hash(1.0)
```

These three numeric values compare equal and have compatible hashes, so they address one dictionary entry. A domain requiring an ordinary integer revision should validate that input rather than hoping a dictionary distinguishes `True` from one. If types genuinely belong to key identity, encode that type distinction deliberately.

Values obey a different rule: they need not be hashable. A tuple key can map to a mutable list, and changing that list does not change how the key is located. Hashability is a requirement on the key, not on every value reachable from the mapping.

**Try it:** is `{True: "yes", 1: "one"}` a two-entry mapping because its key expressions have different types?

**Answer:** no. Both expressions identify equal numeric keys under Python's rules. The later value replaces the earlier value. Type-sensitive application identity requires another representation or validation policy.

## 2.1.4.2 Separate the routing hint from the equality decision

A **hash** is an integer returned by `hash(key)`. A **hash table** uses that integer to choose where to begin looking for a key. A **collision** occurs when distinct keys compete for candidate storage locations; unequal keys may even have exactly the same full hash value.

The essential implication is:

```text
a == b  ==>  hash(a) == hash(b)   for hashable keys

hash(a) == hash(b)  does not imply  a == b
```

The reverse implication cannot generally hold: a bounded hash value cannot uniquely identify arbitrarily many possible objects. A collision is therefore a condition the dictionary must handle, not evidence that two records represent the same entity.

Consider a simplified eight-slot table where an illustrative routing rule starts at `hash % 8`. Two different keys both have hash seven. The first occupies slot seven; inserting the second checks the existing key, finds it unequal, and continues to another available slot.

```text
illustrative linear probing, not CPython's exact layout

slot 7: hash 7, key A, value first
slot 0: hash 7, key B, value second

lookup B: slot 7 unequal -> slot 0 equal -> second
```

**Probing** means examining subsequent candidate locations according to the table's search rule. An empty candidate can establish absence; a deleted-slot marker may require continuing because another colliding key could lie farther along the search path. The diagram uses linear probing only to expose the decision. CPython uses a different probe recurrence, so do not infer exact slot positions from this teaching picture.

Pinned CPython source separates an index table from entry storage. Its generic lookup uses the incoming hash to guide probing, can recognize the same stored key object by identity, and checks equality for candidates with matching stored hashes. Equality decides between colliding logical values; a hash alone is not a unique identifier.

**Try it:** an application stores only `hash(document_key)` and discards the original key fields. What information is lost?

**Answer:** the fields needed to distinguish unequal colliding keys. A Python dictionary normally retains the key and checks it; replacing the key with its hash discards that protection. A collision-free application identity cannot be inferred from a hash value alone.

## 2.1.4.3 Make a legal collision before investigating broken keys

A special method named `__hash__` supplies a custom hash, and `__eq__` supplies equality behavior. The methods below deliberately give every instance hash seven while comparing labels. This is a legal but poorly distributed hash as long as labels stay unchanged.

`NotImplemented` is a distinguished return value meaning this equality method does not support the other operand's type. It is not an exception to raise and not a substitute spelling for `False`; Python can try the comparison's other supported paths.

```python
class CollisionKey:
    def __init__(self, label):
        self._label = label

    def __hash__(self):
        return 7

    def __eq__(self, other):
        if type(other) is not CollisionKey:
            return NotImplemented
        return self._label == other._label

first = CollisionKey("A")
second = CollisionKey("B")
assert first != second
assert hash(first) == hash(second)
records = {first: "alpha", second: "beta"}
assert len(records) == 2
assert records[CollisionKey("A")] == "alpha"
assert records[CollisionKey("B")] == "beta"
records[CollisionKey("A")] = "updated"
assert len(records) == 2
assert records[first] == "updated"
```

A fresh A instance is equal to the original A and has the same hash, so it finds that existing entry. B's matching hash does not overwrite A because their labels differ. Only the equal-A assignment updates A's value.

The underscore on `_label` signals internal state; it does not enforce immutability. This fixture's contract forbids rebinding it while used as a key. The final application-key factory uses tuples of immutable built-ins instead of relying on that convention for real key stability.

## 2.1.4.4 Hashability is a behavioral contract, not a synonym for immutability

A **hashable** object supplies a hash that does not change during its lifetime and obeys the rule that equal objects have equal hashes. For reliable mapping identity, equality behavior relevant to stored keys must remain stable too. Dictionaries and sets depend on that cooperation.

Ordinary integers, strings, and suitable tuples meet the contract. Lists and dictionaries do not provide value-based hashing. A tuple qualifies only if its elements qualify, as 2.1.3 demonstrated. Freezing one outer container does not make every reachable value hashable.

A mutable user-defined object can nevertheless be hashable when its equality and hash are based on identity rather than its changing attributes:

```python
class IdentityRecord:
    def __init__(self, label):
        self.label = label

first = IdentityRecord("A")
second = IdentityRecord("A")
assert first is not second
assert first != second
records = {first: "stored"}
first.label = "changed"
assert records[first] == "stored"
assert second not in records
```

The class has not defined value equality or a custom hash, so its label is not dictionary key identity. Changing the label does not change which object it is. This is appropriate only if separate instances really should be different keys; it is not a value-key implementation for documents with the same label.

Defining value equality changes the obligations. If a class overrides `__eq__` without defining `__hash__`, Python normally sets its hash method to `None`, making instances unhashable rather than retaining an incompatible identity hash.

```python
class LabelRecord:
    def __init__(self, label):
        self.label = label

    def __eq__(self, other):
        if type(other) is not LabelRecord:
            return NotImplemented
        return self.label == other.label

first = LabelRecord("A")
second = LabelRecord("A")
assert first == second
assert LabelRecord.__hash__ is None
try:
    hash(first)
except TypeError:
    pass
else:
    raise AssertionError("equality-only record unexpectedly hashable")
```

Adding `__hash__ = object.__hash__` would not automatically repair this value-equality class: equal distinct instances would still need equal hashes, which an identity-derived implementation does not establish. A proper value hash should derive from the same immutable identity fields as equality, often by hashing their tuple. The fields must actually remain stable, not merely be described as important in a comment.

## 2.1.4.5 Observe a changing hash as a contract violation

Here is an intentionally invalid key. Its hash directly returns a mutable attribute. The test is a diagnostic experiment, not behavior that valid dictionary clients should depend on.

```python
class ChangingHash:
    def __init__(self, code):
        self.code = code

    def __hash__(self):
        return self.code

key = ChangingHash(1)
records = {key: "stored"}
assert hash(key) == 1
key.code = 2
assert hash(key) == 2
try:
    result = records[key]
except KeyError:
    observed = "KeyError"
else:
    observed = repr(result)
print("lookup after changing the key hash:", observed)
```

On CPython 3.13.11, executing this experiment printed `lookup after changing the key hash: KeyError`. This records the outcome for this input and runtime after breaking the contract; it is not a guarantee about other invalid keys.

The dictionary placed the entry using the earlier hash; a later lookup starts its search using the new one. An identity check can recognize a stored key only if probing actually reaches that entry. The object being “the same object” cannot repair a changed search route.

Do not specify that every possible hash mutation must produce one particular failure. Some changed values can happen to lead back to a reachable candidate, and behavior after violating the contract is not a reliable application API. Avoid the mutation rather than writing a workaround based on one observed failure. If business identity changes, remove the old valid key before that change and construct the new key according to the application's update rules; immutable value keys make that boundary clearer.

## 2.1.4.6 Keep order, lookup cost, and persistent identity separate

Dictionary insertion order is a Python guarantee, independent of hash distribution. Updating an existing key does not move its position; deleting and reinserting puts it at the end.

```python
records = {"A": 1, "B": 2}
records["A"] = 3
assert list(records) == ["A", "B"]
del records["A"]
records["A"] = 4
assert list(records) == ["B", "A"]
```

This does not make a dictionary sorted by key or give lookup a worst-case constant bound. The entry order and the hash-table search route solve different requirements. Sets do not offer the same insertion-order contract.

Under well-distributed hashes and bounded-cost hash/equality methods, ordinary dictionary lookups have expected constant container work. With heavy collisions, a lookup can inspect a long probe sequence; for a table proportional to n entries, this can be linear in n. Building through many collision-heavy insertions can accumulate quadratic work. Resize behavior and retained table capacity add qualifications beyond that simple active-entry model; the foundations lesson discusses them separately.

Custom methods can dominate the work even without many probes. Hashing a composite key or comparing long fields is not inherently constant time. A useful model separates hash cost, probe work, and equality cost. An expected O(1) table access does not promise bounded latency when the key's method performs arbitrary computation or changes external state.

String and bytes hashes are randomized by default: they stay stable within a process but are not predictable across repeated interpreter invocations. Some environments can configure the seed, and hash details can depend on platform width. Do not persist Python `hash()` results as durable record IDs, routing identities shared across independently configured processes, or cryptographic integrity proofs. Store the actual identity fields or use a separately specified persistent encoding/digest protocol when one is needed.

Randomization does not give every arbitrary key class good distribution. `CollisionKey` still returns seven for everything. Input budgets and appropriate key design matter for externally supplied workloads; the data structure does not promise unlimited collision-resistant service for custom adversarial keys.

## 2.1.4.7 Construct a composite key from validated identity fields

A **composite key** combines several fields that together identify one logical entry. For a hypothetical document-revision map, choose tenant ID, document ID, and revision. A tenant is the customer or organization whose namespace must remain distinct. Equal values for all three fields should find the same entry even if a key tuple is constructed again later.

Use ordinary nonempty strings for tenant/document IDs and an ordinary positive integer revision. Reject Boolean revisions so `True` cannot silently address revision one. Preserve supplied text exactly: no trimming, case conversion, or Unicode normalization is hidden inside the factory. If an application requires normalization, define it and use the same rule at insertion and lookup.

The result is the three-item tuple:

```text
(tenant, document_id, revision)
```

Each field is immutable and hashable under this schema, and the tuple's equality/hash behavior composes the built-in rules. Separate requests need equal value keys, not the same tuple object's identity. Different tenants or revisions remain different keys even when another field matches; their hash values may still collide legally.

Build the factory before adding the tests. `type(value) is str` deliberately accepts only the ordinary built-in string type, rather than a subclass that could replace equality or hashing. After checking types, `not tenant` and `not document_id` reject empty strings. Checking the revision's exact type excludes `bool`, even though Boolean values participate in integer equality.

```python
def document_key(tenant, document_id, revision):
    if type(tenant) is not str or type(document_id) is not str:
        raise TypeError("tenant and document ID must be strings")
    if not tenant or not document_id:
        raise ValueError("identity strings must not be empty")
    if type(revision) is not int:
        raise TypeError("revision must be an integer")
    if revision <= 0:
        raise ValueError("revision must be positive")
    return (tenant, document_id, revision)

first = document_key("A", "doc-7", 1)
second = document_key("A", "doc-7", 2)
assert first == ("A", "doc-7", 1)
assert first != second
records = {first: "first revision", second: "second revision"}
assert records[document_key("A", "doc-7", 1)] == "first revision"
```

The first call validates A, doc-7, and one, then returns those three fields in their original order. Changing only the revision produces a different tuple, so insertion creates another entry. Reconstructing revision one's tuple finds the first value. No reference to the original tuple needs to cross the request boundary. Invalid types raise `TypeError`; a valid type with an invalid empty or nonpositive value raises `ValueError`, before any dictionary update occurs.

Save the self-contained reference as `dictionary_keys.py`, then run `python3 dictionary_keys.py`. The collision fixture is repeated for convenience. Six tests distinguish value identity, application field separation, numeric equivalence, nested unhashability, collision handling, and invalid factory inputs.

```python
import unittest


def document_key(tenant, document_id, revision):
    if type(tenant) is not str or type(document_id) is not str:
        raise TypeError("tenant and document ID must be strings")
    if not tenant or not document_id:
        raise ValueError("identity strings must not be empty")
    if type(revision) is not int:
        raise TypeError("revision must be an integer")
    if revision <= 0:
        raise ValueError("revision must be positive")
    return (tenant, document_id, revision)


class CollisionKey:
    def __init__(self, label):
        self._label = label

    def __hash__(self):
        return 7

    def __eq__(self, other):
        if type(other) is not CollisionKey:
            return NotImplemented
        return self._label == other._label


class DictionaryKeyTests(unittest.TestCase):
    def test_reconstructed_value_key_finds_the_same_entry(self):
        first = document_key("tenant-A", "doc-7", 1)
        second = document_key("tenant-A", "doc-7", 1)
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        records = {first: []}
        records[second].append("visible through either key")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[first], ["visible through either key"])

    def test_identity_fields_separate_entries(self):
        keys = [document_key("A", "doc", 1),
                document_key("B", "doc", 1),
                document_key("A", "doc", 2),
                document_key("A", "other", 1)]
        records = {key: position for position, key in enumerate(keys)}
        self.assertEqual(len(records), 4)
        self.assertEqual([records[key] for key in keys], [0, 1, 2, 3])

    def test_builtin_numeric_equivalence(self):
        records = {1: "integer", True: "Boolean", 1.0: "float"}
        self.assertEqual(len(records), 1)
        self.assertEqual(records[True], "float")
        self.assertEqual(hash(1), hash(True))
        self.assertEqual(hash(1), hash(1.0))

    def test_tuple_requires_hashable_elements(self):
        records = {("A", 1): "valid"}
        self.assertEqual(records[("A", 1)], "valid")
        with self.assertRaises(TypeError):
            hash(([],))

    def test_collisions_update_only_equal_keys(self):
        records = {CollisionKey("A"): 1, CollisionKey("B"): 2}
        self.assertEqual(records[CollisionKey("A")], 1)
        self.assertEqual(records[CollisionKey("B")], 2)
        records[CollisionKey("A")] = 3
        self.assertEqual(len(records), 2)
        self.assertEqual(records[CollisionKey("B")], 2)
        del records[CollisionKey("A")]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[CollisionKey("B")], 2)
        with self.assertRaises(KeyError):
            records[CollisionKey("missing")]

    def test_invalid_document_identity(self):
        cases = [(None, "doc", 1, TypeError),
                 ("A", [], 1, TypeError), ("", "doc", 1, ValueError),
                 ("A", "", 1, ValueError), ("A", "doc", True, TypeError),
                 ("A", "doc", 1.0, TypeError),
                 ("A", "doc", 0, ValueError),
                 ("A", "doc", -1, ValueError)]
        for tenant, document, revision, error in cases:
            with self.subTest(tenant=tenant, revision=revision):
                with self.assertRaises(error):
                    document_key(tenant, document, revision)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports six tests and `OK`; timings and formatting may vary. No test requires unequal keys to have unequal hashes. That would impose a stronger condition than the dictionary contract and reject legal collision handling.

The factory constructs a fixed-size tuple and performs bounded field-count validation. Hashing or comparing its fields still has costs depending on string lengths and integer size; the tuple does not make arbitrarily large identity fields free. The returned key supplies no permission check and no immutable ownership guarantee for the dictionary's values.

## 2.1.4.8 Defend the key's meaning beyond its type

For the document-revision map, the chosen fields distinguish the intended records. A hypothetical GenAI result cache usually needs additional identity: relevant model/configuration version, prompt inputs, and authorized data scope may change the result. Reusing `document_key` unchanged for that broader purpose would discard distinctions the tuple type cannot recover.

Canonicalization also needs a semantic decision. Converting a list to a tuple preserves order and duplicates; converting it to a frozenset, an immutable set, discards both sequence order and multiplicity. Sorting fields before key construction can likewise merge histories that should remain distinct. “Make it hashable” is not a complete answer to “make it identify the right thing.”

**Try it:** an endpoint distinguishes revision integer one from text `"1"`, but accepts both. Should its key factory convert every revision to a string just to simplify hashing?

**Answer:** not without changing the identity contract. That conversion conflates two distinct accepted inputs. Either reject an unsupported representation, define an explicit normalization that the domain permits, or retain a type/value distinction in the key. Hashability alone does not justify information loss.

For independent practice, create a value key class with one immutable tuple of identity fields and matching `__eq__`/`__hash__` behavior. **Solution direction:** compare those same fields for supported operand types, return `NotImplemented` for unrelated types, and derive the hash from the same tuple. Make the stability policy explicit and test equal distinct instances, unequal colliding instances, dictionary replacement, and rejection of invalid fields. Do not reuse the deliberately mutable `ChangingHash` design. This class variation is not implemented by the production-style tuple factory above.

Finally, keep callbacks out of unprotected assumptions. Hash and equality methods may execute Python code or raise. These examples assume pure, stable methods; a dictionary does not turn a sequence of application reads and writes into a transaction or make arbitrary callbacks safe to reenter. Source-specific mutation handling is not an application synchronization policy.

A hash directs the search; it does not establish identity by itself. Equality, stable key state, and collision handling must agree, while the application chooses which fields deserve to be equal. Preserve those layers, and dictionary correctness becomes something you can explain instead of an accident of the current inputs.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: `object.__hash__`](https://docs.python.org/3.13/reference/datamodel.html#object.__hash__), with rich comparisons. Supports equal-value hash consistency, stability requirements, identity-default classes, equality overrides disabling hashing, `NotImplemented`, and randomized string/bytes hashes.
- Python Software Foundation, [Python 3.13: Mapping Types — `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), with immutable sequence and set discussions. Supports equal numeric keys addressing one entry, key hashability, arbitrary values, insertion order, and tuple/frozenset distinctions.
- Python Software Foundation, [Python 3.13: Built-in Functions, `hash`](https://docs.python.org/3.13/library/functions.html#hash). Supports integer hash results, compatible numeric hashing, and hash-width limitations. The composite-key and invalid-mutation examples are developed for this lesson.
- CPython contributors, [v3.13.11 `Objects/dictobject.c`](https://github.com/python/cpython/blob/v3.13.11/Objects/dictobject.c), layout notes, generic lookup, stored hashes, and probe recurrence. Primary implementation evidence distinguishing the explanatory linear-probing diagram from actual CPython lookup and its identity/equality checks. The broken-key result is recorded as an observation, not a supported postcondition.

Verification performed on CPython 3.13.11: seven independent guided examples executed successfully, and the complete reference passed all six unit tests. The deliberately invalid mutable-key experiment produced the observation recorded above. Official Python 3.13 documentation and pinned CPython v3.13.11 source were checked; implementation layout is distinguished from language guarantees. No timing or memory benchmark is claimed.

Verified on: 2026-12-09
