<a id="topic-2-1-9"></a>

# 2.1.9 Preserve decorator metadata with `functools.wraps`

A backend operation still returns the right value after decoration, but its documentation now says `wrapper`. A tool inspecting its arguments sees `*args, **kwargs` instead of the document identifier and revision it expects. The wrapper preserved the call's result while losing information other code uses to understand the operation.

Fixing the displayed name alone helps one symptom. It does not restore documentation, annotations, custom attributes, or a reliable route back through several wrapper layers. Python provides a standard metadata-preservation mechanism; understanding its limits matters just as much as knowing where to put it.

**Scope:** [study unit 2.1.9](README.md#topic-2-1-9), `functools.wraps`, `update_wrapper`, assigned versus updated attributes, `__wrapped__` chains, signature inspection, shared metadata references, and interface honesty. Prerequisites are [2.1.8 Decorators and closures](QA-2.1.8-decorators-and-closures.md#topic-2-1-8) and [2.1.1 Object references](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1). Runtime annotation checking belongs to [2.1.11](README.md#topic-2-1-11); this lesson explains why copying annotations does not provide it.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11, with implementation details checked against that tagged source. Guided Python blocks run independently. Examples use ordinary Python functions, ordinary evaluated annotations, no custom `__signature__`, and synchronous forwarding unless a block explicitly demonstrates a broken interface. Backend-tool scenarios are hypothetical; no particular framework's behavior is assumed.

## 2.1.9.1 Reproduce a correct call with misleading metadata

Use one coherent operation: `fetch(document_id, revision=1)` returns the selected identifier and revision as a tuple. A slash makes the identifier positional-only; the star makes revision keyword-only. An annotation such as `document_id: str` describes a type expectation but does not enforce it during an ordinary Python call.

```python
from inspect import signature


def fetch(document_id: str, /, *, revision: int = 1) -> tuple:
    """Return the selected document revision."""
    return (document_id, revision)


def bare(function):
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)
    return wrapper

wrapped = bare(fetch)
assert wrapped("doc-7", revision=2) == ("doc-7", 2)
assert wrapped.__name__ == "wrapper"
assert wrapped.__doc__ is None
assert list(signature(wrapped).parameters) == ["args", "kwargs"]
assert list(signature(fetch).parameters) == ["document_id", "revision"]
```

The wrapper is a new function object. Its own definition supplies the name wrapper, no documentation string, and two collecting parameters. Nothing in the closure that retains `function` automatically tells inspection tools to present the retained function's interface.

**Metadata** is descriptive information associated with an object: here its name, documentation, annotations, and attached attributes. **Introspection** means examining live objects to discover information about them. `inspect.signature` returns a structured representation of a callable's advertised parameters and return annotation. Its `parameters` mapping preserves parameter order, which makes the difference visible without relying on exact printed formatting.

A hypothetical documentation generator might display this signature. A hypothetical registration system might use a function name as a label. Those systems can therefore observe a change even while our ordinary call test passes. The exact consequences depend on which attributes each consumer reads; metadata preservation is not a universal compatibility promise for every framework.

## 2.1.9.2 Repair the wrapper at the point where it is defined

The wrapper must remain the object that executes; replacing it with the original would discard the decorator's behavior. Instead, copy the conventional descriptive attributes and establish a link to the wrapped object.

```python
from functools import wraps
from inspect import signature


def fetch(document_id: str, /, *, revision: int = 1) -> tuple:
    """Return the selected document revision."""
    return (document_id, revision)


def transparent(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)
    return wrapper

wrapped = transparent(fetch)
assert wrapped is not fetch
assert wrapped.__name__ == "fetch"
assert wrapped.__doc__ == fetch.__doc__
assert wrapped.__wrapped__ is fetch
assert signature(wrapped) == signature(fetch)
assert wrapped("doc-7", revision=2) == ("doc-7", 2)
```

`wraps(function)` is a decorator factory: it returns a decorator configured with the original function. Applying that decorator to wrapper updates wrapper's metadata and returns wrapper itself. It does not replace wrapper's executable body with fetch's body. The final call still enters wrapper and forwards its arguments.

The lower-level operation is `update_wrapper(wrapper, function)`. It performs the update directly and returns the wrapper. `@wraps(function)` expresses that operation conveniently at wrapper definition time. It belongs above the nested wrapper, not above the outer decorator factory that accepts a different kind of input.

```text
caller -> wrapped function object -> forwarding body -> fetch
                 |
                 +-- __name__: "fetch"
                 +-- __doc__: original description
                 +-- __wrapped__ ---------------------> fetch
```

The diagram separates the call path from the descriptive link. `__wrapped__` lets tools discover fetch, but it is the explicit `function(*args, **kwargs)` statement that invokes fetch. Deleting or changing that link would affect inspection without rewriting the closure's call target.

**Try it:** if the wrapper records an event before forwarding, does adding `@wraps(function)` cause that event to disappear because inspection now reports fetch's signature?

**Answer:** no. The wrapper's body still executes. Inspection follows metadata; execution follows the code and references established by the decorator.

## 2.1.9.3 Understand assignment, dictionary update, and sharing

The Python 3.13 default `WRAPPER_ASSIGNMENTS` names six attributes. `WRAPPER_UPDATES` names the wrapper's attribute dictionary. The distinction determines what is replaced, what is merged, and what remains shared.

| Default assigned attribute | Meaning |
| --- | --- |
| `__module__` | Name of the function's defining module |
| `__name__` | Function's simple descriptive name |
| `__qualname__` | Qualified name including enclosing definitions |
| `__doc__` | Documentation string, or `None` |
| `__annotations__` | Parameter and return annotations |
| `__type_params__` | Generic-function type parameters, a tuple |

Generic functions can declare type parameters; their detailed typing rules are not needed here. Python added copying of `__type_params__` to these defaults in 3.12. Defaults can change across versions, so do not turn a memorized attribute list into a timeless language guarantee.

For assigned attributes, the pinned implementation obtains the wrapped value and assigns it to the wrapper. This is reference assignment, not a deep copy. For the default updated attribute, it calls `wrapper.__dict__.update(wrapped.__dict__)`: entries from the original are merged into the wrapper's separate attribute dictionary, replacing equal keys. Then it sets `wrapper.__wrapped__` to the immediate wrapped object, deliberately doing that last.

```python
from functools import update_wrapper


def original(value: int = 3) -> int:
    """Original description."""
    return value

original.tags = []
original.category = "document"


def wrapper(*args, **kwargs):
    return original(*args, **kwargs)

wrapper.category = "internal"
updated = update_wrapper(wrapper, original)
assert updated is wrapper
assert wrapper.category == "document"
assert wrapper.__dict__ is not original.__dict__
assert wrapper.tags is original.tags
assert wrapper.__annotations__ is original.__annotations__
assert original.__defaults__ == (3,)
assert wrapper.__defaults__ is None

wrapper.tags.append("shared")
assert original.tags == ["shared"]
original.__doc__ = "Revised description."
assert wrapper.__doc__ == "Original description."
```

The dictionaries are separate, but the tags entry in each reaches the same list. Appending through one reference is visible through the other. The assigned annotation dictionary is also the same dictionary in this pinned implementation. Rebinding the original documentation attribute later does not rerun the update, so the wrapper still refers to the previously assigned string.

The default helper does not copy `__code__`, `__defaults__`, or `__kwdefaults__` as assigned attributes. Copying a default value into a wrapper would not by itself transform its parameter list anyway. A successful transparent call uses the original function's argument binding when the wrapper forwards; signature inspection uses a separate mechanism.

If a decorator needs its own public attribute, set it after metadata merging or choose a namespace that avoids collisions. Set `updated=()` only when deliberately declining the default custom-attribute merge; that choice can hide attributes another layer relies on. Likewise, changing `assigned` replaces that attribute selection rather than magically adding every default to it. Ordinary decorators should start with the defaults and justify exceptions.

## 2.1.9.4 Separate the advertised signature from the executable parameters

By default, `inspect.signature` follows a wrapper's `__wrapped__` link when finding a signature. That is why the repaired wrapper reports fetch's positional-only identifier and keyword-only revision. It is not evidence that `wraps` generated a new function body with those parameters.

```python
from functools import wraps
from inspect import Parameter, signature


def fetch(document_id: str, /, *, revision: int = 1) -> tuple:
    return (document_id, revision)


@wraps(fetch)
def wrapper(*args, **kwargs):
    return fetch(*args, **kwargs)

advertised = signature(wrapper)
local = signature(wrapper, follow_wrapped=False)
assert advertised == signature(fetch)
assert list(local.parameters) == ["args", "kwargs"]
assert local.parameters["args"].kind is Parameter.VAR_POSITIONAL
assert local.parameters["kwargs"].kind is Parameter.VAR_KEYWORD
assert local.return_annotation is tuple
assert wrapper.__code__ is not fetch.__code__
assert wrapper(123, revision="latest") == (123, "latest")
```

`follow_wrapped=False` declines unwrapping. For these ordinary functions it exposes the wrapper's collecting parameters, while its return annotation remains the copied tuple annotation. The two views can therefore differ in parameter shape while sharing descriptive fields.

The last call demonstrates a separate boundary: copied annotations are not runtime validators. Python accepts those values here because neither function body checks their types. An annotation-aware checker would require additional logic, which belongs to 2.1.11.

Some callables publish a custom `__signature__`, which CPython inspection may consult. Its detailed semantics are implementation-specific. In particular, `follow_wrapped=False` is not a general command to ignore all custom signature metadata. Our examples deliberately have no such attribute. Tools also need a policy for callables whose signatures cannot be inspected; `inspect.signature` can raise `TypeError` or `ValueError` rather than always producing a result.

## 2.1.9.5 Preserve each link in a stack of wrappers

When one properly wrapped decorator surrounds another, `__wrapped__` should point to the immediate inner callable, not jump directly to the original. That chain makes individual layers discoverable.

```python
from functools import wraps
from inspect import unwrap


def transparent(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)
    return wrapper


def original(value):
    return value * 2

inner = transparent(original)
outer = transparent(inner)
assert outer.__wrapped__ is inner
assert inner.__wrapped__ is original
assert unwrap(outer) is original
assert outer(4) == 8
```

`inspect.unwrap` follows the links until it reaches an object without another link. `update_wrapper` sets the immediate link after merging the inner function's attributes so that an existing inner `__wrapped__` entry does not accidentally flatten the chain.

One decorator that omits preservation can break discovery of everything beneath it. An outer well-behaved layer cannot reconstruct a missing link from another function's closure reliably. Fix the layer that lost the contract rather than assuming the outermost `wraps` repairs the whole stack. A manually introduced cycle is also invalid; `inspect.unwrap` detects a cyclic link chain and raises `ValueError` instead of following it forever.

The links are ordinary accessible attributes, not a security membrane. A caller can deliberately reach an underlying function and bypass wrapper behavior. Access control still depends on controlled entry points and application design, as the preceding decorator lesson explained.

## 2.1.9.6 Detect the wrapper that advertises an interface it no longer supports

Metadata copying is appropriate when the wrapper preserves the public calling contract. If the decorator removes a parameter or changes the result type, blindly showing the original interface can mislead both people and tools.

```python
from functools import wraps
from inspect import signature


def fetch(document_id: str, /, *, revision: int = 1) -> tuple:
    return (document_id, revision)


@wraps(fetch)
def fixed_revision(document_id):
    return fetch(document_id, revision=1)

assert signature(fixed_revision) == signature(fetch)
assert fixed_revision("doc-7") == ("doc-7", 1)
try:
    fixed_revision("doc-7", revision=2)
except TypeError:
    pass
else:
    raise AssertionError("narrow wrapper accepted the original interface")
```

Inspection advertises a revision parameter because it follows fetch. The actual call first reaches fixed_revision's narrower parameter list and rejects revision before entering its body. Metadata did not make the wrapper capable of handling that keyword.

This is an intentionally incorrect use of a transparent-interface convention. If an adapter genuinely exposes a different interface, define and document that interface honestly. Custom signatures or selective metadata policies may be appropriate for specialized tools, but they are a separate design, not something this lesson implements by assigning one magic attribute.

Preserving descriptions also does not change when computation occurs. Decorating a synchronous wrapper with `wraps` does not turn it into an `async def` function or make it await a coroutine. Nor does it make returned generators run before the wrapper returns. Execution protocol, metadata, and caller expectations must agree separately.

**Try it:** a wrapper returns a string but copies a wrapped function's `-> int` annotation. Has `wraps` converted the returned value or merely published a misleading description?

**Answer:** only the description changed. The wrapper returns whatever its body returns. Correct either the adapter's behavior or its declared public interface; do not use metadata preservation as a substitute for a semantic contract.

## 2.1.9.7 Complete runnable reference and focused checks

This reference consolidates the transparent forwarding wrapper developed above. It adds no business behavior: its purpose is to isolate the metadata contract before more substantial decorators in 2.1.10. Production decorators would put their additional call behavior inside the wrapper while preserving the same forwarding and inspection principles where applicable.

Save it as `preserve_metadata.py`, then run `python3 preserve_metadata.py`. The tests compare parameter objects and object identities, rather than rely on a particular printed signature layout.

```python
from functools import wraps
import inspect
import unittest


def transparent(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)
    return wrapper


def fetch(document_id: str, /, *, revision: int = 1) -> tuple:
    """Return the selected document revision."""
    return (document_id, revision)


class MetadataTests(unittest.TestCase):
    def test_descriptions_and_advertised_signature(self):
        wrapped = transparent(fetch)
        for name in ("__module__", "__name__", "__qualname__", "__doc__",
                     "__annotations__", "__type_params__"):
            self.assertEqual(getattr(wrapped, name), getattr(fetch, name))
        self.assertEqual(inspect.signature(wrapped), inspect.signature(fetch))
        self.assertEqual(wrapped("doc-7", revision=2), ("doc-7", 2))

    def test_wrapper_parameters_and_code_remain_distinct(self):
        wrapped = transparent(fetch)
        local = inspect.signature(wrapped, follow_wrapped=False)
        self.assertEqual(list(local.parameters), ["args", "kwargs"])
        self.assertIs(local.return_annotation, tuple)
        self.assertIsNot(wrapped.__code__, fetch.__code__)
        self.assertIsNone(wrapped.__kwdefaults__)
        self.assertEqual(fetch.__kwdefaults__, {"revision": 1})

    def test_immediate_links_and_unwrapping(self):
        inner = transparent(fetch)
        outer = transparent(inner)
        self.assertIs(outer.__wrapped__, inner)
        self.assertIs(inner.__wrapped__, fetch)
        self.assertIs(inspect.unwrap(outer), fetch)

    def test_missing_inner_link_cannot_be_reconstructed(self):
        def bare(*args, **kwargs):
            return fetch(*args, **kwargs)

        outer = transparent(bare)
        self.assertIs(inspect.unwrap(outer), bare)
        self.assertNotEqual(inspect.signature(outer), inspect.signature(fetch))

    def test_custom_attributes_are_shallowly_merged(self):
        def operation(value: int) -> int:
            return value

        operation.tags = []
        wrapped = transparent(operation)
        self.assertIsNot(wrapped.__dict__, operation.__dict__)
        self.assertIs(wrapped.tags, operation.tags)
        self.assertIs(wrapped.__annotations__, operation.__annotations__)
        wrapped.tags.append("shared")
        self.assertEqual(operation.tags, ["shared"])

    def test_result_and_exception_identity(self):
        payload = []
        self.assertIs(transparent(lambda: payload)(), payload)
        failure = ValueError("failure")

        def broken():
            raise failure

        with self.assertRaises(ValueError) as caught:
            transparent(broken)()
        self.assertIs(caught.exception, failure)

    def test_original_argument_rules_still_apply(self):
        wrapped = transparent(fetch)
        with self.assertRaises(TypeError):
            wrapped(document_id="doc-7")
        with self.assertRaises(TypeError):
            wrapped("doc-7", 2)
        self.assertEqual(wrapped(123, revision="latest"), (123, "latest"))

    def test_unwrap_rejects_a_cycle(self):
        wrapped = transparent(fetch)
        wrapped.__wrapped__ = wrapped
        with self.assertRaises(ValueError):
            inspect.unwrap(wrapped)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`, with variable timing. Metadata is set during decoration; repeated calls do not need to rerun `update_wrapper`. Each wrapper nevertheless adds another function call and retains references to its target and copied or merged metadata. Custom attribute dictionaries can be large, so copying their entries is not universally fixed-cost work. No execution-time or memory benchmark is claimed.

The tests cover ordinary function objects in the stated runtime. They do not demonstrate compatibility with a web framework, a static type checker, a callable class, or every built-in callable. Static typing of decorators, including preserving parameter types in a type checker's model, needs typing constructs beyond the runtime metadata helper.

**Independent exercise:** a decorator sets `wrapper.category = "instrumented"` before calling `update_wrapper`, while the original has `category = "document"`. Which value wins, and how would you make the decorator's chosen category survive without disabling all custom-attribute propagation?

**Solution:** the original's document value wins during the dictionary update. Assign the wrapper's category after metadata copying, or use a deliberately separate attribute namespace. Disabling the entire update could also avoid the collision, but would discard unrelated original attributes. Choose the smallest policy change consistent with the public contract.

A wrapper has executable behavior and a description of that behavior. `wraps` helps preserve the description and the route to the original; trustworthy interfaces still require the call path, advertised signature, and actual results to tell the same story.

## Sources

- Python Software Foundation, [Python 3.13: `functools.update_wrapper` and `wraps`](https://docs.python.org/3.13/library/functools.html#functools.update_wrapper). Supports assigned/updated defaults, missing-attribute behavior, immediate `__wrapped__` links, the convenience decorator factory, and the Python 3.12 addition of type-parameter metadata.
- Python Software Foundation, [Python 3.13: `inspect.signature`](https://docs.python.org/3.13/library/inspect.html#inspect.signature), with `inspect.unwrap`. Supports default unwrapping, `follow_wrapped=False`, signature objects, inspection failures, cycle detection, and the implementation-specific qualification on `__signature__`.
- Python Software Foundation, [Python 3.13 Data Model: User-defined functions](https://docs.python.org/3.13/reference/datamodel.html#user-defined-functions). Supports function attributes, annotations, executable code, positional and keyword defaults, and the distinction between descriptive fields and execution state.
- CPython contributors, [v3.13.11 `Lib/functools.py`](https://github.com/python/cpython/blob/v3.13.11/Lib/functools.py), `WRAPPER_ASSIGNMENTS`, `WRAPPER_UPDATES`, `update_wrapper`, and `wraps`. Pinned implementation evidence for reference assignment, dictionary merging, return identity, and setting the immediate wrapped link last. These details were checked against the example runtime rather than assumed for later Python versions.

Verification performed on CPython 3.13.11: all six independent guided Python examples executed successfully, and the complete reference passed eight unit tests. Checks covered metadata loss and restoration, wrapper identity, shallow custom-attribute merging, shared annotation references, unchanged executable defaults and code, advertised versus local signatures, nested immediate links, missing-link behavior, cyclic-link rejection, unchanged argument rules, result and exception identity, and the deliberately misleading narrow-interface example. Official Python 3.13 documentation and tagged CPython v3.13.11 functools source were inspected. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 42 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No framework integration, custom-signature implementation, static type-checker integration, asynchronous protocol adaptation, concurrency behavior, or performance benchmark was tested.

Verified on: 2026-12-09
