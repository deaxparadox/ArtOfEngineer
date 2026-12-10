<a id="topic-2-1-13"></a>

# 2.1.13 Dataclasses and `__slots__`

A backend passes document revisions through a queue. Each record needs a tenant, a document identifier, and a revision number. The hand-written initializer, representation, and equality methods are repetitive, so an engineer replaces them with a dataclass. Later, a typo creates an unexpected attribute, a supposedly frozen record still contains a changing list, and a memory estimate overlooks every instance dictionary.

Those are three different problems. Dataclasses generate methods from declared fields. Freezing restricts ordinary assignment. Slots control part of an instance's attribute-storage model. Combining them is useful only when their separate guarantees fit the record's contract.

**Scope:** [study unit 2.1.13](README.md#topic-2-1-13), generated dataclass behavior, field policies, default factories, post-initialization validation, equality and hashing, shallow freezing, slots, inheritance and weak-reference boundaries, and qualified memory evidence. Prerequisites are [2.1.12 Special-method contracts](QA-2.1.12-magic-and-dunder-methods.md#topic-2-1-12), [2.1.4 Key stability](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4), and [2.1.1 Shared references](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1). Type annotations remain descriptive unless code checks them, as [2.1.11](QA-2.1.11-argument-type-checking-decorator.md#topic-2-1-11) demonstrated.

**Setup:** Python 3.13, standard library only; examples are checked on CPython 3.13.11. Guided Python blocks run independently. The final revision-key implementation and its appendix form one runnable script. Ordinary construction and attribute access are assumed; deliberate low-level mutation and concurrent tampering are outside the guarantees. The revision key supports ordinary nonempty string identifiers and a positive ordinary integer revision. Backend scenarios are hypothetical.

## 2.1.13.1 Generate routine record methods without confusing them with validation

An ordinary class can initialize three fields and compare them explicitly. When that is the behavior we want, the dataclass decorator supplies the repetitive methods from field declarations.

```python
from dataclasses import dataclass


@dataclass
class Revision:
    tenant: str
    document: str
    revision: int = 1

first = Revision("T", "A")
second = Revision(tenant="T", document="A", revision=1)
assert first == second
assert first is not second
assert first.revision == 1
assert repr(first) == "Revision(tenant='T', document='A', revision=1)"

invalid = Revision("T", "A", revision="latest")
assert invalid.revision == "latest"
```

An **instance field** is a declared value associated with each record. The generated initializer accepts tenant, document, and a defaulted revision in declaration order, then assigns them to the instance. The default representation includes field names and their representations. Generated equality compares included fields in order and requires the two operands to have the identical class, rather than treating every object with similar attributes as equal.

The final construction succeeds despite its mismatched annotation. Dataclasses use annotations to identify fields; they do not normally validate the annotated types or coerce the supplied values. A record can therefore be convenient to construct and still be invalid for the application.

`@dataclass` also does not automatically generate ordering comparisons: `order=False` is the default. Enabling ordering compares the included fields in order, which is appropriate only if that ordering makes sense for the domain. A lexical tenant/document/revision order is not necessarily a job-priority policy.

Defining methods explicitly changes which methods are generated, according to each decorator option. In particular, if you provide your own initializer, the generated-initializer behavior discussed here no longer applies automatically. Treat the decorator as code generation with documented rules, not a new object system that overrides every method you write.

## 2.1.13.2 Choose field identity and defaults deliberately

A mutable import job may keep an attempt counter and a list of tags. A new job should receive a fresh empty tag list when the caller does not supply one. A shared class-level list would couple unrelated jobs.

```python
from dataclasses import dataclass, field, fields
from typing import ClassVar


@dataclass
class ImportJob:
    document: str
    attempts: int = field(default=0, compare=False)
    tags: list[str] = field(default_factory=list)
    kind: ClassVar[str] = "import"

first = ImportJob("A")
second = ImportJob("A")
assert first.tags is not second.tags
first.attempts += 1
assert first == second
first.tags.append("urgent")
assert first != second
assert second.tags == []
assert [item.name for item in fields(ImportJob)] == ["document", "attempts", "tags"]
```

`field` attaches policy to one declared field. Its `default_factory` is a zero-argument callable invoked when the generated initializer needs that field's default. Passing `list`, rather than calling `list()` in the declaration, asks for a new list at the relevant instance construction.

First and second begin with separate lists. Incrementing attempts does not affect equality because we explicitly set `compare=False`; adding urgent does affect equality because tags still participates. That is a domain decision: this example ignores retry progress when comparing jobs, but still distinguishes their tags. Changing comparison fields can change cache or deduplication semantics, so it should not be treated as cosmetic configuration.

A `ClassVar` annotation marks a class-level value rather than a dataclass instance field. Consequently kind is omitted from the generated initializer and from `dataclasses.fields`. `fields` is the supported field-introspection API; inspecting an instance dictionary or its slots is not an equivalent way to discover the record schema.

Default factories solve only the missing-argument case. If two callers explicitly supply the same list, both records retain that supplied list unless your code copies it. The factory is not a universal ownership transfer or deep-copy rule.

Python 3.13 rejects unhashable objects used directly as dataclass defaults, including the familiar `tags: list[str] = []` mistake. That is an approximation for detecting mutable defaults, not proof that all accepted defaults are immutable. A custom mutable but hashable object can still be shared accidentally. Understand the ownership contract rather than rely solely on that guard.

**Try it:** should a field excluded with `repr=False` disappear from equality, serialization, and storage too?

**Answer:** no. Each option controls a separate behavior. A hidden representation field remains stored and participates in equality unless its comparison policy also excludes it. Conversion helpers have their own rules.

## 2.1.13.3 Establish invariants after generated assignment

An **invariant** is a condition that valid instances must satisfy. Our revision key requires nonempty ordinary strings for tenant and document, and a positive ordinary integer revision. Boolean true must not stand in for revision one.

The generated initializer first assigns the fields, then calls `__post_init__` when that method exists. This is the place to validate the constructed state before ordinary construction returns it to the caller.

```python
from dataclasses import dataclass


@dataclass
class Revision:
    tenant: str
    document: str
    revision: int = 1

    def __post_init__(self):
        if type(self.tenant) is not str or type(self.document) is not str:
            raise TypeError("tenant and document must be ordinary strings")
        if not self.tenant or not self.document:
            raise ValueError("tenant and document must not be empty")
        if type(self.revision) is not int:
            raise TypeError("revision must be an ordinary integer")
        if self.revision < 1:
            raise ValueError("revision must be positive")

assert Revision("T", "A", 2).revision == 2
try:
    Revision("T", "A", True)
except TypeError:
    pass
else:
    raise AssertionError("Boolean revision accepted")
```

For T, A, two, the assignments complete and every check passes. For Boolean true, the strings pass, but the revision type check fails before construction returns. The type check precedes the numeric comparison so the positivity test is not asked to compare arbitrary objects with an integer.

This validates construction, not every future write. The mutable Revision instance could later receive `revision = 0` unless another mechanism controls assignment. A generated initializer also does not automatically call a non-dataclass base class's initializer; when inheriting from one, arrange required base initialization explicitly, often through post-initialization. If no initializer is generated because you supplied one, calling `__post_init__` is your responsibility.

`InitVar` is an additional option for initialization-only inputs: the generated initializer accepts the value and passes it to `__post_init__`, but it is not an ordinary stored dataclass field. Use that mechanism when construction needs auxiliary context, and define clearly which resulting state is retained. The final key needs no such hidden construction input.

## 2.1.13.4 Frozen fields are a shallow assignment policy

`frozen=True` generates methods that reject ordinary field assignment and deletion, usually reported as `FrozenInstanceError` for attempted field changes. It does not recursively freeze objects reached through those fields.

```python
from dataclasses import dataclass, field, FrozenInstanceError


@dataclass(frozen=True)
class FrozenJob:
    document: str
    tags: list[str] = field(default_factory=list)

job = FrozenJob("A")
try:
    job.document = "B"
except FrozenInstanceError:
    pass
else:
    raise AssertionError("frozen field reassigned")
job.tags.append("urgent")
assert job.tags == ["urgent"]
try:
    hash(job)
except TypeError:
    pass
else:
    raise AssertionError("list-containing value unexpectedly hashable")
```

The document assignment goes through the generated restriction. Appending a tag instead calls the already-referenced list's method, so the frozen instance's assignment hook has nothing to reject. The generated hash cannot hash that list. Frozen is neither deep immutability nor a guarantee that hashing every instance will succeed.

The usual default hash policies are:

| Options, with no explicit hash override | Result |
| --- | --- |
| `eq=True, frozen=False` | Unhashable by default |
| `eq=True, frozen=True` | Generate a field-based hash; participating values must be hashable |
| `eq=False` | Leave inherited hash behavior unchanged |

`unsafe_hash=True` can request hashing under other configurations, but does not make changing comparison fields safe. A changed key hash breaks the contract developed in 2.1.4. Choose stable value identity rather than use the option to silence an inconvenient error.

Freezing is also not a defense against deliberate low-level mutation. Techniques such as calling `object.__setattr__` can bypass generated assignment restrictions. The final key relies on ordinary trusted use and immutable built-in field values; it does not claim a security boundary against arbitrary Python code in the same process.

## 2.1.13.5 Understand slots before combining them with dataclasses

An ordinary user-defined instance commonly stores attributes in an instance dictionary. A typo such as assigning `revison` can therefore create a new attribute while leaving revision untouched. `__slots__` declares names whose storage is reserved for instances and can prevent automatic instance-dictionary creation.

```python
class SlottedRevision:
    __slots__ = ("document", "revision")

    def __init__(self, document, revision):
        self.document = document
        self.revision = revision

item = SlottedRevision("A", 1)
assert not hasattr(item, "__dict__")
item.revision = 2
assert item.revision == 2
try:
    item.revison = 3
except AttributeError:
    pass
else:
    raise AssertionError("unexpected dynamic attribute accepted")
```

The declared revision slot remains writable. Slots restrict storage shape; they do not enforce its annotated type, its numeric range, or frozen assignment behavior. You could assign a string to revision in this class unless validation controlled that write.

At class creation, slot names become **descriptors**, class-level objects managing access to the corresponding stored values. This is why manually declaring a slot and also assigning a same-named class attribute as its default is not the normal way to initialize it: the names conflict. Initialize manual slots in `__init__`, or let dataclasses generate the appropriate arrangement from fields.

```text
ordinary instance -> attribute dictionary -> field references
slotted instance  -> reserved named storage -> field references

both can reference the same string, list, or other payload
```

This is a conceptual storage diagram, not an exact byte-layout specification. A slot stores a reference to an object; it does not move a document's entire payload into compact inline storage or remove the payload's own memory cost.

For a dataclass, `slots=True` asks the decorator to generate slots. That option was added in Python 3.10. Unlike the usual default dataclass decoration, it returns a new class rather than just updating the original class object. Code retaining the original class identity and some inheritance patterns must account for that replacement.

## 2.1.13.6 Inspect inheritance and weak-reference boundaries

Slots do not erase storage inherited from a base class. Inheriting from an unslotted base that already supplies an instance dictionary leaves that dictionary available. Conversely, an ordinary subclass of a slotted base gains a dictionary unless the subclass declares slots too.

```python
class Base:
    __slots__ = ("document",)


class DynamicChild(Base):
    pass


class RestrictedChild(Base):
    __slots__ = ()

first = DynamicChild()
first.document = "A"
first.extra = "allowed"
assert first.__dict__ == {"extra": "allowed"}
second = RestrictedChild()
second.document = "B"
assert not hasattr(second, "__dict__")
try:
    second.extra = "rejected"
except AttributeError:
    pass
else:
    raise AssertionError("restricted child gained a dynamic field")
```

The empty slot tuple adds no new stored fields while preserving the inherited document slot. With dataclass inheritance, use `dataclasses.fields` to enumerate fields: since Python 3.11, generated slots omit names already supplied by base slots. The slot-name tuple is therefore not the full inherited field list.

A **weak reference** can observe an object without keeping it alive by itself. Ordinary slotted instances need weak-reference storage explicitly supplied by their class or a base. For dataclasses, Python 3.11 added `weakref_slot=True`, which requires `slots=True`.

```python
from dataclasses import dataclass
import weakref


@dataclass(slots=True)
class Compact:
    document: str


@dataclass(slots=True, weakref_slot=True)
class Observable:
    document: str

plain_slots = Compact("A")
try:
    weakref.ref(plain_slots)
except TypeError:
    pass
else:
    raise AssertionError("weak-reference storage unexpectedly present")
observed = Observable("B")
reference = weakref.ref(observed)
assert reference() is observed
```

This experiment checks weak-reference capability while a strong reference remains; it does not make a claim about garbage-collection timing after deletion. Weak-reference support also does not establish hashability, which a weak-key mapping may separately require.

There are additional documented Python 3.13 inheritance constraints. A no-argument `super()` call in a `slots=True` dataclass can fail because the decorator returned a replacement class while the method retained the original class context; the documented workaround is the explicit two-argument form. Passing required parameters to a base's `__init_subclass__` also conflicts with slotted dataclass creation. These cases deserve targeted tests when designing such hierarchies, rather than assuming the flat value-record example covers them.

## 2.1.13.7 Build a validated, frozen, slotted revision key

Now combine only the guarantees the revision key needs. Keyword-only construction makes tenant, document, and revision visible at call sites. Freezing restricts ordinary rebinding. Slots restrict incidental attributes for this flat class. The post-initialization checks ensure the generated equality and hash operate over validated immutable built-in values.

Save this reference as `revision_dataclass.py`, append the verification block later on this page, and run `python3 revision_dataclass.py`.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class RevisionKey:
    tenant: str
    document: str
    revision: int = 1

    def __post_init__(self):
        if type(self.tenant) is not str or type(self.document) is not str:
            raise TypeError("tenant and document must be ordinary strings")
        if not self.tenant or not self.document:
            raise ValueError("tenant and document must not be empty")
        if type(self.revision) is not int:
            raise TypeError("revision must be an ordinary integer")
        if self.revision < 1:
            raise ValueError("revision must be positive")
```

Constructing `RevisionKey(tenant="T", document="A")` assigns T, A, and the default one, then validates those values. Independently reconstructing the same fields produces an equal key with a compatible hash, which can find the same dictionary entry. Another tenant or revision produces a different value key. The tuple-key lesson's identity policy has become a named record without changing its domain distinctions.

`dataclasses.replace(key, revision=2)` constructs a new instance using the normal initialization path and therefore reruns `__post_init__`. The original remains unchanged, while a proposed revision zero is rejected. This is a controlled value update, not mutation of a dictionary key already stored under its old hash.

The key preserves identifier text exactly; it performs no trimming, Unicode normalization, or authorization check. Its default generated representation includes its fields. If identifiers are sensitive in a deployment, choose a representation and logging policy deliberately rather than assume a dataclass is automatically redacted.

## 2.1.13.8 Measure the right object before promising memory savings

Slots can reduce per-instance attribute-storage overhead, which can matter when many small records are live. The useful benefit depends on the class hierarchy, number of instances, interpreter build, and what those records reference. A large shared payload or retained per-record list may dominate the storage difference.

The following shallow-size experiment uses two fields and the same input values. It prints separate objects' reported sizes rather than call them a complete process-memory measurement.

```python
from dataclasses import dataclass
from sys import getsizeof


@dataclass
class Plain:
    document: str
    revision: int


@dataclass(slots=True)
class Compact:
    document: str
    revision: int

plain = Plain("A", 1)
compact = Compact("A", 1)
sizes = {"plain_object": getsizeof(plain),
         "plain_dict": getsizeof(plain.__dict__),
         "compact_object": getsizeof(compact)}
assert hasattr(plain, "__dict__")
assert not hasattr(compact, "__dict__")
print(sizes)
```

On the checked CPython 3.13.11 environment, this experiment reported 48 bytes for the plain instance, 296 bytes for its attribute dictionary, and 48 bytes for the compact instance. These are observations for the exact experiment, not universal sizes. Looking at the instance alone would have missed the dictionary entirely; adding the reported sizes still would not account for referenced strings, shared class storage, allocator behavior, or a complete workload's retained memory.

`sys.getsizeof` reports memory directly attributed to the measured object, not everything reachable from it. Instance dictionaries can also share implementation structures, so extrapolating one small object's dictionary result into a fixed per-record saving is unreliable. For a real optimization, measure representative populations and lifetimes with an appropriate allocation profiler, then assess whether the lost dynamic-attribute flexibility is acceptable. No speedup or whole-workload memory percentage is claimed here.

Conversion helpers have their own costs and disclosure behavior. `asdict` recursively converts nested dataclasses and built-in containers and deep-copies other values. It is not simply a zero-copy view over fields, and `repr=False` does not remove a field from that conversion.

```python
from dataclasses import asdict, dataclass, field


@dataclass
class Session:
    token: str = field(repr=False)

session = Session("example-token")
assert repr(session) == "Session()"
assert asdict(session) == {"token": "example-token"}
```

For a shallow mapping of field references, iterate `fields` and use `getattr` deliberately. For an external response, select the permitted fields explicitly. Formatting, copying, and data disclosure are different policies.

Field ordering also remains part of generated initialization. A required positional field after a defaulted positional field is invalid, including when the ordering arises through inheritance. Keyword-only fields can help express a compatible constructor, but they do not remove the need to reason about inherited fields and base initialization.

**Independent exercise:** add a mutable list of labels to the frozen RevisionKey. Should the class remain a reliable value key merely because it still uses `frozen=True` and `slots=True`?

**Solution:** no. A participating list is unhashable, and its contents can change despite freezing. If labels belong to key identity, validate and store an immutable representation with explicit order/duplicate semantics. If they do not belong to identity, keep that metadata outside the key or justify exclusion from equality and hashing together. Excluding it only from the hash does not make a changing equality policy safe.

Dataclasses automate selected methods; slots constrain selected storage; freezing constrains ordinary writes. A trustworthy record comes from combining those mechanisms with a clear identity and ownership policy, not from treating any one option as a synonym for correctness.

## 2.1.13.9 Appendix: focused verification

Append these tests after the complete RevisionKey implementation. The guided blocks separately exercise factories, inheritance, weak references, shallow freezing, and memory reporting. These tests concentrate on the finished value-key contract and its update path.

```python
from dataclasses import fields, FrozenInstanceError, replace
import inspect
import unittest


class RevisionKeyTests(unittest.TestCase):
    def test_keyword_constructor_and_default(self):
        key = RevisionKey(tenant="T", document="A")
        self.assertEqual(key.revision, 1)
        with self.assertRaises(TypeError):
            RevisionKey("T", "A")
        parameters = inspect.signature(RevisionKey).parameters.values()
        self.assertTrue(all(p.kind is inspect.Parameter.KEYWORD_ONLY
                            for p in parameters))

    def test_equal_values_find_the_same_mapping_entry(self):
        first = RevisionKey(tenant="T", document="A", revision=1)
        second = RevisionKey(tenant="T", document="A", revision=1)
        self.assertIsNot(first, second)
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        mapping = {first: "stored"}
        self.assertEqual(mapping[second], "stored")

    def test_identity_fields_distinguish_entries(self):
        keys = [RevisionKey(tenant="T", document="A", revision=1),
                RevisionKey(tenant="U", document="A", revision=1),
                RevisionKey(tenant="T", document="B", revision=1),
                RevisionKey(tenant="T", document="A", revision=2)]
        self.assertEqual(len(set(keys)), 4)
        self.assertNotEqual(keys[0], ("T", "A", 1))

    def test_validation_rejects_types_and_values(self):
        cases = [(None, "A", 1, TypeError), ("T", 7, 1, TypeError),
                 ("", "A", 1, ValueError), ("T", "", 1, ValueError),
                 ("T", "A", True, TypeError), ("T", "A", 1.0, TypeError),
                 ("T", "A", "1", TypeError), ("T", "A", 0, ValueError),
                 ("T", "A", -1, ValueError)]
        for tenant, document, revision, error in cases:
            with self.subTest(tenant=tenant, revision=revision):
                with self.assertRaises(error):
                    RevisionKey(tenant=tenant, document=document, revision=revision)

    def test_frozen_fields_reject_ordinary_changes(self):
        key = RevisionKey(tenant="T", document="A")
        with self.assertRaises(FrozenInstanceError):
            key.revision = 2
        with self.assertRaises(FrozenInstanceError):
            del key.document
        self.assertEqual(key.revision, 1)

    def test_slots_and_field_introspection(self):
        key = RevisionKey(tenant="T", document="A")
        self.assertFalse(hasattr(key, "__dict__"))
        self.assertEqual([item.name for item in fields(key)],
                         ["tenant", "document", "revision"])

    def test_replace_constructs_and_revalidates(self):
        original = RevisionKey(tenant="T", document="A")
        updated = replace(original, revision=2)
        self.assertEqual(original.revision, 1)
        self.assertEqual(updated.revision, 2)
        self.assertIsNot(original, updated)
        with self.assertRaises(ValueError):
            replace(original, revision=0)
        with self.assertRaises(TypeError):
            replace(original, revision=True)

    def test_text_is_preserved_without_hidden_normalization(self):
        key = RevisionKey(tenant=" T ", document="A")
        self.assertEqual(key.tenant, " T ")
        self.assertNotEqual(key, RevisionKey(tenant="T", document="A"))


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`, with environment-dependent timing. No test claims that a frozen key resists deliberate low-level mutation, that slots erase inherited dictionaries, or that equal keys must have distinct hashes from every unequal key.

## Sources

- Python Software Foundation, [Python 3.13: dataclasses](https://docs.python.org/3.13/library/dataclasses.html). Supports generated methods, exact-class equality, field/default-factory policies, post-initialization, ClassVar/InitVar handling, frozen/hash rules, slots and weakref options with version changes, inheritance qualifications, replacement, and recursive conversion behavior.
- Python Software Foundation, [Python 3.13 Data Model: `__slots__`](https://docs.python.org/3.13/reference/datamodel.html#slots). Supports reserved attribute storage, descriptors, instance-dictionary and weak-reference behavior, inheritance, and the distinction between slot layout and object immutability.
- Python Software Foundation, [Python 3.13: weakref](https://docs.python.org/3.13/library/weakref.html). Supports weak references not keeping objects alive by themselves and the need for explicit weak-reference support in ordinary slotted classes. No collection-timing guarantee is inferred.
- Python Software Foundation, [Python 3.13: `sys.getsizeof`](https://docs.python.org/3.13/library/sys.html#sys.getsizeof). Supports the direct-object scope of shallow size reporting and implementation-dependent qualifications. Reported byte values are observed in this lesson's experiment, not sourced benchmark results or a complete retained-memory model.

- Mark Shannon, [PEP 412: Key-Sharing Dictionary](https://peps.python.org/pep-0412/), created February 8, 2012. Supports the CPython design background for shared instance-dictionary key structures and why a shallow single-instance probe is not a fixed whole-population memory model. No historical benchmark is presented as a measurement of this lesson.

Verification performed on CPython 3.13.11: all nine independent guided Python examples executed successfully, and the complete RevisionKey plus appendix passed eight unit tests. Checks covered generated methods without automatic type validation, default-factory independence, comparison-field policy, ClassVar introspection, post-initialization validation, shallow freezing, hash failure for list-containing frozen values, writable slots and rejected dynamic attributes, inherited dictionary behavior, weak-reference capability, keyword-only construction, value-key equality and hashing, invalid inputs, ordinary frozen-field assignment/deletion, field introspection, replacement revalidation, and preserved identifier text. The shallow size experiment reported 48 bytes for the plain instance, 296 for its dictionary, and 48 for the slotted instance; these are direct-object observations, not a complete retained-memory result. All five source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 46 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No whole-population memory profile, throughput benchmark, garbage-collection timing experiment, complex dataclass inheritance implementation, concurrency behavior, or external integration was tested.

Verified on: 2026-12-09
