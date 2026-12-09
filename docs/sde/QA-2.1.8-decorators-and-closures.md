<a id="topic-2-1-8"></a>

# 2.1.8 Decorators and closures

Several backend operations need the same small behavior: record that a call started, then record whether it returned or failed. Copying that code into every operation makes future corrections repetitive. Moving it into a helper raises another question: how can the helper remember which operation it should call later, along with the configuration for that operation?

Python functions can retain access to their enclosing bindings, and functions can transform other functions. A closure answers the first question; a decorator gives the second idea a convenient definition-time syntax. Understanding the ordinary function calls underneath the syntax is what makes both tools predictable.

**Scope:** [study unit 2.1.8](README.md#topic-2-1-8), function objects, enclosing bindings, closure state, `nonlocal`, late binding, decorator factories, argument forwarding, composition order, and the boundary of synchronous wrappers. Prerequisites are functions, exceptions, [2.1.1 References and mutation](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), and [2.1.5 Deferred execution](QA-2.1.5-iterators-and-generators.md#topic-2-1-5). Nested functions appeared in [1.2.9 Backtracking](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9); here their retained state becomes the main subject. Detailed metadata preservation belongs to [2.1.9](README.md#topic-2-1-9); timing, retry, and caching decorators belong to [2.1.10](README.md#topic-2-1-10).

**Setup:** Python 3.13, standard library only; examples are checked on CPython 3.13.11. Guided Python blocks run independently. The complete reference includes focused tests. The main decorator is for ordinary synchronous functions and a caller-owned in-memory event list. It does not implement a durable audit log, authentication, concurrency control, or instrumentation of asynchronous execution. All backend scenarios are hypothetical.

## 2.1.8.1 A function is a value before it is a call

A function definition creates a function object and binds a name to it. Parentheses call that object; using its name alone refers to the function itself. This distinction lets another function accept an operation without executing it yet.

```python
def add(left, right):
    return left + right

operation = add
assert operation is add
assert operation(2, 3) == 5


def apply(operation, value):
    return operation(value)


def double(value):
    return value * 2

assert apply(double, 4) == 8
```

`apply(double, 4)` passes the function object, then invokes it inside `apply`. Writing `apply(double(4), 4)` would pass the already-computed integer eight instead; attempting to call that integer would fail. A **callable** is any object that supports a call, including functions and certain other objects. These examples concentrate on functions rather than require every callable to have function-specific attributes.

A function that accepts or returns other functions is often called a **higher-order function**. The name describes its inputs or outputs, not an additional execution mechanism. We can now return a function that has not yet done its work.

## 2.1.8.2 Build a closure from an operation that needs configuration

Suppose one operation labels messages with `"import"` and another labels them with `"export"`. Passing the prefix on every call is workable, but a configured function can make the repeated operation easier to express.

```python
def make_labeler(prefix):
    def label(message):
        return prefix + ": " + message
    return label

import_label = make_labeler("import")
export_label = make_labeler("export")
assert import_label("started") == "import: started"
assert export_label("started") == "export: started"
assert import_label("finished") == "import: finished"
```

Calling `make_labeler("import")` binds `prefix` in that outer invocation and creates `label`. Returning `label` returns the function object, not the result of calling it. When the caller later invokes `import_label`, its body still has access to that invocation's `prefix`, even though `make_labeler` has returned.

A **closure** combines a function with access to bindings from enclosing function scopes. A name such as `prefix` is a **free variable** from the inner function's perspective: it is used there but is not a parameter or local binding there. **Scope** describes where a binding is visible; Python uses the function's surrounding definition structure to resolve these enclosing names, rather than choosing them from whichever caller invokes the function.

```text
make_labeler("import") -> label A -> prefix binding: "import"
make_labeler("export") -> label B -> prefix binding: "export"

label A("started") -> "import: started"
label B("started") -> "export: started"
```

The two outer invocations establish separate bindings. Calling one configured function does not overwrite the other's prefix. There is no need to keep the entire outer function actively running, as a generator would retain a suspended execution; the returned function retains access to the bindings it needs.

A closure is not a snapshot of every reachable object. Consider configuration held in a dictionary:

```python
def make_dynamic_labeler(config):
    def label(message):
        return config["prefix"] + ": " + message
    return label

config = {"prefix": "import"}
label = make_dynamic_labeler(config)
assert label("started") == "import: started"
config["prefix"] = "reload"
assert label("started") == "reload: started"
```

The function retains access to the same configuration object, so its next call reads the updated field. If configuration must be fixed, extract and validate the required immutable values when constructing the configured function. Retaining a mutable object's reference and retaining an immutable scalar extracted from it are different policies.

**Try it:** after constructing `label`, does rebinding the caller's `config` name to a completely new dictionary make the closure follow that new object?

**Answer:** no. The enclosing function's parameter binding still refers to the original dictionary. Mutating that dictionary was visible; rebinding a separate name in the caller does not change which object the closure's parameter binding reaches.

## 2.1.8.3 Rebinding enclosing state requires an explicit declaration

A configured function can also retain changing state. A counter should start at zero, return one on its first call, and return two on its second. A separately created counter should start at one again.

```python
def make_counter():
    count = 0

    def increment():
        nonlocal count
        count += 1
        return count

    return increment

first = make_counter()
second = make_counter()
assert first() == 1
assert first() == 2
assert second() == 1
assert first() == 3
```

`count += 1` reads a number, computes a new number, and rebinds `count`. Without a declaration, assigning to a name inside a function ordinarily makes that name local to that function. The read would then refer to an uninitialized local and raise `UnboundLocalError`, rather than automatically selecting the enclosing counter.

`nonlocal count` declares that assignments refer to the nearest enclosing function binding of that name. It does not mean “use a process-wide variable”; that is a different scope decision. The enclosing binding must already exist. Multiple inner functions from one outer invocation can intentionally share and update that same binding.

By contrast, `events.append(...)` mutates the list reached through `events`; it does not rebind the name. No `nonlocal` is needed for that operation, which is why the backtracking lesson could mutate `path` and `answers` from its nested helper.

This counter has no synchronization or persistence. Its increment is an application read-modify-write sequence, and the example promises correctness only for sequential calls. A closure is a place to retain state, not an automatic lock, database record, or cross-process counter.

## 2.1.8.4 Discover the late-binding failure before writing callbacks in loops

A queue builder wants one callback per document ID. It creates three inner functions while a loop visits A, B, and C. The tempting implementation is:

```python
def make_bad_handlers():
    handlers = []
    for identifier in ["A", "B", "C"]:
        def handle():
            return identifier
        handlers.append(handle)
    return handlers

handlers = make_bad_handlers()
assert [handle() for handle in handlers] == ["C", "C", "C"]
```

There are three distinct function objects, but one enclosing invocation and one loop binding named `identifier`. The loop rebinds it from A to B to C. The handlers look up that binding when called, after the loop has ended. They do not save a fresh historical identifier merely because their definitions were executed at different iterations. This is **late binding**: lookup observes the binding's value at use time.

A factory call introduces a separate parameter binding for each callback:

```python
def make_handler(identifier):
    def handle():
        return identifier
    return handle

handlers = [make_handler(identifier) for identifier in ["A", "B", "C"]]
assert [handle() for handle in handlers] == ["A", "B", "C"]
```

Each call to `make_handler` has its own `identifier`, so the functions no longer share the loop's changing binding. This is the same mechanism used by `make_labeler`, applied to callbacks rather than message formatting.

Another common fix is `def handle(identifier=identifier): ...`. Default argument expressions are evaluated when that function definition executes, so each default retains the then-current object. That approach adds a parameter callers can override and still does not deep-copy a mutable default. Choose it deliberately; a factory often states the intended zero-argument callback contract more clearly. This behavior applies to both `def` functions and compact anonymous functions written with `lambda`.

## 2.1.8.5 Derive a decorator without using the at sign

Now return to the duplicated call-recording behavior. A **decorator** is a callable applied to a function at definition time, with the returned value becoming the new binding for the function name. A common decorator returns a wrapper function that performs extra work and then calls the original function. Decorators need not always wrap or even return functions, but our examples preserve a callable interface.

First use ordinary calls to make every reference visible:

```python
def record_start(function, events):
    def wrapper(*args, **kwargs):
        events.append("started")
        return function(*args, **kwargs)
    return wrapper


def combine(left, right=0):
    return left + right

events = []
original = combine
wrapped = record_start(combine, events)
assert events == []
assert wrapped(2, right=3) == 5
assert events == ["started"]
assert original(2, 3) == 5
assert events == ["started"]
```

`record_start` captures the original function and event list, then returns without calling `combine`. The later `wrapped` call enters the wrapper, records the start, and invokes the captured original. Calling `original` directly bypasses the wrapper because that name still reaches the original function object.

In a function definition, `*args` collects positional arguments into a tuple and `**kwargs` collects keyword arguments into a dictionary. In a call, `function(*args, **kwargs)` expands those collections back into arguments. The names are conventional; the star syntax supplies the behavior. The original function still enforces its own argument-binding rules. The wrapper must also return the original result; merely calling `function(...)` and falling off the end would replace that result with `None`.

With a one-argument decorator named `decorate`, this familiar syntax:

```text
@decorate
def operation(...):
    ...
```

has the central effect of `operation = decorate(original_function)`. This is an explanatory sketch, not executable Python. The decorated definition binds the decorator's result directly; it does not temporarily publish the undecorated function under that name in the same way a separate assignment sketch might suggest.

A wrapper can observe calls that actually go through it. It cannot retroactively change other references to the original function, nor does the at sign establish an unbypassable security boundary.

## 2.1.8.6 Separate configuration, decoration, and invocation

Our recorder needs a label as well as the event list. A **decorator factory** accepts configuration and returns a decorator. The decorator then accepts the function and returns its wrapper. Finally, the wrapper handles each call.

```text
record_calls("import", events) -> decorator
                 decorator(function) -> wrapper
                                wrapper(...) -> original(...)
```

These are three distinct moments. Validating the label belongs in the factory if invalid configuration should fail when the decorated definition runs. Recording a call belongs in the wrapper if nothing should be recorded until invocation. Definitions inside a function execute again whenever that containing function executes; “definition time” does not mean “once for the entire lifetime of every Python process.”

For the result path, the wrapper should record started, invoke the function, record returned, and return the same result object. For an ordinary exception, record failed and re-raise the same exception. A bare `raise` inside `except` propagates the current exception rather than converting it to a success value. There must be no returned event on that failure path.

We will catch `Exception`, the base class for ordinary application failures, rather than all `BaseException` subclasses. Termination-related exceptions such as `KeyboardInterrupt` and `SystemExit` are outside that handler. This distinction is an explicit recording policy, not a promise that every possible exit has a terminal event.

The final reference uses `@wraps(function)` on the wrapper. This standard helper preserves useful descriptive attributes and exposes the original through `__wrapped__`; it does not perform the argument forwarding or change execution timing. Its detailed behavior and inspection implications are the next study unit, 2.1.9.

## 2.1.8.7 Trace composition at definition time and call time

Decorator order has two stages that are easy to confuse. Expressions above a definition are evaluated from top to bottom; their resulting decorators are applied from bottom to top. Calling nested wrappers then enters the outermost one first.

```python
events = []


def layer(label):
    events.append(("configure", label))

    def decorate(function):
        events.append(("decorate", label))

        def wrapper():
            events.append(("enter", label))
            result = function()
            events.append(("leave", label))
            return result

        return wrapper

    return decorate


@layer("outer")
@layer("inner")
def operation():
    events.append(("body", "operation"))
    return 7

assert events == [("configure", "outer"), ("configure", "inner"),
                  ("decorate", "inner"), ("decorate", "outer")]
events.clear()
assert operation() == 7
assert events == [("enter", "outer"), ("enter", "inner"),
                  ("body", "operation"), ("leave", "inner"),
                  ("leave", "outer")]
```

Configuration logs first show the top-to-bottom evaluation. The inner decorator receives the original operation. The outer decorator receives the wrapper returned by the inner decorator, producing `outer(inner(original))` in functional composition terms. At call time, each wrapper waits for its inner call before appending leave, so returns unwind in reverse order.

The trace is for successful execution. These simple layers do not use `finally`; a failure would skip their leave events. If one decorator changes a result, catches a failure, or suppresses the inner call, changing order can change observable behavior. Treat composition order as part of the API rather than ornamental placement.

**Try it:** where does a validation layer belong if invalid calls must never reach a state-changing inner operation? Can another outer layer still record that attempted invalid call?

**Answer:** validation must run before the state-changing call along the actual invocation path. An outer recorder can log the attempt, call the validation wrapper, and observe its failure. That is different from placing validation outside a recorder and rejecting the call before the recorder is entered. Decide which calls each layer should see, then trace the composition.

## 2.1.8.8 Complete runnable recorder and focused checks

The implementation below makes the assumptions narrow and observable. Configuration requires a nonempty ordinary string label, an ordinary list of events, and an ordinary Python function target. Restricting the target avoids implying support for every callable object's metadata. The list is intentionally caller-owned and shared by reference. Each retained event contains a label and lifecycle state, not call arguments, results, or exception messages.

Save the reference as `closure_decorators.py` and run `python3 closure_decorators.py`. It consolidates the factory structure, forwarding, return path, exception path, and metadata helper described above.

```python
from functools import wraps
from types import FunctionType
import unittest


def record_calls(label, events):
    if type(label) is not str:
        raise TypeError("label must be a string")
    if not label:
        raise ValueError("label must not be empty")
    if type(events) is not list:
        raise TypeError("events must be a list")

    def decorate(function):
        if type(function) is not FunctionType:
            raise TypeError("target must be a Python function")

        @wraps(function)
        def wrapper(*args, **kwargs):
            events.append((label, "started"))
            try:
                result = function(*args, **kwargs)
            except Exception:
                events.append((label, "failed"))
                raise
            else:
                events.append((label, "returned"))
                return result

        return wrapper

    return decorate


class RecorderTests(unittest.TestCase):
    def test_configuration_and_decoration_do_not_invoke_target(self):
        events = []
        bodies = []

        @record_calls("import", events)
        def operation(left, /, *, right=0):
            bodies.append((left, right))
            return left + right

        self.assertEqual(events, [])
        self.assertEqual(bodies, [])
        self.assertEqual(operation(2, right=3), 5)
        self.assertEqual(bodies, [(2, 3)])
        self.assertEqual(events, [("import", "started"),
                                  ("import", "returned")])

    def test_return_identity_and_false_values_are_preserved(self):
        for value in [None, False, 0, []]:
            with self.subTest(value=value):
                events = []

                @record_calls("value", events)
                def operation():
                    return value

                self.assertIs(operation(), value)
                self.assertEqual(events[-1], ("value", "returned"))

    def test_exception_identity_and_no_success_event(self):
        events = []
        failure = ValueError("invalid input")

        @record_calls("parse", events)
        def operation():
            raise failure

        with self.assertRaises(ValueError) as caught:
            operation()
        self.assertIs(caught.exception, failure)
        self.assertEqual(events, [("parse", "started"), ("parse", "failed")])

    def test_argument_binding_error_is_a_failed_attempt(self):
        events = []

        @record_calls("required", events)
        def operation(value):
            return value

        with self.assertRaises(TypeError):
            operation()
        self.assertEqual(events, [("required", "started"),
                                  ("required", "failed")])

    def test_separate_factories_retain_separate_configuration(self):
        first_events, second_events = [], []
        first = record_calls("A", first_events)(lambda: 1)
        second = record_calls("B", second_events)(lambda: 2)
        self.assertEqual(first(), 1)
        self.assertEqual(second(), 2)
        self.assertEqual(first_events, [("A", "started"), ("A", "returned")])
        self.assertEqual(second_events, [("B", "started"), ("B", "returned")])

    def test_metadata_and_original_reference(self):
        events = []

        def operation():
            """Original description."""
            return 7

        wrapped = record_calls("operation", events)(operation)
        self.assertEqual(wrapped.__name__, "operation")
        self.assertEqual(wrapped.__doc__, "Original description.")
        self.assertIs(wrapped.__wrapped__, operation)
        self.assertEqual(operation(), 7)
        self.assertEqual(events, [])

    def test_invalid_configuration_and_target(self):
        for label, events, error in [(None, [], TypeError),
                                     ("", [], ValueError),
                                     ("A", (), TypeError)]:
            with self.subTest(label=label):
                with self.assertRaises(error):
                    record_calls(label, events)
        with self.assertRaises(TypeError):
            record_calls("A", [])(42)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports seven tests and `OK`, with environment-dependent timing. The first target uses `/` to require its left argument positionally and `*` to require its right argument by keyword. Forwarding preserves those rules: the original function validates the expanded arguments. A missing required argument is recorded as a failed attempt even though the original body never starts.

`else` belongs to the `try`: it runs after the protected call returns normally. Therefore the wrapper records returned only on that path. A failure while appending the returned event is not caught by the call's `except`; an event-sink failure can change what the caller observes. Even a plain list can fail during allocation. The normal return/exception preservation guarantees assume event recording succeeds, and the examples do not inject allocation failures.

## 2.1.8.9 Defend the lifetime and execution boundaries

Each wrapper retains its target and configured event list. Keeping wrappers in a long-lived registry can therefore keep that state reachable, and the list grows by events as calls accumulate. An in-memory event list is useful for teaching and tests, but an actual telemetry system needs retention, delivery, privacy, and failure policies. Removing arguments from these event tuples limits what this example retains; it does not make a deployment's complete logging system private or durable.

The nonlocal counter and shared event list have no cross-thread or cross-process coordination. Interleaved calls can produce interleaved lifecycle entries, and this example has no call ID to pair concurrent attempts. Choosing a closure over a class does not remove those operational requirements. A class can be clearer when state needs several named operations, inspection, lifecycle management, or explicit dependency injection.

A synchronous wrapper sees what happens during a synchronous function call. Calling a generator function returns a generator before its body executes; this recorder would mark returned before iteration fails. Calling an asynchronous function similarly creates a coroutine object representing deferred asynchronous work; this wrapper does not await it. Such uses are outside its supported contract even though those targets are Python function objects and pass the narrow type check. Supporting those protocols requires a deliberately different wrapper and tests for completion, cancellation, and cleanup.

Finally, decorated syntax changes a name's binding. References retained elsewhere, including the documented `__wrapped__` reference, can reach the underlying function. A decorator used to enforce authorization must sit within a larger design that controls entry points; syntactic wrapping alone does not establish that all access is mediated.

**Independent exercise:** change the counter factory so it returns `increment` and `reset`, both operating on one counter. Explain which functions need `nonlocal`, and whether constructing a second factory result should affect the first pair.

**Solution:** both functions rebind the enclosing `count`: increment assigns its new number and reset assigns zero, so both declare `nonlocal count`. Return the two function objects as a tuple. The pair shares one enclosing binding; a second factory call creates another binding and must remain independent. If a reset should emit events too, specify whether it is another decorated operation or an internal state action rather than quietly changing the original counter's contract.

A closure determines which state a function can still reach. A decorator determines which callable a name now reaches; tracing those references and the three execution moments makes their behavior reconstructible without relying on the at sign as magic.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: Naming and binding](https://docs.python.org/3.13/reference/executionmodel.html#naming-and-binding). Supports enclosing-function name lookup, local assignment rules, free variables, `nonlocal`, and unbound-local failures.
- Python Software Foundation, [Python 3.13 Language Reference: Function definitions](https://docs.python.org/3.13/reference/compound_stmts.html#function-definitions), with the chapter's exception-handling discussion. Supports function-object creation, definition-time decorator expressions, nested application, default-expression timing, argument forms, and the `try`/`except`/`else` control flow used here.
- Python Software Foundation, [Python 3.13 Programming FAQ: Why do lambdas defined in a loop with different values all return the same result?](https://docs.python.org/3.13/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result). Supports late binding for both ordinary nested functions and lambda functions, and the default-argument capture alternative.
- Python Software Foundation, [Python 3.13: `functools.wraps`](https://docs.python.org/3.13/library/functools.html#functools.wraps), with `update_wrapper`. Supports the metadata helper and `__wrapped__` reference used in the complete example. Full metadata treatment remains in study unit 2.1.9.

Verification performed on CPython 3.13.11: all eight independent guided examples executed successfully, and the complete recorder passed seven unit tests. Checks covered function identity, independent closure bindings, shared mutable configuration, nonlocal counter state, late binding and factory isolation, delayed wrapper invocation, argument forwarding, decorator-expression and application order, nested call order, result identity, exception identity, argument-binding failures, separate configuration, metadata, bypass through an original reference, and invalid configuration. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 41 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No allocation-failure injection, concurrency test, asynchronous or generator-aware wrapper, durable logging system, remote integration, or performance benchmark was exercised.

Verified on: 2026-12-09
