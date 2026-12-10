<a id="topic-2-1-11"></a>

# 2.1.11 Write an argument-type-checking decorator using annotations

A backend helper declares `revision: int`, yet a caller passes `"latest"` and the function starts changing state before discovering the mismatch. Adding annotations did not create a runtime gate. A hurried decorator checks the first positional argument and appears to fix the problem—until the same value arrives by keyword, an omitted default has the wrong type, or `*args` hides several unchecked values.

A dependable argument checker needs three separate mechanisms: resolve what the annotations mean, bind the supplied call to named parameters, and apply an explicit checking policy before invoking the target. None of those mechanisms alone is a complete validator.

**Scope:** [study unit 2.1.11](README.md#topic-2-1-11), a synchronous argument-type-checking decorator using `inspect.signature`, `Signature.bind`, `BoundArguments.apply_defaults`, and `typing.get_type_hints`. It handles ordinary classes, `Any`, `None`, supported unions, defaults, and variadic parameters, while rejecting unsupported annotation forms. Prerequisites are [2.1.8 Decorators and closures](QA-2.1.8-decorators-and-closures.md#topic-2-1-8) and [2.1.9 Metadata versus runtime behavior](QA-2.1.9-preserve-decorator-metadata-with-functools-wraps.md#topic-2-1-9). This is not an implementation of Python's entire static type system, coercion, return-value validation, or a request-schema library.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11. Guided Python examples are independent. The complete implementation and its appendix form one runnable script. Targets are trusted, ordinary synchronous Python functions with truthful signatures and stable annotations/defaults after decoration. Custom signatures, unusual metaclasses, concurrent mutation, and annotations supplied by untrusted users are outside the contract. Generator and asynchronous function definitions are rejected rather than presented as validated deferred execution.

## 2.1.11.1 Establish what annotations do before interpreting them

A **type annotation** associates descriptive information with a parameter or result. A **static type checker** analyzes code without relying on this particular function call executing; a runtime checker inspects actual values during execution. Python's ordinary call mechanism does not enforce type annotations for us.

```python
def select_revision(document: str, revision: int = 1) -> tuple:
    return document, revision

assert select_revision("A", "latest") == ("A", "latest")
assert select_revision.__annotations__["revision"] is int
```

The annotation dictionary contains the integer class, but the body simply returns the supplied values. Nothing asks whether latest is an integer. Type hints can help tools and readers while still requiring an additional runtime policy if a call must be rejected.

Do not implement that policy by blindly running `isinstance(value, annotation)` for every possible annotation. An annotation may be a class, a string naming a class, a union, a parameterized container, or a special typing construct. These objects do not all support the same runtime operations.

For this lesson, a class annotation uses `isinstance`, which accepts subclass instances. That means `True` satisfies `int` because Boolean is an integer subclass. An ordinary integer does not satisfy `float` under this runtime policy, even where static typing conventions permit numeric compatibility. Exact integer revisions excluding Booleans require an explicit domain rule; we will not quietly equate this small runtime checker with all static typing semantics.

## 2.1.11.2 Bind call shape before checking value types

An **argument** is a value supplied by the caller; a **parameter** is its named receiving position in the function definition. Binding associates the supplied arguments with those parameters while enforcing calling rules.

Use a small document helper with a positional-only document, an ordinary defaulted revision, and a keyword-only flag. The slash ends the positional-only region; the star begins keyword-only parameters.

```python
from inspect import signature


def fetch(document: str, /, revision: int = 1, *, enabled: bool = True):
    return document, revision, enabled

sig = signature(fetch)
bound = sig.bind("A", enabled=False)
assert bound.arguments == {"document": "A", "enabled": False}
bound.apply_defaults()
assert bound.arguments == {"document": "A", "revision": 1, "enabled": False}

other = sig.bind("A", revision=2)
other.apply_defaults()
assert other.arguments == {"document": "A", "revision": 2, "enabled": True}
```

`inspect.signature` gives a structured description of the public call interface. Its `bind` method maps the first call's A to document and false to enabled. Revision is omitted from that initial mapping because the caller relied on its default. `apply_defaults` adds revision one. The second call supplies revision explicitly and receives the default true for enabled.

Both calls now have a complete parameter-to-value mapping. A checker can examine revision by name regardless of how it was supplied. Binding also rejects missing required arguments, duplicate assignments to one parameter, unexpected keywords, and positional-only or keyword-only violations. Those checks happen without invoking the target body. Error wording need not exactly match Python's direct-call wording, but invalid call shape raises `TypeError`.

`bind_partial` is not suitable for this gate: it allows some required arguments to remain unbound because it serves partial-call use cases. We need a complete valid call before considering execution.

A tempting `zip(args, annotations.values())` has no model for keyword arguments or omitted defaults and can misalign names. Reimplementing Python's argument-binding rules by hand adds complexity while missing precisely the cases the standard signature API represents.

## 2.1.11.3 Resolve annotations once, in the correct namespace

A **forward reference** describes a type by name rather than storing the class directly. It may be written as a string because the class name needs to be resolved later. `get_type_hints` evaluates resolvable references and returns a mapping of names to interpreted annotations.

```python
from typing import get_type_hints


def fetch(document: "str", *, revision: "int" = 1) -> "tuple":
    return document, revision

assert fetch.__annotations__["revision"] == "int"
hints = get_type_hints(fetch, include_extras=True)
assert hints["document"] is str
assert hints["revision"] is int
assert hints["return"] is tuple
```

The raw revision entry is text, while the resolved entry is the integer class. Trying to use the raw string as `isinstance`'s class argument would fail. The `return` entry is a result annotation, not a parameter named return; the argument checker will deliberately leave result checking out of its validation plan.

Resolve at decoration time and prepare the checks once. Per-call work then consists of binding and applying the prepared checks rather than repeatedly resolving annotation expressions. This chooses a snapshot policy: later annotation or default rebinding is unsupported, because a previously prepared signature and validation plan can become stale.

Resolution can fail. A string naming an unavailable class can raise `NameError`; names imported only for a static checker may be unavailable at runtime. A class local to some other function may require an explicit namespace rather than the inferred module globals. Do not catch those errors and silently disable checking. In this implementation, failure prevents decoration and must be fixed in the declaration or its resolution context.

Resolution can also evaluate expressions. Apply it only to trusted application declarations; treating arbitrary user-supplied annotation text as harmless schema data would cross an execution boundary. We do not evaluate annotations from uploaded documents or external requests.

A small trusted experiment makes evaluation visible. Defining the string annotation does not call `choose_type`; resolving it does. The side effect below is only an in-memory marker.

```python
from typing import get_type_hints

events = []

def choose_type():
    events.append("resolved")
    return int


def operation(value: "choose_type()"):
    return value

assert events == []
assert get_type_hints(operation)["value"] is int
assert events == ["resolved"]
```

`include_extras=True` preserves additional typing wrappers such as `Annotated`, rather than stripping their metadata and making an unsupported declaration look supported. Our checker rejects those wrappers. We also reject annotated functions whose hints are suppressed, for example through `typing.no_type_check`, rather than quietly validate an empty plan.

On Python 3.13, `get_type_hints` does not automatically turn `value: int = None` into an optional integer annotation. That automatic addition was removed in Python 3.11. The explicit annotation must permit `None` if an omitted default is to pass this checker.

## 2.1.11.4 Choose a small annotation language and reject the rest

A **predicate** is a function answering yes or no about a value. We will prepare one predicate for each annotated parameter. Supporting a small language honestly is better than accepting every annotation and ignoring the cases we do not understand.

| Annotation | Our runtime policy |
| --- | --- |
| Ordinary class with metaclass exactly `type` | `isinstance(value, class)` |
| `Any` | Accept every value deliberately |
| `None` | Accept only `None`, resolved to its runtime class |
| `A | B` or `typing.Union[A, B]` | Accept a value matching a supported member |
| Unannotated parameter | Skip value-type checking |
| `list[int]`, `Literal`, `Annotated`, protocols, type variables | Reject at decoration time |

A **metaclass** is the class of a class object. Limiting class annotations to those whose metaclass is the ordinary `type` avoids claiming support for specialized runtime-check behavior. Ordinary user-defined classes and built-in classes such as int, str, and list are accepted. A bare list annotation checks the outer object's class only; it does not validate elements. Parameterized `list[int]` would require an additional element policy and is intentionally rejected.

A **union** permits alternatives. `int | str` permits an integer or string; `int | None` additionally permits absence represented by None. `typing.Optional[int]` is another spelling of the latter concept, not a declaration that callers may omit a required argument. Omission depends on the function's default and call binding.

```python
from types import UnionType
from typing import Union, get_args, get_origin

annotation = int | str
assert get_origin(annotation) is UnionType
assert set(get_args(annotation)) == {int, str}
assert get_origin(Union[int, str]) is Union
assert isinstance(True, int)
assert not isinstance(1, float)
try:
    isinstance([1, 2], list[int])
except TypeError:
    pass
else:
    raise AssertionError("parameterized list unexpectedly usable as classinfo")
```

`get_origin` identifies a typing form; `get_args` exposes its members. Their concrete union representations in this example are verified for Python 3.13 and must not be assumed unchanged across every later Python version. Do not parse an annotation's printed string to recognize it.

The compiler below turns the supported forms into predicates. In a union it prepares every member before returning a predicate. This matters: a union containing an unsupported member should fail during decoration even if a particular call would match an earlier supported member.

```python
from types import UnionType
from typing import Any, Union, get_args, get_origin


def compile_check(annotation):
    if annotation is Any:
        return lambda value: True
    if annotation is None:
        annotation = type(None)
    if get_origin(annotation) in (UnionType, Union):
        checks = tuple(compile_check(member) for member in get_args(annotation))
        return lambda value: any(check(value) for check in checks)
    if type(annotation) is type:
        return lambda value: isinstance(value, annotation)
    raise TypeError(f"unsupported argument annotation: {annotation!r}")

accept = compile_check(int | None)
assert accept(3) and accept(None)
assert not accept("3")
assert compile_check(list)(["unchecked elements"])
try:
    compile_check(int | list[int])
except TypeError:
    pass
else:
    raise AssertionError("unsupported union member was ignored")
```

The lambda expressions create small functions returning their expression's result. Their enclosing bindings retain the selected annotation or member predicates, just as the closure lesson described. These predicates never convert a value. The text three fails the integer-or-None predicate instead of being coerced into an integer.

**Try it:** should `@check_arguments` allow a required `revision: int | None` to be omitted solely because None is in its union?

**Answer:** no. `sig.bind` first rejects the missing required argument. If the caller explicitly passes None, binding succeeds and the value predicate accepts it. A default is required to make omission legal.

## 2.1.11.5 Check variadic elements, not their temporary containers

After binding, a parameter declared `*revisions: int` is represented by one tuple. Its annotation applies to each extra argument, not to that tuple as a single integer. Similarly, `**labels: str` is represented by a dictionary, whose extra argument values each need to be strings.

```python
from inspect import signature


def collect(document: str, *revisions: int, **labels: str):
    return document, revisions, labels

bound = signature(collect).bind("A", 1, 2, owner="team")
bound.apply_defaults()
assert bound.arguments == {"document": "A", "revisions": (1, 2),
                           "labels": {"owner": "team"}}
empty = signature(collect).bind("A")
empty.apply_defaults()
assert empty.arguments["revisions"] == ()
assert empty.arguments["labels"] == {}
```

The checker inspects the parameter kind supplied by `inspect.Parameter`. A variable-positional parameter requires iterating its tuple; a variable-keyword parameter requires iterating its dictionary values. Other parameter kinds receive one predicate application to the bound value. `apply_defaults` creates empty tuple/dictionary entries when no extras were supplied, so the variadic loops naturally perform zero checks.

For `collect("A", 1, "two", owner="team")`, binding succeeds because the call shape is legal. The document predicate accepts A, the first revision accepts one, and the second revision rejects the string. The target body must not start. A diagnostic path such as `revisions[1]` identifies the offending extra position without printing its actual value.

```text
call -> bind -> add defaults -> check bound values -> target
          |                         |
          v                         v
     shape TypeError           value TypeError
     target not called         target not called
```

Only the final arrow crosses into target execution. This pre-call ordering is the guarantee the original backend problem needed. It is not a promise about objects staying valid after that point.

## 2.1.11.6 Complete runnable implementation

The outer decorator validates the target kind, captures its signature, resolves hints, and prepares a fixed plan of `(name, kind, predicate)` entries. Only annotated parameters enter that plan; resolved return hints are not compiled. Resolution still examines the whole annotation mapping, so an unresolved return reference can prevent decoration even though results are not checked.

At call time, binding and defaults produce the values to inspect. `require` raises a `TypeError` with the function name, parameter path, and expected annotation, but not the supplied value's representation. On success, the wrapper forwards the original arguments unchanged. It does not normalize argument spelling, substitute converted values, or alter the returned object.

Save this reference as `argument_checks.py`, append the verification block later on this page, and run `python3 argument_checks.py`.

```python
from functools import wraps
import inspect
from types import FunctionType, UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints


def compile_check(annotation):
    if annotation is Any:
        return lambda value: True
    if annotation is None:
        annotation = type(None)
    if get_origin(annotation) in (UnionType, Union):
        checks = tuple(compile_check(member) for member in get_args(annotation))
        return lambda value: any(check(value) for check in checks)
    if type(annotation) is type:
        return lambda value: isinstance(value, annotation)
    raise TypeError(f"unsupported argument annotation: {annotation!r}")


def check_arguments(function):
    if type(function) is not FunctionType:
        raise TypeError("target must be an ordinary Python function")
    if (inspect.iscoroutinefunction(function)
            or inspect.isgeneratorfunction(function)
            or inspect.isasyncgenfunction(function)):
        raise TypeError("deferred-execution functions are not supported")
    sig = inspect.signature(function)
    hints = get_type_hints(function, include_extras=True)
    if function.__annotations__ and not hints:
        raise TypeError("annotated function has suppressed type hints")
    plan = []
    for name, parameter in sig.parameters.items():
        if name in hints:
            plan.append((name, parameter.kind, compile_check(hints[name])))

    def require(name, path, value, predicate):
        if not predicate(value):
            raise TypeError(f"{function.__qualname__}: {path} expected {hints[name]!r}")

    @wraps(function)
    def wrapper(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        for name, kind, predicate in plan:
            value = bound.arguments[name]
            if kind is inspect.Parameter.VAR_POSITIONAL:
                for index, item in enumerate(value):
                    require(name, f"{name}[{index}]", item, predicate)
            elif kind is inspect.Parameter.VAR_KEYWORD:
                for key, item in value.items():
                    require(name, f"{name}[{key!r}]", item, predicate)
            else:
                require(name, name, value, predicate)
        return function(*args, **kwargs)

    return wrapper
```

For a hypothetical checked function `fetch(document: str, /, revision: int = 1)`, calling `fetch("A")` yields the completed mapping document A, revision one. Both predicates pass, then the original call uses its normal default. Calling `fetch("A", revision="latest")` produces the same parameter names with a different revision value; the integer check rejects it before the target can change state.

A default is checked when used during a call. A definition with `revision: int = None` can be decorated, but an omitted revision is then rejected before target execution. This policy exposes a mismatched default without pretending annotation resolution changes the declaration to Optional. Eager checking of all defaults during decoration is a possible alternative, provided it is stated and tested separately.

Signature and predicate preparation cost occurs once per decoration. Each invocation still builds a bound-argument mapping and visits checked values; variadic work grows with the number of supplied extras, and union work can grow with the number of alternatives. Bare container annotations do not inspect elements. No fixed nanosecond overhead or end-to-end performance result is claimed.

## 2.1.11.7 Understand the guarantee's limits

This checker establishes only that the bound values satisfy its supported predicates immediately before the target call. It cannot prove a string is a valid identifier, an integer is positive, a caller is authorized, or a file path belongs to an allowed directory. Those are application and schema constraints. Nor does it guarantee a mutable object's future contents or prevent another owner from mutating shared data.

A bare list accepts any list contents. Supporting `list[int]` would require element checks, with decisions about subclass handling, nesting, cycles, error paths, and work limits. Checking an arbitrary iterator's elements could consume it before the function receives it. A runtime validator must explain these costs and semantic changes rather than merely recurse over every object it encounters.

Metadata still needs to be honest. As 2.1.9 demonstrated, inspection may follow `__wrapped__` or consult custom signatures; a misleading wrapper can advertise parameters it cannot accept. This implementation assumes the captured signature matches the actual public call contract. It also rejects deferred-execution definitions directly; a synchronous function returning a coroutine or generator is not a guarantee that the later execution has been checked or awaited.

Return annotations are descriptive here. The target's result and exceptions propagate unchanged after successful argument checking. Already-bound methods, callable instances, protocols, custom-metaclass classes, parameterized containers, advanced typing constructs, and dynamic annotation updates need additional designs rather than accidental acceptance.

**Independent exercise:** extend the supported grammar to `list[int]` while leaving all other parameterized containers rejected. What should happen for `[]`, `[1, 2]`, `[1, "two"]`, and a list containing itself?

**Solution direction:** recognize origin list and exactly one supported element annotation; compile that predicate first. Require a list instance, then check its elements without changing the list. The first two examples pass; the mixed list fails at its second position. For `list[int]`, a self-referential element is itself a list and fails the integer predicate without recursive descent. More general nested container support would need a separate cycle and depth/work policy. This extension is not implemented by the reference.

Annotations describe an intended interface; a runtime gate must choose how to interpret that description. Resolve the declaration, bind the call, and check only what you can justify before crossing into execution.

## 2.1.11.8 Appendix: focused verification

Append this block after the complete implementation. Tests use target-entry markers to distinguish rejection before execution from a later failure inside a function. They also verify defaults, both variadic kinds, explicit opt-outs, unsupported forms, and the Python 3.13 annotation-resolution behavior used above.

```python
import unittest
from typing import Annotated, Optional, no_type_check


class ArgumentCheckTests(unittest.TestCase):
    def test_mixed_call_forms_and_defaults(self):
        entries = []

        @check_arguments
        def fetch(document: str, /, revision: int = 1, *, enabled: bool = True):
            entries.append((document, revision, enabled))
            return document, revision, enabled

        self.assertEqual(fetch("A"), ("A", 1, True))
        self.assertEqual(fetch("A", revision=2, enabled=False), ("A", 2, False))
        with self.assertRaises(TypeError):
            fetch("A", revision="latest")
        self.assertEqual(len(entries), 2)

    def test_invalid_call_shapes_do_not_enter_target(self):
        entries = []

        @check_arguments
        def fetch(document: str, /, revision: int = 1, *, enabled: bool = True):
            entries.append(1)

        calls = [((), {}), ((), {"document": "A"}),
                 (("A", 1, True), {}), (("A", 1), {"revision": 2}),
                 (("A",), {"unexpected": 1})]
        for args, kwargs in calls:
            with self.subTest(args=args, kwargs=kwargs):
                with self.assertRaises(TypeError):
                    fetch(*args, **kwargs)
        self.assertEqual(entries, [])

    def test_bad_default_is_checked_when_used(self):
        entries = []

        @check_arguments
        def fetch(revision: int = None):
            entries.append(revision)
            return revision

        with self.assertRaises(TypeError):
            fetch()
        self.assertEqual(entries, [])
        self.assertEqual(fetch(1), 1)

    def test_variadic_positional_values_are_checked_individually(self):
        entries = []

        @check_arguments
        def collect(*revisions: int):
            entries.append(revisions)
            return revisions

        self.assertEqual(collect(), ())
        self.assertEqual(collect(1, 2), (1, 2))
        with self.assertRaisesRegex(TypeError, r"revisions\[1\]"):
            collect(1, "two")
        self.assertEqual(entries, [(), (1, 2)])

    def test_variadic_keyword_values_are_checked_individually(self):
        entries = []

        @check_arguments
        def collect(**labels: str):
            entries.append(labels)
            return labels

        self.assertEqual(collect(), {})
        self.assertEqual(collect(owner="team"), {"owner": "team"})
        with self.assertRaisesRegex(TypeError, "labels"):
            collect(owner=3)
        self.assertEqual(len(entries), 2)

    def test_union_none_and_legacy_optional(self):
        @check_arguments
        def select(revision: int | str, note: Optional[str] = None):
            return revision, note

        self.assertEqual(select(1), (1, None))
        self.assertEqual(select("latest", "draft"), ("latest", "draft"))
        with self.assertRaises(TypeError):
            select([])
        with self.assertRaises(TypeError):
            select(1, 3)

    def test_class_policy_accepts_subclasses_and_bool_for_int(self):
        class Identifier(str):
            pass

        @check_arguments
        def select(document: str, revision: int, score: float):
            return document, revision, score

        document = Identifier("A")
        self.assertIs(select(document, True, 1.0)[0], document)
        with self.assertRaises(TypeError):
            select("A", 1, 1)

    def test_any_unannotated_and_bare_container_policies(self):
        @check_arguments
        def accept(value: Any, other, items: list):
            return value, other, items

        marker = object()
        items = [1, "mixed"]
        result = accept(marker, marker, items)
        self.assertIs(result[0], marker)
        self.assertIs(result[1], marker)
        self.assertIs(result[2], items)

    def test_unsupported_forms_fail_at_decoration(self):
        annotations = [list[int], int | list[int], Annotated[int, "positive"]]
        for annotation in annotations:
            with self.subTest(annotation=annotation):
                def operation(value):
                    return value
                operation.__annotations__ = {"value": annotation}
                with self.assertRaises(TypeError):
                    check_arguments(operation)
        with self.assertRaises(TypeError):
            @check_arguments
            @no_type_check
            def suppressed(value: int):
                return value

    def test_string_resolution_and_unresolved_reference(self):
        @check_arguments
        def operation(value: "int"):
            return value

        self.assertEqual(operation(3), 3)
        with self.assertRaises(TypeError):
            operation("3")
        with self.assertRaises(NameError):
            @check_arguments
            def missing(value: "MissingTypeForLesson"):
                return value

    def test_result_exception_and_metadata_are_preserved(self):
        payload = []

        def original(value: int) -> list[int]:
            """Return the shared payload."""
            return payload

        wrapped = check_arguments(original)
        self.assertIs(wrapped(1), payload)
        self.assertEqual(inspect.signature(wrapped), inspect.signature(original))
        self.assertEqual(wrapped.__doc__, original.__doc__)
        self.assertIs(wrapped.__wrapped__, original)
        failure = ValueError("target error")

        @check_arguments
        def broken(value: int):
            raise failure

        with self.assertRaises(ValueError) as caught:
            broken(1)
        self.assertIs(caught.exception, failure)

    def test_deferred_execution_definitions_are_rejected(self):
        def generate(value: int):
            yield value

        async def coroutine(value: int):
            return value

        async def async_generate(value: int):
            yield value

        for function in [generate, coroutine, async_generate]:
            with self.assertRaises(TypeError):
                check_arguments(function)
        with self.assertRaises(TypeError):
            check_arguments(42)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports twelve tests and `OK`, with environment-dependent timing. The return annotation `list[int]` in the result-preservation test is deliberately not compiled: only arguments are checked. No coercion occurs, and no test claims that passing these predicates establishes a complete business schema or static typing proof.

## Sources

- Python Software Foundation, [Python 3.13: `inspect.Signature.bind`](https://docs.python.org/3.13/library/inspect.html#inspect.Signature.bind), with signature inspection, parameter kinds, `BoundArguments.arguments`, `apply_defaults`, and function-kind predicates. Supports call-shape validation, omitted-default expansion, empty variadic defaults, and rejecting deferred-execution definitions.
- Python Software Foundation, [Python 3.13: `typing.get_type_hints`](https://docs.python.org/3.13/library/typing.html#typing.get_type_hints), with `Any`, `Union`, `Optional`, `get_origin`, and `get_args`. Supports the absence of automatic runtime enforcement, reference resolution, namespace failures, None normalization, annotation extras, `no_type_check` suppression, and the Python 3.11 change concerning default None values. The supported predicate language is this lesson's explicit policy.
- Python Software Foundation, [Python 3.13: `isinstance`](https://docs.python.org/3.13/library/functions.html#isinstance), with built-in class behavior. Supports subclass-based class checks, union class information, and `TypeError` for unsupported runtime class information. Parameterized-container and numeric-policy boundaries are also exercised in the guided examples.
- Python Software Foundation, [Python 3.13: `functools.wraps`](https://docs.python.org/3.13/library/functools.html#functools.wraps). Supports preservation of function descriptions and the immediate `__wrapped__` link; metadata preservation is distinguished from the runtime checks implemented here.

Verification performed on CPython 3.13.11: all seven independent guided examples executed successfully, and the complete implementation plus appendix passed twelve unit tests. Checks covered annotation nonenforcement, call binding, default expansion, trusted annotation-expression evaluation, string reference resolution, union representation, unsupported parameterized runtime class information, predicate compilation, variadic element semantics, rejection before target entry, positional/keyword rules, mismatched defaults, None/Optional behavior, subclass and numeric policy, Any and unannotated parameters, bare containers, unsupported annotations, suppressed hints, unresolved references, return/exception identity, metadata, and rejection of deferred-execution definitions. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 44 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No static type-checker integration, framework integration, recursive container validator, custom-signature policy, concurrency behavior, asynchronous adaptation, or performance benchmark was tested.

Verified on: 2026-12-09
