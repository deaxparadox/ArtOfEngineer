<a id="topic-2-1-12"></a>

# 2.1.12 Magic/dunder methods

A document-batch class has methods named `size()`, `at()`, and `has_document()`. It works, but every caller must learn a private vocabulary instead of using `len(batch)`, `batch[0]`, or `"A" in batch`. Adding methods with special names can connect the class to those familiar operations. Adding the names without respecting their contracts can make ordinary Python syntax behave surprisingly.

The useful question is not “Which magic names can I memorize?” It is “Which established Python behaviors should this object promise?” We will construct a small read-only batch and make each supported operation follow from that decision.

**Scope:** [study unit 2.1.12](README.md#topic-2-1-12), special-method lookup, construction, representations, container protocols, comparison and operator cooperation, callable objects, attribute fallback, and lifecycle boundaries. Prerequisites are basic classes and methods, [2.1.1 References](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), [2.1.4 Equality and hashing](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4), and [2.1.5 Iteration](QA-2.1.5-iterators-and-generators.md#topic-2-1-5). We connect these existing protocols rather than reteach their full implementations. Dataclasses, slots, and context managers have their own later units.

**Setup:** Python 3.13, standard library only; checks use CPython 3.13.11. Guided Python examples run independently. The complete class and appendix form one runnable script. A batch accepts a finite iterable of nonempty ordinary strings and takes an outer snapshot. Input iteration must finish without concurrent structural changes. The class exposes no public item mutation, is deliberately unhashable, and does not promise enforced object immutability, subclass compatibility, synchronization, or bounded intake of an infinite source. Document scenarios are hypothetical.

## 2.1.12.1 Treat special names as protocol entry points

A **special method** is a method recognized by Python's data model, such as `__len__` or `__getitem__`. **Dunder** abbreviates “double underscore,” referring to the leading and trailing pairs in these names. A **protocol** is an agreement about supported operations and their behavior, not just the existence of a method with a convenient spelling.

| Operation | Relevant entry point | Essential contract |
| --- | --- | --- |
| `len(value)` | `__len__` | Return a nonnegative integer length |
| `bool(value)` | `__bool__`, then length fallback | Return Boolean truth; emptiness can use length |
| `value[key]` | `__getitem__` | Define the accepted key and failure behavior |
| `iter(value)` | `__iter__` | Return an iterator, not merely a collection |
| `item in value` | `__contains__`, with fallbacks | Define membership without unintended consumption |
| `repr(value)`, `str(value)` | `__repr__`, `__str__` | Return strings describing the object |
| `left + right` | `__add__`, possibly `__radd__` | Cooperate on supported operand types |
| `value(...)` | `__call__` | Execute the instance's call behavior |

This table is a map, not a complete inventory. Implement only the operations with useful meanings for the class. A document batch needs membership and slicing; giving it numeric division merely because `__truediv__` exists would create an interface without a coherent promise.

Names recognized by the language belong to its protocol vocabulary. Do not invent new `__something__` names as a private naming convention. A leading underscore such as `_items` instead signals internal application state; it does not prevent access or enforce secrecy.

## 2.1.12.2 Observe why instance monkey-patching is not protocol installation

It is tempting to describe `len(value)` as exactly `value.__len__()`. That shorthand hides an important lookup rule: implicit special-method lookup generally uses the object's type and bypasses ordinary instance attributes. Define protocol methods on the class.

```python
class Sized:
    def __len__(self):
        return 3

value = Sized()
value.__len__ = lambda: 99
assert value.__len__() == 99
assert len(value) == 3
```

The explicit attribute access finds the function stored on the instance and calls it with no arguments. The built-in length operation still uses the class's special method. Assigning the instance attribute did not change the protocol that len consults.

```text
value.__len__() -> ordinary attribute lookup -> instance -> 99
len(value)     -> implicit special lookup    -> class    -> 3
```

Inherited class methods can supply the protocol too; “on the class” does not mean every subclass must repeat each implementation. The special lookup machinery also generally bypasses ordinary `__getattribute__` customization. It is therefore unsafe to assume that an attribute proxy automatically supplies every implicit operation its target supports.

This difference matters when debugging mocks, proxies, and instrumentation. An explicit dunder-method call is a useful diagnostic, but tests should also exercise the actual syntax or built-in operation promised to callers.

## 2.1.12.3 Construct valid state before exposing container behavior

Ordinary instance construction involves creation and initialization. `__new__` creates or returns an instance; if the normal construction path obtains an instance of the requested class, `__init__` initializes it. The initializer must return None, not the instance. Most ordinary mutable-state classes need only `__init__`; special construction of immutable built-in subclasses is one reason to investigate `__new__` later.

Our batch stores a tuple of validated identifiers. Converting a finite iterable to a tuple fixes the outer membership for this object. It does not make the input source lazy or cap how much input construction can consume.

```python
class DocumentBatch:
    def __init__(self, identifiers):
        if isinstance(identifiers, (str, bytes)):
            raise TypeError("supply identifiers, not one text or byte string")
        items = tuple(identifiers)
        if any(type(item) is not str for item in items):
            raise TypeError("identifiers must be ordinary strings")
        if any(item == "" for item in items):
            raise ValueError("identifiers must not be empty")
        self._items = items

    def __len__(self):
        return len(self._items)

source = ["A", "B"]
batch = DocumentBatch(source)
source.append("C")
assert len(batch) == 2
assert bool(batch)
assert not DocumentBatch([])
```

The assignment to `_items` happens only after all identifiers satisfy the constructor's policy. Passing one string is explicitly rejected because treating A-B as several character identifiers would likely conceal a caller mistake. Different APIs could intentionally accept that behavior, but this one does not.

No `__bool__` is necessary. Python uses `__len__` when no Boolean method is defined, so the nonempty batch is true and the empty batch is false. If both are missing, an ordinary object is true by default. A custom Boolean method, when present, must return an actual Boolean; a length must be a nonnegative integer. Invalid protocol results should not be “fixed” by hoping callers never test emptiness.

A batch is read-only through its public interface, not an immutable security boundary. Someone can deliberately rebind `_items`. We will not make that changing object a dictionary key; the final class sets `__hash__ = None` explicitly.

## 2.1.12.4 Add indexing, slicing, independent iteration, and membership

For identifiers A, B, C, index zero should produce A, index minus one should produce C, and slice one onward should produce a new batch containing B and C. A slice is an object describing a start, stop, and step; Python passes that object to `__getitem__` rather than calling a separate slicing method.

This mechanism-only version assumes its input identifiers were already validated. The final reference restores the constructor checks.

```python
class DocumentBatch:
    def __init__(self, identifiers):
        self._items = tuple(identifiers)

    def __len__(self):
        return len(self._items)

    def __getitem__(self, key):
        result = self._items[key]
        if isinstance(key, slice):
            return DocumentBatch(result)
        return result

    def __iter__(self):
        return iter(self._items)

    def __contains__(self, identifier):
        return identifier in self._items

batch = DocumentBatch(["A", "B", "C"])
assert batch[0] == "A" and batch[-1] == "C"
assert list(batch[1:]) == ["B", "C"]
assert list(batch[::-1]) == ["C", "B", "A"]
assert "B" in batch and "missing" not in batch
left, right = iter(batch), iter(batch)
assert next(left) == next(right) == "A"
assert next(left) == "B"
assert list(right) == ["B", "C"]
```

Delegating the actual subscript to the tuple preserves familiar index rules: negative positions count backward, out-of-range integer positions raise `IndexError`, invalid key types raise `TypeError`, and a zero slice step raises `ValueError`. The tuple also accepts objects implementing the integer-index protocol; this is not a check restricted to `type(key) is int`. As with built-in sequences, Boolean indices behave as integer indices here.

For a slice, the tuple first computes the selected identifier references. The method wraps that tuple in a new batch, choosing a type-preserving slice API. Returning the raw tuple instead would be another possible contract; it must be chosen intentionally. The original batch remains unchanged.

The iterable returns a fresh tuple iterator for each `iter(batch)`. It does not put a moving position on the batch itself. Returning self from `__iter__` without implementing the iterator's `__next__` would be invalid; making the batch itself a single cursor would also change replay semantics. The example shows two readers actually advancing independently rather than merely checking final output.

`__contains__` performs membership directly without advancing an external cursor. If it were absent, Python could fall back to iteration; if `__iter__` were also absent, sequence-style `__getitem__` can provide another iteration path starting at zero and ending at `IndexError`. These fallbacks are useful compatibility mechanisms, not a reason to leave a central interface ambiguous.

**Try it:** should `batch[100:200]` raise the same error as `batch[100]`?

**Answer:** no. Delegated tuple slicing clips bounds and produces an empty selection, so this API returns an empty batch. A single unavailable position raises `IndexError`. Slicing and indexing ask different questions.

## 2.1.12.5 Give representations and comparisons truthful meanings

`repr` supplies a developer-oriented representation; `str` supplies a convenient human-facing one. Both methods must return strings. A useful representation is not necessarily executable constructor code, and a developer representation must not be assumed safe to fill with credentials or document contents.

Our final batch will show `DocumentBatch(size=3)` for repr and `3 documents` for str. The developer representation intentionally summarizes rather than reproduces every identifier. It is not a serialization format or a constructor expression that round-trips the object. If `__str__` is absent, the representation method provides the usual string fallback.

Equality compares the identifier tuples only for another exact DocumentBatch. Different batch objects with A, B are equal; A, B and B, A are unequal because order matters. A raw tuple is not treated as the same domain object merely because it contains the same strings. The method returns `NotImplemented` for unsupported operand types so Python can try the other operand's comparison behavior.

As [2.1.4](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4) established, `NotImplemented` is a protocol result, not `NotImplementedError` and not an exception to raise. Returning false immediately says the supported comparison was decided; returning NotImplemented says this implementation does not decide that operand combination. If neither side supports equality, Python falls back to identity-based equality. Unsupported ordering comparisons ordinarily fail with `TypeError`; defining equality does not automatically invent a useful ordering.

We deliberately keep the batch unhashable. Implementing equality is not a reason to bolt on an identity-derived hash; equal values must have compatible stable hashes. The read-only interface does not enforce stable internal state strongly enough to justify that additional promise.

## 2.1.12.6 Make operators cooperate rather than guess

For batches, addition will mean concatenation in order and will support another exact batch only. A batch plus a raw list returns NotImplemented from its addition method, allowing normal operator dispatch to decide the result. If neither side supports the operation, the expression raises `TypeError`.

A different type can give a useful meaning to reflected addition. The following small offset object supports addition with ordinary integers. The reflected method handles an integer on the left after ordinary integer addition cannot handle the offset object.

```python
class Offset:
    def __init__(self, value):
        self.value = value

    def __add__(self, other):
        if type(other) is not int:
            return NotImplemented
        return Offset(self.value + other)

    def __radd__(self, other):
        return self.__add__(other)

shift = Offset(4)
assert (shift + 3).value == 7
assert (3 + shift).value == 7
assert shift.__add__("3") is NotImplemented
try:
    shift + "3"
except TypeError:
    pass
else:
    raise AssertionError("unsupported operands were accepted")
```

This fixture assumes its stored value is an ordinary integer. The direct dunder call exposes the protocol result; the expression exposes Python's final failure behavior. Those are different observations. Raising `TypeError` immediately inside `__add__` for an unsupported operand would prevent the normal reflected fallback from being considered.

Operator dispatch has additional rules when the right operand's type is a proper subclass and supplies a reflected implementation; it can receive priority. Do not generalize the simple unrelated-type trace into a claim that the left method always executes first. The official data model defines those rules.

An in-place operation such as `+=` first has an opportunity to use `__iadd__`. If unavailable or declining the operands, Python falls back to ordinary addition behavior and assigns the result. Our batch omits `__iadd__`, so `batch += other` constructs a new concatenated batch and rebinds the name. An alias still refers to the old batch. The operator spelling alone does not guarantee mutation of the original object.

**Try it:** if batch concatenation accepts only batches, should `sum(batches)` work automatically with its default initial value zero?

**Answer:** no. Zero plus the first batch has no supported meaning in this API. Do not add a special arithmetic interpretation merely to make one helper work. Repeated concatenation can also repeatedly copy earlier references; use a deliberate builder when assembling many batches.

## 2.1.12.7 Callable objects and attribute fallback are separate protocols

A function is not the only callable object. A class can retain configuration in an instance and implement `__call__` to make that instance callable. This is an alternative to the configured closures from 2.1.8, especially when state needs a named object and additional operations.

```python
class Prefix:
    def __init__(self, prefix):
        self.prefix = prefix

    def __call__(self, text):
        return text.startswith(self.prefix)

accept = Prefix("doc-")
assert callable(accept)
assert accept("doc-7")
assert not accept("image-7")
```

The constructor stores a prefix, and later calls consult that stored state. This small fixture assumes string inputs. There is no reason to make DocumentBatch callable unless a clear domain operation deserves that syntax.

Attribute customization has its own boundary. `__getattribute__` participates in ordinary attribute access generally; `__getattr__` is the fallback after ordinary lookup fails with `AttributeError`. A fallback should either return the requested value or raise `AttributeError`, rather than quietly return None for every miss.

```python
class Record:
    def __init__(self, fields):
        self._fields = dict(fields)

    def __getattr__(self, name):
        try:
            return self._fields[name]
        except KeyError:
            raise AttributeError(name) from None

record = Record({"owner": "team"})
assert record.owner == "team"
assert not hasattr(record, "missing")
```

Normal lookup finds `_fields`, so this fallback does not recurse while reading its storage. Missing owner-like fields use the dictionary. Class attributes and methods still take precedence, so this is not a collision-free schema design. `hasattr` attempts attribute access and handles `AttributeError`; dynamic accessors can therefore execute code during what looks like a simple existence check.

Overriding `__getattribute__` carelessly can recurse when its implementation accesses its own attributes. Delegating internal lookup to `object.__getattribute__` is the usual starting point when that broader customization is actually needed. Prefer explicit fields or properties when they communicate the contract more clearly; this lesson does not build a general proxy.

## 2.1.12.8 Complete runnable document batch

The reference combines the validated snapshot, length fallback for truth, independent iteration, membership, indexing, type-preserving slicing, summary representations, exact-class equality, and concatenation. It supplies no item assignment, ordering, numeric reflection, or hash operation because those do not belong to this batch's promised interface.

Save it as `document_batch.py`, append the checks later on this page, and run `python3 document_batch.py`.

```python
class DocumentBatch:
    __hash__ = None

    def __init__(self, identifiers):
        if isinstance(identifiers, (str, bytes)):
            raise TypeError("supply identifiers, not one text or byte string")
        items = tuple(identifiers)
        if any(type(item) is not str for item in items):
            raise TypeError("identifiers must be ordinary strings")
        if any(item == "" for item in items):
            raise ValueError("identifiers must not be empty")
        self._items = items

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __contains__(self, identifier):
        return identifier in self._items

    def __getitem__(self, key):
        result = self._items[key]
        if isinstance(key, slice):
            return DocumentBatch(result)
        return result

    def __repr__(self):
        return f"DocumentBatch(size={len(self)})"

    def __str__(self):
        noun = "document" if len(self) == 1 else "documents"
        return f"{len(self)} {noun}"

    def __eq__(self, other):
        if type(other) is not DocumentBatch:
            return NotImplemented
        return self._items == other._items

    def __add__(self, other):
        if type(other) is not DocumentBatch:
            return NotImplemented
        return DocumentBatch(self._items + other._items)
```

The internal tuple gives constant container work for length and direct integer indexing. Membership can compare up to n identifiers; equality can compare corresponding identifiers until a difference or completion. Slicing k items and concatenating n plus m items require work proportional to the selected or combined references, including revalidation in this implementation. String-comparison costs and source iteration costs are additional. No timing or byte-level memory benchmark is claimed.

An input generator is consumed during construction, not retained as a lazy source. For an enormous or unending input, use an explicitly bounded or streaming design rather than rely on special-method syntax to change the storage model. A class can look like a sequence while having very different costs; communicate those costs alongside its interface.

Construction and resource release should also remain distinct. `__del__` is a finalization hook, not a dependable external-resource deadline and not simply a method guaranteed to run whenever a variable name is deleted. Use explicit ownership, `close`, or a managed `with` lifetime for resources. DocumentBatch owns no such external resource; context-manager implementation belongs to [2.1.14](README.md#topic-2-1-14).

**Independent exercise:** add a `__bool__` method that always returns true, including for an empty batch. What happens to `len(empty)` and `if empty`? Would that be a good change for this class?

**Solution:** length stays zero because its method is unchanged, but Boolean testing now selects `__bool__` before the length fallback and returns true. That can be a valid policy for another domain object whose existence matters independently of contained items. For this collection API it contradicts the emptiness behavior already promised, so it should not be added casually.

Special methods let an object participate in a vocabulary Python users already understand. Each supported operation should honor that vocabulary's contract; the methods you deliberately leave out are part of the design too.

## 2.1.12.9 Appendix: protocol verification

Append these checks after the complete class. They exercise actual operators and built-ins, not only direct dunder calls. A direct call is used separately where the distinction between NotImplemented and the final operator result matters.

```python
import unittest


class DocumentBatchTests(unittest.TestCase):
    def test_snapshot_validation_and_truth(self):
        source = ["A", "B"]
        batch = DocumentBatch(source)
        source.append("C")
        self.assertEqual(len(batch), 2)
        self.assertTrue(batch)
        self.assertFalse(DocumentBatch([]))
        for value in ["A", b"A", [1], [None]]:
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    DocumentBatch(value)
        with self.assertRaises(ValueError):
            DocumentBatch([""])

    def test_indexing_and_failure_types(self):
        batch = DocumentBatch(["A", "B", "C"])
        self.assertEqual(batch[0], "A")
        self.assertEqual(batch[-1], "C")
        self.assertEqual(batch[True], "B")
        with self.assertRaises(IndexError):
            _ = batch[3]
        with self.assertRaises(TypeError):
            _ = batch[1.5]
        with self.assertRaises(ValueError):
            _ = batch[::0]

    def test_slice_type_and_order(self):
        batch = DocumentBatch(["A", "B", "C"])
        sliced = batch[1:]
        self.assertIs(type(sliced), DocumentBatch)
        self.assertIsNot(sliced, batch)
        self.assertEqual(list(sliced), ["B", "C"])
        self.assertEqual(list(batch[::-1]), ["C", "B", "A"])
        self.assertEqual(list(batch[100:200]), [])
        self.assertEqual(list(batch), ["A", "B", "C"])

    def test_independent_iterators_and_membership(self):
        batch = DocumentBatch(["A", "B", "A"])
        left, right = iter(batch), iter(batch)
        self.assertIsNot(left, right)
        self.assertEqual(next(left), "A")
        self.assertEqual(next(left), "B")
        self.assertIn("A", batch)
        self.assertNotIn("missing", batch)
        self.assertEqual(list(right), ["A", "B", "A"])
        self.assertEqual(list(left), ["A"])
        with self.assertRaises(StopIteration):
            next(left)
        with self.assertRaises(StopIteration):
            next(left)

    def test_representations_are_summaries(self):
        batch = DocumentBatch(["private-document-id"])
        self.assertEqual(repr(batch), "DocumentBatch(size=1)")
        self.assertEqual(str(batch), "1 document")
        self.assertEqual(str(DocumentBatch([])), "0 documents")
        self.assertNotIn("private-document-id", repr(batch))

    def test_equality_order_and_unhashability(self):
        batch = DocumentBatch(["A", "B"])
        self.assertEqual(batch, DocumentBatch(["A", "B"]))
        self.assertNotEqual(batch, DocumentBatch(["B", "A"]))
        self.assertIs(batch.__eq__(("A", "B")), NotImplemented)
        self.assertFalse(batch == ("A", "B"))
        with self.assertRaises(TypeError):
            hash(batch)
        with self.assertRaises(TypeError):
            _ = batch < DocumentBatch(["C"])

    def test_concatenation_and_augmented_assignment_rebinding(self):
        original = DocumentBatch(["A"])
        alias = original
        combined = original + DocumentBatch(["B"])
        self.assertEqual(list(combined), ["A", "B"])
        self.assertEqual(list(original), ["A"])
        original += DocumentBatch(["C"])
        self.assertIsNot(original, alias)
        self.assertEqual(list(original), ["A", "C"])
        self.assertEqual(list(alias), ["A"])
        self.assertIs(original.__add__(["D"]), NotImplemented)
        with self.assertRaises(TypeError):
            _ = original + ["D"]

    def test_no_public_item_assignment(self):
        batch = DocumentBatch(["A"])
        with self.assertRaises(TypeError):
            batch[0] = "B"
        self.assertEqual(list(batch), ["A"])


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`, with variable timing. These checks establish the stated read-only public operations; they do not prove that direct private-attribute rebinding is impossible or that arbitrary subclass overrides preserve the contract.

## Sources

- Python Software Foundation, [Python 3.13 Data Model: Special method names](https://docs.python.org/3.13/reference/datamodel.html#special-method-names). Supports construction, representation, container and truth contracts, comparisons, NotImplemented, reflected and in-place operations, callable objects, attribute customization, and finalization qualifications.
- Python Software Foundation, [Python 3.13 Data Model: Special method lookup](https://docs.python.org/3.13/reference/datamodel.html#special-method-lookup). Supports the distinction between explicit instance attribute access and implicit class-based lookup, including bypass of ordinary attribute hooks.
- Python Software Foundation, [Python 3.13: Common sequence operations](https://docs.python.org/3.13/library/stdtypes.html#common-sequence-operations), with truth-value and tuple discussions. Supports the delegated indexing and slicing behavior, negative positions, bound clipping, order, and sequence storage semantics used by the example.
- Python Software Foundation, [Python 3.13: Built-in Functions](https://docs.python.org/3.13/library/functions.html), especially `len`, `iter`, `repr`, `str`, `callable`, and `hasattr`. Supports the public entry points tested by the examples and the observable behavior of attribute-existence checks. The domain meaning of batch equality, slicing result type, and concatenation is an application policy defined here.

Verification performed on CPython 3.13.11: all six independent guided examples executed successfully, and the complete class plus appendix passed eight unit tests. Checks covered implicit versus explicit method lookup, validated snapshot construction, length-based truth, indexing and failure types, type-preserving slices, independent cursor advancement, membership, summary representations, equality and unsupported operands, deliberate unhashability, reflected addition, augmented-assignment rebinding, callable instances, attribute fallback, and absence of public item assignment. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 45 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No general proxy, subclass contract, enforced immutability, external-resource finalization experiment, concurrent use, framework integration, or performance benchmark was tested.

Verified on: 2026-12-09
