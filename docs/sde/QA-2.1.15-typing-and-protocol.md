<a id="topic-2-1-15"></a>

# 2.1.15 Typing and Protocol

A document renderer accepts one database client directly. Tests must either construct that client or imitate a large interface the renderer barely uses. A second storage backend arrives with the same lookup capability but a different class hierarchy. The renderer needs a smaller contract: accept an identifier and tenant, then return a document or report absence.

Typing can describe that boundary without making every implementation inherit a shared application base class. It can also expose mistakes before a particular execution reaches them. Neither benefit turns an annotation into input validation or proves that a storage implementation respects tenant isolation.

**Scope:** [study unit 2.1.15](README.md#topic-2-1-15), static versus runtime typing, narrowing, Any versus object, reusable generic relationships, structural interfaces with Protocol, compatible method signatures, mutable-member constraints, and runtime protocol limitations. Prerequisites are [2.1.11 Runtime annotation checking](QA-2.1.11-argument-type-checking-decorator.md#topic-2-1-11), [2.1.13 Dataclass records](QA-2.1.13-dataclasses-and-slots.md#topic-2-1-13), and ordinary classes, methods, and containers. Runtime request-schema validation has a separate lesson, 2.1.16.

**Setup:** Python 3.13, standard library for execution; verification uses CPython 3.13.11 and mypy 2.1.0. Static checking is an additional development tool, not a runtime dependency of the application. The final example is a synchronous in-memory document reader with trusted typed records and no external I/O. The negative-check file is intentionally invalid for static analysis and must not be executed as an application. No provider SDK, web framework, concurrent store, or authorization system is implemented.

## 2.1.15.1 Explain what a type check establishes

A **static type checker** analyzes declared and inferred types without executing the program's business operations. A **runtime check** examines values during an actual execution. Python itself does not reject ordinary function arguments merely because they disagree with annotations, which the earlier checker lesson demonstrated.

For example, `str | None` means a value may be a string or None. It does not mean every string is a valid document identifier. The checker must account for both alternatives before accepting string-only operations.

```python
def display_title(title: str | None) -> str:
    if title is None:
        return "untitled"
    return title.upper()

assert display_title(None) == "untitled"
assert display_title("cover") == "COVER"
```

Before the test, title has two permitted alternatives. In the None branch, the function returns immediately. On the remaining path, the checker can treat title as a string. This reduction of possible types using control flow is **type narrowing**. The expected output follows from the branch that actually executes, not from automatic conversion of None into text.

A checker can find an attempted `title.upper()` before narrowing. It cannot infer that a document belongs to a tenant simply because both have str annotations. Type compatibility is one layer of correctness, not a proof of every domain rule, network outcome, or state transition.

Checking strength also depends on configuration, annotation coverage, imports, and available dependency stubs. A **stub** supplies type declarations for code a checker does not inspect directly. Missing or overly permissive declarations can weaken the analyzed boundary. Run the checker over the intended code, rather than treat the existence of annotated files as evidence that they were checked.

## 2.1.15.2 Distinguish unknown data from an explicit escape hatch

`object` means an ordinary Python object whose more specific type is not known at this boundary. It does not give the checker permission to assume arbitrary methods. Narrow it before a type-specific operation.

```python
from typing import Any


def normalize_identifier(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("identifier must be text")
    return value.strip()


def unchecked_use(value: Any) -> None:
    value.operation_that_might_not_exist()

assert normalize_identifier(" A ") == "A"
try:
    normalize_identifier(3)
except TypeError:
    pass
else:
    raise AssertionError("nontext identifier was accepted")
```

`Any` deliberately permits operations and assignments that would otherwise require type evidence. The checker accepts the method call in unchecked_use, but an integer passed to that function would still fail at runtime. The example does not execute that invalid call. Any is useful at controlled integration boundaries, but allowing it to spread can make apparently checked code lose useful guarantees.

| Annotation choice | What a consumer may assume statically | What it validates at runtime by itself |
| --- | --- | --- |
| `object` | Only operations valid for a general object, until narrowed | Nothing |
| `Any` | Permissive operations without normal type evidence | Nothing |
| `str | None` | One of the declared alternatives, requiring relevant narrowing | Nothing |
| `Protocol` interface | Declared members with compatible types | Nothing by ordinary annotation alone |

`cast(Target, value)` is another static assertion: it tells the checker to treat value as Target and returns the value unchanged. It is not parsing, conversion, or validation. Similarly, TypedDict describes dictionary keys and value types to static tools; its instances are ordinary dictionaries at runtime. Validate untrusted input before treating it as an application record rather than use a cast to silence the boundary.

## 2.1.15.3 Discover the interface from the consumer's actual need

The renderer needs one operation: get a document by identifier within a tenant. It does not need connection setup, bulk mutation, index administration, or every method of a storage vendor's client. Express the smallest useful interface with `typing.Protocol`.

```python
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Document:
    tenant: str
    identifier: str
    text: str


class DocumentReader(Protocol):
    def get(self, identifier: str, /, *, tenant: str) -> Document | None:
        ...


class MissingReader:
    def get(self, identifier: str, /, *, tenant: str) -> None:
        return None


def render(reader: DocumentReader, identifier: str, *, tenant: str) -> str:
    document = reader.get(identifier, tenant=tenant)
    if document is None:
        return "not found"
    return document.text

reader: DocumentReader = MissingReader()
assert render(reader, "A", tenant="T") == "not found"
```

A **protocol member** is an attribute or method the interface requires. The ellipsis marks the method declaration's unspecified implementation in this interface; consumers should receive concrete implementations, not instantiate the protocol itself. The document parameter is positional-only because of the slash, while tenant is keyword-only because of the star.

MissingReader does not inherit DocumentReader. A static checker can nevertheless recognize that its method supports the required call and returns an allowed result. Returning only None is a narrower promise than Document-or-None and fits this reader's intentional behavior.

This is **structural subtyping**: compatibility follows the supported members and their types. **Nominal subtyping** instead depends on an explicit class relationship. A shared base class can be useful when implementations intentionally share behavior or a controlled hierarchy; it is not required merely to describe this small consumer-facing capability.

```text
renderer -> DocumentReader contract
                     ^
                     |
          compatible get(...) methods
             ^                   ^
             |                   |
        memory reader      missing reader

implementations need no shared application base class
```

Runtime calls still follow ordinary attribute lookup and method invocation. Protocol adds a statically expressible interface; it does not install a dispatcher or magically choose an implementation. Passing the dependency into render is **dependency injection**: the caller supplies the concrete collaborator, making the boundary replaceable and testable.

**Try it:** should a protocol for this renderer include delete, save, and reconnect because the current database client happens to expose them?

**Answer:** no. Those members would unnecessarily restrict compatible readers and make test substitutes larger. Add a member when the consumer's promised behavior needs it, not because one implementation supplies it.

## 2.1.15.4 Match complete calling contracts, not just method names

A compatible implementation must accept calls the interface permits. Method name equality is insufficient. Argument types, positional and keyword rules, required parameters, and result types all contribute.

Our renderer may call `reader.get("A", tenant="T")`. An implementation requiring `account=` instead of tenant cannot support that call. Renaming a positional-only identifier parameter is harmless to this interface because consumers cannot supply its name. Renaming a keyword-capable parameter can be an observable incompatibility.

An implementation also cannot narrow the accepted identifier from str to int and still promise the same interface. In general, accepting a broader input type can fit a consumer's narrower requirement, while returning a more specific allowed result can fit a broader output promise. This direction-sensitive compatibility is why a superficial “same number of parameters” check is inadequate.

The relationship is often explained using **contravariance** for inputs and **covariance** for outputs: a substitute must accept at least the promised inputs and produce no results outside the promised output type. Those terms describe substitutability, not a requirement to weaken every annotation to object or Any. We will deliberately submit incompatible implementations to the checker later rather than merely assert that it catches them.

Protocols do not specify latency, freshness, retries, authorization, or what happens when the backend is unavailable. Document those behavioral rules separately. Two readers can satisfy the same signature while having very different operational or business semantics.

## 2.1.15.5 Preserve type relationships with generics

Sometimes the important fact is a relationship between types, not one concrete class. A helper returning the first element should return the same element type its input sequence contains.

```python
from collections.abc import Sequence
from typing import TypeVar, assert_type

T = TypeVar("T")


def first(values: Sequence[T]) -> T:
    if not values:
        raise ValueError("sequence must not be empty")
    return values[0]

assert_type(first(["A", "B"]), str)
assert_type(first([1, 2]), int)
assert first(["A", "B"]) == "A"
try:
    first([])
except ValueError:
    pass
else:
    raise AssertionError("empty sequence accepted")
```

A **type variable** names the element-type relationship. A **generic** function or class is parameterized by such a type. T is not a runtime instruction to manufacture or convert values; it lets a checker connect the argument element type with the result type. `assert_type` asks a supporting checker to verify an inferred type and simply returns its input at runtime.

Sequence describes indexed readable sequence operations, so the helper does not require a concrete list or permission to append. It does not promise deep immutability or prevent another owner from changing a mutable implementation. The empty case is a runtime condition we handle explicitly; element typing alone cannot prove every sequence is nonempty.

Mutable types explain why substitutability is not always covariance. A list of strings cannot generally be used as a writable list of arbitrary objects: a consumer could append an integer, violating the original string-list contract. This inability to freely substitute either direction is called **invariance**. A read-oriented interface can offer a more flexible relationship when its operations genuinely do not introduce incompatible writes.

Protocols can be generic too. An output-only source can relate its returned type to its protocol parameter; an input sink has the opposite substitutability direction. The typing specification defines how variance is declared or inferred. Keep the initial DocumentReader concrete until its consumers actually need several document-result types; generics should express a useful relationship rather than decorate a simple interface with unused parameters.

## 2.1.15.6 A writable attribute promises more than a readable property

A protocol declaration `value: object` permits the consumer to assign an arbitrary object to that attribute. A concrete class whose value is promised to remain a string cannot safely satisfy that writable contract merely because a string is an object.

A read-only property declares only that the consumer may read the value. That can accept a concrete object exposing a narrower readable value, including a class with an ordinary writable attribute when viewed through this read-only interface.

```python
from typing import Protocol


class ReadOnlyValue(Protocol):
    @property
    def value(self) -> object:
        ...


class Label:
    def __init__(self, value: str) -> None:
        self.value = value


def read_value(item: ReadOnlyValue) -> object:
    return item.value

assert read_value(Label("A")) == "A"
```

The property syntax says the protocol offers no setter. It does not freeze the concrete Label object or make every reference to that object read-only. Another owner can still update Label.value under its own contract. The difference is the operations a consumer using ReadOnlyValue is entitled to perform.

The negative static fixture below checks the writable version explicitly. Avoid explaining mutable protocol attributes as “just check the current value's type”: static compatibility must remain safe for the operations consumers can perform later.

## 2.1.15.7 Runtime-checkable protocols are not runtime type validators

Ordinary protocol classes are primarily static interfaces. `@runtime_checkable` permits a limited isinstance-style structural check. It checks attribute presence, not full argument or return annotations. The following is a deliberate runtime-only probe of an incompatible class, not a positive static typing fixture.

```python
from typing import Protocol, runtime_checkable


@runtime_checkable
class ByteReader(Protocol):
    def read(self, size: int) -> bytes:
        ...


class WrongReader:
    def read(self) -> int:
        return 7

candidate = WrongReader()
assert isinstance(candidate, ByteReader)
assert candidate.read() == 7
```

The runtime probe succeeds despite the incompatible call signature and result type. A static assignment of WrongReader to ByteReader should be rejected. Treat the runtime probe as limited capability discovery, not evidence that `read(100)` will return bytes, complete promptly, or obey a security policy.

On Python 3.12 and later, these runtime protocol checks use `inspect.getattr_static` rather than the older hasattr-based lookup, and the required member set is fixed at protocol-class creation for these checks. Attribute proxies and monkey-patching can therefore behave differently from intuitive dynamic lookup. Check the relevant runtime version instead of assuming every object manufacturing attributes on demand will pass.

For runtime-checkable protocols containing data members rather than only methods, isinstance checks are permitted but issubclass checks are not: the latter can raise TypeError because an instance may acquire data attributes during initialization. Do not treat instance and subclass probes as interchangeable. For external payloads, use actual parsing and schema validation. For semantic behavior, use focused tests and documented contracts. Adding runtime_checkable does not replace either task.

## 2.1.15.8 Complete document-reader implementation

The final code keeps the consumer small and supplies two unrelated implementations. MemoryReader snapshots the initial mapping of `(tenant, identifier)` to Document. MissingReader intentionally reports absence. The renderer depends on neither concrete class.

Save this as `document_reader.py`. Duplicate input keys use the last supplied record, as ordinary dictionary construction does. The fixture holds trusted Document values; dataclass annotations do not validate incoming JSON. The explicit tenant key prevents accidental cross-tenant key conflation in this mapping, but does not authenticate a caller or establish permission to request that tenant.

```python
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Document:
    tenant: str
    identifier: str
    text: str


class DocumentReader(Protocol):
    def get(self, identifier: str, /, *, tenant: str) -> Document | None:
        ...


class MemoryReader:
    def __init__(self, documents: Iterable[Document]) -> None:
        self._documents = {(item.tenant, item.identifier): item
                           for item in documents}

    def get(self, identifier: str, /, *, tenant: str) -> Document | None:
        return self._documents.get((tenant, identifier))


class MissingReader:
    def get(self, identifier: str, /, *, tenant: str) -> None:
        return None


def render(reader: DocumentReader, identifier: str, *, tenant: str) -> str:
    document = reader.get(identifier, tenant=tenant)
    if document is None:
        return "not found"
    return document.text
```

For tenant T and identifier A, the reader performs one mapping lookup and returns the matching record. The None branch covers a missing pair. Returning Document exposes its text only on the narrowed branch, so the consumer does not assume absence has a text attribute. Two tenant namespaces may contain the same identifier without overwriting each other.

An actual storage adapter would also need error translation and ownership rules. This interface reports ordinary absence as None; it does not specify that every database or network failure should be converted into absence. Preserve that distinction when implementing the boundary for a real provider.

## 2.1.15.9 Verify both accepted and rejected programs

For reproducible static checking, use mypy 2.1.0, the version exercised here. In a separate development environment it can be installed with `python3 -m pip install mypy==2.1.0`; it need not become an application runtime dependency. Run from a directory containing the three files described below. The commands explicitly select Python 3.13 semantics and strict checking. When integrating the examples into an existing project, inspect its checker configuration and import paths too.

Save the following positive checks as `typing_positive.py`, alongside document_reader.py:

```python
from collections.abc import Sequence
from typing import Protocol, TypeVar, assert_type
from document_reader import Document, DocumentReader, MemoryReader, MissingReader, render

reader: DocumentReader = MemoryReader([Document("T", "A", "cover")])
missing: DocumentReader = MissingReader()
assert render(reader, "A", tenant="T") == "cover"
assert render(missing, "A", tenant="T") == "not found"
assert_type(render(reader, "A", tenant="T"), str)

T = TypeVar("T")


def first(values: Sequence[T]) -> T:
    if not values:
        raise ValueError("sequence must not be empty")
    return values[0]

assert_type(first([Document("T", "A", "cover")]), Document)
assert_type(first(["A", "B"]), str)


class ReadOnlyValue(Protocol):
    @property
    def value(self) -> object:
        ...


class Label:
    def __init__(self) -> None:
        self.value = "A"

readable: ReadOnlyValue = Label()
assert readable.value == "A"
```

Check them with `python3 -m mypy --strict --python-version 3.13 document_reader.py typing_positive.py`. The expected result is successful checking of both source files. The positive script can also be executed with `python3 typing_positive.py`, though its runtime assertions are not a substitute for its static assertions.

Now save the intentionally invalid static fixture as `typing_negative.py`. Do not run it as a Python application.

```python
from typing import Protocol
from document_reader import Document, DocumentReader


def require_reader(reader: DocumentReader) -> None:
    pass


class WrongResult:
    def get(self, identifier: str, /, *, tenant: str) -> str:
        return "not a Document"


class WrongKeyword:
    def get(self, identifier: str, /, *, account: str) -> Document | None:
        return None

require_reader(WrongResult())
require_reader(WrongKeyword())


class WritableValue(Protocol):
    value: object


class Label:
    def __init__(self) -> None:
        self.value = "A"

writable: WritableValue = Label()


def append_number(values: list[object]) -> None:
    values.append(3)

labels = ["A"]
append_number(labels)
```

Run `python3 -m mypy --strict --python-version 3.13 typing_negative.py`. With the recorded checker version, expect four errors: an incompatible result type, a keyword-name mismatch, an incompatible writable attribute type, and invariant list incompatibility. The nonzero checker exit status is the successful outcome of this negative experiment. Exact message formatting can vary; the rejected contracts are the evidence that matters.

The negative script is separated because executing it would not demonstrate static rejection: the first two helper calls have empty bodies, and the later list-writing function could actually append an integer to the string list. Python execution does not consult the checker's decision automatically.

## 2.1.15.10 Runtime contract checks and remaining limits

Save these runtime checks as `test_document_reader.py` beside document_reader.py and run `python3 -m unittest -v test_document_reader.py`. They check behavior the type signatures cannot establish by themselves.

```python
import unittest
from document_reader import Document, MemoryReader, MissingReader, render


class ReaderTests(unittest.TestCase):
    def test_lookup_and_absence(self) -> None:
        reader = MemoryReader([Document("T", "A", "cover")])
        self.assertEqual(render(reader, "A", tenant="T"), "cover")
        self.assertEqual(render(reader, "missing", tenant="T"), "not found")

    def test_tenant_keys_remain_distinct(self) -> None:
        reader = MemoryReader([Document("T", "A", "first"),
                               Document("U", "A", "second")])
        self.assertEqual(render(reader, "A", tenant="T"), "first")
        self.assertEqual(render(reader, "A", tenant="U"), "second")
        self.assertEqual(render(reader, "A", tenant="other"), "not found")

    def test_unrelated_missing_implementation(self) -> None:
        self.assertEqual(render(MissingReader(), "A", tenant="T"), "not found")

    def test_source_membership_is_snapshotted(self) -> None:
        source = [Document("T", "A", "cover")]
        reader = MemoryReader(source)
        source.append(Document("T", "B", "later"))
        self.assertEqual(render(reader, "B", tenant="T"), "not found")

    def test_duplicate_pair_uses_last_record(self) -> None:
        reader = MemoryReader([Document("T", "A", "old"),
                               Document("T", "A", "new")])
        self.assertEqual(render(reader, "A", tenant="T"), "new")
```

The expected summary reports five tests passing. Neither this suite nor the static checker proves that a future remote adapter has the same semantics. Maintain shared behavior tests for each adapter where those semantics matter, while keeping provider-specific failure and ownership tests as well.

Protocols do not add automatic runtime validation work to each ordinary call, but they can influence tooling, wrappers, and optional runtime probes. Static checking adds development-time analysis cost and depends on tool versions and configuration. No runtime throughput, latency, or memory benchmark is claimed here.

**Independent exercise:** a backend returns a document for the right identifier but ignores the supplied tenant. Will Protocol reject its implementation if the signature and annotated result are correct? How would you catch that defect?

**Solution:** the protocol alone cannot reject that semantic behavior. Test identical identifiers under two tenant scopes and missing scopes, define the authorization boundary separately, and run the contract tests against the concrete adapter. A matching method signature is necessary for substitutability at the typed call boundary, but is not sufficient for correct business behavior.

Typing makes assumptions and relationships visible to tools; Protocol lets a consumer name the capabilities it actually needs. Keep those structural promises small and pair them with behavior tests and validated boundaries, so a successful check means something precise.

## Sources

- Python Software Foundation, [Python 3.13: typing](https://docs.python.org/3.13/library/typing.html), especially Protocol, runtime_checkable, Any, cast, TypedDict, TypeVar, and assert_type. Supports the runtime/static distinction, structural interfaces, generic relationships, runtime-probe limitations, and Python 3.12 runtime-protocol lookup changes.
- Python Typing Specification, [Protocols](https://typing.python.org/en/latest/spec/protocol.html), current specification consulted on the verification date. Supports structural assignability, compatible members, parameter and result contracts, mutable members, read-only properties, and generic protocol variance.
- Python Typing Specification, [Generics](https://typing.python.org/en/latest/spec/generics.html), current specification consulted on the verification date. Supports type-variable relationships and the substitutability rules underlying variance and mutable-container restrictions. Example outcomes are separately checked with the recorded tool version.
- Mypy project, [Protocols and structural subtyping, v2.1.0 documentation source](https://github.com/python/mypy/blob/v2.1.0/docs/source/protocols.rst). Version-pinned official checker documentation supporting structural implementation, read-only protocol members, signature compatibility, and runtime-protocol qualifications. Static outcomes were executed with mypy 2.1.0.

Verification performed on CPython 3.13.11 with mypy 2.1.0: all six independent guided examples executed successfully, the positive fixture executed successfully, and five runtime reader tests passed. Strict static checking with Python 3.13 semantics accepted document_reader.py and typing_positive.py. The negative fixture was not executed; static checking returned the expected nonzero status with exactly four diagnostics for incompatible results, keyword naming, writable attribute type, and mutable-list invariance. Checks covered narrowing, object versus Any boundaries, structural implementation without inheritance, generic result inference, read-only views, limited runtime protocol probing, lookup/absence, tenant key separation, source-membership snapshotting, and the explicit duplicate-key policy. Python documentation, the typing specification, and version-pinned mypy documentation were inspected. All four cited sources were read, and all four source URLs returned HTTP 200 in the completed link check. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 48 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No external schema validator, provider adapter, authorization enforcement, concurrent store, second type checker, or runtime performance benchmark was tested.

Verified on: 2026-12-10
