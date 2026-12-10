<a id="topic-2-1-14"></a>

# 2.1.14 Context managers

A document import opens three files. The third open fails, and the first two remain open because the code never reaches its cleanup loop. Another implementation handles that failure, but accidentally swallows an exception from the import body. Both bugs come from treating resource lifetime and failure propagation as incidental details.

A context manager gives a block of work an explicit entry and exit contract. The `with` statement drives that contract; the object decides what entering, leaving, and handling a failure mean. Correct cleanup follows from their cooperation, not from the presence of the keyword alone.

**Scope:** [study unit 2.1.14](README.md#topic-2-1-14), `with`, `__enter__`, `__exit__`, exception suppression, generator-based managers, nested cleanup, and dynamic resource groups with `ExitStack`. Prerequisites are [2.1.12 Special-method lookup](QA-2.1.12-magic-and-dunder-methods.md#topic-2-1-12), [2.1.5 Generator suspension and cleanup](QA-2.1.5-iterators-and-generators.md#topic-2-1-5), and [2.1.7 File ownership](QA-2.1.7-read-large-files-without-loading-them-fully.md#topic-2-1-7). Basic exceptions and `try/finally` are assumed; we explain the exception information the protocol receives before using it.

**Setup:** Python 3.13, standard library only; checks use CPython 3.13.11. Guided Python blocks run independently. The complete file-group manager and appendix form one runnable script. Examples use local temporary files or controlled in-memory resources. The worked helper owns every file it opens and assumes ordinary file-like context managers whose exits do not suppress exceptions. Input path collections are finite. Network lifetimes, database transaction rules, asynchronous cancellation, abrupt process termination, and concurrent use are not implemented.

## 2.1.14.1 Discover the lifetime boundary with an ordinary finally block

Opening a resource and then closing it after processing is insufficient if processing can raise. A `finally` clause expresses a stronger rule: attempt cleanup while unwinding the protected execution, whether the body finishes normally or raises.

```python
from io import StringIO

source = StringIO("cover\nbody\n")
failure = ValueError("invalid document")
try:
    try:
        assert source.readline() == "cover\n"
        raise failure
    finally:
        source.close()
except ValueError as caught:
    assert caught is failure
assert source.closed
```

`StringIO` is an in-memory text stream, so this experiment needs no external file. The inner try reads one line and raises. The finally closes the stream, then the original exception reaches the outer handler. The handler receives the same exception object.

A file's existing context-manager support packages that familiar pattern. Instead of repeating the finally block, use `with open(...) as source:` and keep the file's entire owned use inside the block. The earlier large-file lesson used that behavior; here we will build and examine the protocol behind it.

Closing is an attempted operation too. If closing itself raises, the outward failure can change. A useful lifetime contract must state both the intended cleanup and what happens when cleanup fails, rather than promise that nothing can ever go wrong after entry.

## 2.1.14.2 Separate the manager from the value bound by as

A **context manager** supplies the special methods `__enter__` and `__exit__`. Entry prepares the managed context and returns the value made available through the optional `as` target. That value need not be the manager itself.

```python
class TracedContext:
    def __init__(self, events, resource):
        self.events = events
        self.resource = resource

    def __enter__(self):
        self.events.append("enter")
        return self.resource

    def __exit__(self, exc_type, exc_value, traceback):
        self.events.append(("exit", exc_type))
        return False

events = []
resource = object()
manager = TracedContext(events, resource)
with manager as acquired:
    assert acquired is resource
    assert acquired is not manager
    events.append("body")
assert events == ["enter", "body", ("exit", None)]

failure = ValueError("body failed")
try:
    with TracedContext(events, resource):
        raise failure
except ValueError as caught:
    assert caught is failure
assert events[-2:] == ["enter", ("exit", ValueError)]
```

The manager stores its dependencies during construction. `with` calls entry, assigns the returned resource to acquired, runs the body, then invokes exit. On success, exit receives three None values. On an exception, it receives the exception class, the exception object, and a **traceback**, the object describing the execution frames through which that exception was raised.

The trace records the class only to keep the example compact. A real exit implementation can inspect the exception object or traceback, but should avoid retaining them unnecessarily because they can keep referenced execution state alive.

```text
manager expression -> __enter__ -> as assignment -> body
                          |                          |
                          | succeeds                 v
                          +----------------------> __exit__
```

This is a control-flow picture, not literal source expansion. As the special-method lesson explained, the protocol is driven through the manager's type rather than arbitrary instance monkey-patches. Calling `manager.__exit__(...)` manually is not a replacement for making the block use the protocol correctly.

## 2.1.14.3 Identify the exact point where exit becomes owed

If entry returns successfully, `with` calls exit when leaving that managed execution. This includes errors while assigning the `as` target, before the first body statement runs.

```python
class OneItem:
    def __init__(self, events):
        self.events = events

    def __enter__(self):
        self.events.append("entered")
        return (1,)

    def __exit__(self, exc_type, exc_value, traceback):
        self.events.append(exc_type)
        return False

events = []
try:
    with OneItem(events) as (left, right):
        raise AssertionError("body should not start")
except ValueError:
    pass
assert events == ["entered", ValueError]
```

Unpacking one item into two targets fails, but entry already succeeded, so exit receives that failure. A cleanup scheme protecting only the body and forgetting target assignment would miss part of the protocol.

Conversely, if `__enter__` raises, that manager's `__exit__` is not automatically called. If entry acquires one resource and then fails while acquiring another, it must clean up its own partial state. Moving all cleanup into exit without addressing entry failure leaks precisely the resources created before the failure.

A resource-free diagnostic makes the failed-entry boundary observable. The manager below records its entry attempt but raises before it can return an entered value.

```python
class FailedEntry:
    def __init__(self, events):
        self.events = events

    def __enter__(self):
        self.events.append("entry attempted")
        raise OSError("acquisition failed")

    def __exit__(self, exc_type, exc_value, traceback):
        self.events.append("exit called")
        return False

events = []
try:
    with FailedEntry(events):
        raise AssertionError("body should not start")
except OSError:
    pass
assert events == ["entry attempted"]
```

Neither the body nor exit runs. A manager that had actually acquired something before this failure would need its own protecting cleanup inside entry; the later ExitStack design will protect earlier, successfully entered resources separately.

The same distinction applies to a context expression that fails before returning a manager: no successful entry took place. For example, an unsuccessful `open` has not produced an open file for the caller to close; its own implementation is responsible for its failed acquisition.

Normal control-flow exits also matter. `return`, `break`, and `continue` leave the managed block through its exit method. They are not exceptions, so exit receives three None values. Its return value does not replace a pending function return or cancel a break. Cleanup code that raises can still interrupt those paths.

**Try it:** `with manager as value:` finishes, then code accesses value afterward. Has the name disappeared? Does its continued existence prove the resource is usable?

**Answer:** the name can remain bound after the block. Resource validity is a separate state: a file object can still exist while closed. References are not permission to extend an owned lifetime.

## 2.1.14.4 Treat suppression as an explicit failure policy

When a body exception reaches `__exit__`, a false return value such as False or None allows it to propagate. A truthy return tells `with` that the exception was handled, so execution continues after the block. That is **exception suppression**.

Cleanup alone usually should not suppress. Returning true unconditionally can turn a failed import into apparently successful control flow. Narrow suppression is appropriate only when that exact failure is an accepted outcome.

```python
from contextlib import suppress

events = []
with suppress(FileNotFoundError):
    events.append("optional input absent")
    raise FileNotFoundError("optional input")
events.append("continued")
assert events == ["optional input absent", "continued"]

try:
    with suppress(FileNotFoundError):
        raise ValueError("malformed existing input")
except ValueError:
    pass
else:
    raise AssertionError("unrelated failure was suppressed")
```

The first block explicitly accepts a missing optional input. The second failure is not absence, so it propagates. This is policy implemented by a particular manager; the with statement does not generally consider every exception recoverable.

Suppression also does not resume execution at the failed body statement. It exits the block and continues afterward. If setup failed before assigning some later local variable, suppression does not invent that variable's value.

If exit raises a new exception while handling a body failure, the new failure normally propagates with the previous one available through exception chaining. **Chaining** preserves a relationship between failures for diagnostics; it does not make them both the primary outward exception. Avoid blanket suppression of cleanup errors and avoid claims that cleanup always preserves the original outward failure.

## 2.1.14.5 Build a manager from a generator with one yield

Many resource lifetimes have the same shape: acquire, lend the resource to a block, and release it afterward. `contextlib.contextmanager` turns a generator function expressing that shape into a context-manager factory.

```python
from contextlib import contextmanager
from io import StringIO


@contextmanager
def text_resource(events):
    source = StringIO("cover\n")
    events.append("opened")
    try:
        yield source
    finally:
        source.close()
        events.append("closed")

events = []
with text_resource(events) as source:
    assert source.readline() == "cover\n"
    assert events == ["opened"]
assert source.closed
assert events == ["opened", "closed"]
```

Calling text_resource returns a manager without running the generator body. Entry advances the generator until its yield, and the yielded stream becomes the as value. At normal block exit, the manager resumes the generator; the finally closes the stream. A body exception is instead raised back into the generator at its suspended yield, so the same finally runs during that unwind.

The generator must yield exactly once for an ordinary managed use. Returning before any yield does not mean “skip the caller's block”; it is an invalid context-manager execution. Yielding a second value is invalid too: the caller's block is one lifetime, not an iteration requesting several resources.

If the generator catches the body exception merely to record it, it must re-raise unless suppression is intended. Catching, logging, and falling off the end tells the contextmanager machinery the exception has been handled. Also keep acquisition and the protecting try adjacent: any failure after acquiring a resource but before reaching protected cleanup remains your responsibility.

One manager object produced by this decorator is single-use. Repeatedly call the factory for fresh managers; do not assume the already-used generator can rewind. A class-based manager may define a different reuse policy, which must be documented separately.

## 2.1.14.6 Register cleanup as each acquisition succeeds

Two statically known managers can be nested, or written in one multi-item with statement. They enter left to right and exit in reverse order. This is **last-in, first-out** cleanup: the resource acquired last is released first, matching nested dependencies.

A variable number of resources needs the same principle without hard-coding a different nesting depth. `ExitStack` keeps a stack of registered exits. After each manager successfully enters, `enter_context` registers that manager's exit and returns its entered value.

```python
from contextlib import contextmanager, ExitStack


@contextmanager
def tracked(name, events):
    events.append(("enter", name))
    try:
        yield name
    finally:
        events.append(("exit", name))

events = []
with ExitStack() as stack:
    resources = []
    for name in ["A", "B"]:
        resources.append(stack.enter_context(tracked(name, events)))
    assert resources == ["A", "B"]
    events.append(("body", "A+B"))
assert events == [("enter", "A"), ("enter", "B"), ("body", "A+B"),
                  ("exit", "B"), ("exit", "A")]
```

After A enters, its exit is registered before acquisition of B begins. After B enters, its exit sits above A's. Leaving the stack calls B, then A. If acquiring C raises, B and A are already registered and are unwound even though the caller's main body has not started.

```text
acquire A -> register exit A
acquire B -> register exit B
acquire C -> failure

unwind: exit B -> exit A -> propagate failure
```

This protects the successful prefix. It does not automatically register an exit for a manager whose own entry failed. That manager still owns its partial-entry cleanup. Nor does creating an ExitStack and later abandoning it guarantee cleanup: use its managed lifetime or explicitly close it. Its callbacks are not automatically run just because the stack object is garbage-collected.

`stack.callback(resource.close)` registers a plain cleanup function for an object that lacks a context-manager protocol. Such callbacks do not receive exception details and cannot suppress an exception by returning true. `enter_context` registers full exit methods, which retain their own suppression behavior. Use the API matching the ownership and error contract rather than interchange them casually.

## 2.1.14.7 Complete file-group manager

The helper below opens a finite iterable of paths as UTF-8 text and lends a tuple of streams to one block. A single path must be placed in a collection so its characters are not mistaken for paths. Every successful open is immediately entered and registered in the stack. The helper yields only after the complete set is acquired.

```python
from contextlib import contextmanager, ExitStack
from os import PathLike


@contextmanager
def opened_texts(paths, *, opener=open):
    if isinstance(paths, (str, bytes, PathLike)):
        raise TypeError("supply an iterable of paths, not one path")
    with ExitStack() as stack:
        streams = []
        for path in paths:
            stream = stack.enter_context(
                opener(path, "r", encoding="utf-8", errors="strict")
            )
            streams.append(stream)
        yield tuple(streams)
```

This is the complete implementation. Save it as `managed_texts.py`, append the tests later on this page, and run `python3 managed_texts.py`. It requires only the standard library.

For paths A, B, C, failure while opening C exits the stack before the yield, closing B and A. If all opens succeed, the tuple reaches the caller. A later processing error is raised back into the helper at yield and unwinds the same stack. Nothing catches and converts that error into success.

The injected opener is for controlled testing or compatible local policies. It must return ordinary file-like managers with non-suppressing exits. A custom exit that suppresses an acquisition error could change this flow and prevent the expected yield; the helper does not promise the same semantics for arbitrary context managers masquerading as files.

Validation and opening happen during entry, not when opened_texts is initially called. That is the generator timing rule from 2.1.5. Each helper call creates a fresh generator manager and a fresh ExitStack. Streams remain usable inside the block and are closed afterward even if callers retain references to them.

The helper opens all requested files simultaneously and retains their references plus one cleanup entry per file. Its resource and bookkeeping requirements grow with file count; it is not a bounded-open-file solution for millions of paths. Process files sequentially or choose bounded groups when that is the required limit. Individual file contents are not loaded by this helper; downstream reading still needs the bounds developed in 2.1.7.

## 2.1.14.8 Distinguish cleanup from rollback, reuse, and asynchronous waiting

Closing a file releases its owned handle; it does not undo bytes already written. Releasing a lock does not roll back shared-state changes. A database context manager may commit or roll back according to its library's transaction contract, but those guarantees come from that manager and database, not from with syntax. Define the external effect before claiming it is reversible.

Cleanup also runs as ordinary code. It can fail, block, or itself acquire other resources. ExitStack continues unwinding registered exits when one raises, with outer exits seeing the updated exception state. That attempts the remaining cleanup; it cannot force an unsuccessful closer to release its resource. The final tests exercise a closer that closes first and then raises, so they must not be presented as proof that every failing close succeeds.

| Tool | Useful ownership pattern | Key qualification |
| --- | --- | --- |
| Existing `with resource` support | Resource defines its own exit policy | Read that policy; do not assume suppression or rollback |
| `closing(resource)` | Owner must call a plain `close()` method | Does not infer asynchronous cleanup |
| `nullcontext(resource)` | Optional managed branch lends an already-borrowed resource | No closing added by this manager |
| `contextmanager` | One acquire/yield/release lifetime | One yielded value and a fresh manager per use |
| `ExitStack` | Dynamic group of managed lifetimes or cleanup callbacks | Register ownership promptly; unwind explicitly |

A **reusable** manager can be used in separate with statements more than once. A **reentrant** manager additionally supports nested entry of the same object while it is already active. Neither property follows merely from having enter and exit methods. Our generator-based helper objects are single-use; fresh factory calls are independent. Reuse rules matter especially for locks, temporary process settings, and objects carrying one current resource reference.

For asynchronous resources, `async with` awaits `__aenter__` and `__aexit__`; `asynccontextmanager` and `AsyncExitStack` provide related tools. An asynchronous wait lets execution suspend while awaiting completion rather than treating cleanup as a synchronous call. Cancellation and failures during awaited cleanup still require a library-specific policy; this synchronous example does not establish that policy or make blocking file I/O asynchronous.

Finally, ordinary stack unwinding is not a crash-recovery system. Abrupt process termination or machine failure can prevent Python cleanup code from running. Durable external effects need their own recovery design. Do not depend on `__del__` or garbage-collection timing as the owner of a resource-release deadline.

**Independent exercise:** the importer sometimes receives a caller-owned stream instead of a path. Should it unconditionally wrap that stream in closing merely because it reads from it?

**Solution:** no. Reading and owning are different contracts. If the caller lends a stream and expects to continue using it, leave closing to the caller; a no-op manager such as nullcontext can unify optional managed syntax without acquiring ownership. If the API explicitly transfers ownership, document that and test closure on both success and failure. Merely accepting an object with a close method does not settle the decision.

A context manager makes a lifetime and its exit policy visible around a block. Register ownership when acquisition succeeds, distinguish cleanup from recovery, and propagate failures deliberately; those decisions make the convenience of with trustworthy.

## 2.1.14.9 Appendix: lifecycle verification

Append these checks after opened_texts. `FakeText` is an in-memory controlled resource that records entry and exit order and closes itself before optionally raising an injected cleanup failure. Separate tests read actual temporary files. No external service or real interruption signal is used.

```python
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class FakeText(StringIO):
    def __init__(self, name, events, exit_error=None):
        super().__init__(name + "\n")
        self.name_for_test = name
        self.events = events
        self.exit_error = exit_error

    def __enter__(self):
        self.events.append(("enter", self.name_for_test))
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.events.append(("exit", self.name_for_test, exc_type))
        self.close()
        if self.exit_error is not None:
            raise self.exit_error
        return False


def fake_opener(events, resources, *, fail_path=None, exit_errors=None):
    def acquire(path, mode, *, encoding, errors):
        assert (mode, encoding, errors) == ("r", "utf-8", "strict")
        events.append(("open", path))
        if path == fail_path:
            raise OSError("open failed")
        error = (exit_errors or {}).get(path)
        resource = FakeText(path, events, error)
        resources.append(resource)
        return resource
    return acquire


class ContextTests(unittest.TestCase):
    def test_real_files_are_usable_inside_and_closed_after(self):
        with TemporaryDirectory() as directory:
            paths = [Path(directory) / "a.txt", Path(directory) / "b.txt"]
            paths[0].write_text("cover\n", encoding="utf-8")
            paths[1].write_text("body\n", encoding="utf-8")
            with opened_texts(paths) as streams:
                self.assertEqual(tuple(stream.readline() for stream in streams),
                                 ("cover\n", "body\n"))
                self.assertTrue(all(not stream.closed for stream in streams))
            self.assertTrue(all(stream.closed for stream in streams))
            with self.assertRaises(ValueError):
                streams[0].readline()

    def test_reverse_cleanup_order_after_success(self):
        events, resources = [], []
        with opened_texts(["A", "B"], opener=fake_opener(events, resources)):
            events.append(("body",))
        self.assertEqual(events, [("open", "A"), ("enter", "A"),
                                  ("open", "B"), ("enter", "B"), ("body",),
                                  ("exit", "B", None), ("exit", "A", None)])
        self.assertTrue(all(item.closed for item in resources))

    def test_body_failure_propagates_after_cleanup(self):
        events, resources = [], []
        failure = ValueError("invalid input")
        with self.assertRaises(ValueError) as caught:
            with opened_texts(["A", "B"], opener=fake_opener(events, resources)):
                raise failure
        self.assertIs(caught.exception, failure)
        self.assertEqual(events[-2:], [("exit", "B", ValueError),
                                      ("exit", "A", ValueError)])
        self.assertTrue(all(item.closed for item in resources))

    def test_later_open_failure_closes_successful_prefix(self):
        events, resources = [], []
        acquire = fake_opener(events, resources, fail_path="C")
        entered = []
        with self.assertRaises(OSError):
            with opened_texts(["A", "B", "C"], opener=acquire):
                entered.append("body")
        self.assertEqual(entered, [])
        self.assertEqual(events[-3:], [("open", "C"), ("exit", "B", OSError),
                                      ("exit", "A", OSError)])
        self.assertTrue(all(item.closed for item in resources))

    def test_path_iterator_failure_also_closes_prefix(self):
        events, resources = [], []

        def paths():
            yield "A"
            raise ValueError("path enumeration failed")

        with self.assertRaisesRegex(ValueError, "path enumeration failed"):
            with opened_texts(paths(), opener=fake_opener(events, resources)):
                self.fail("body must not start")
        self.assertTrue(resources[0].closed)
        self.assertEqual(events[-1], ("exit", "A", ValueError))

    def test_return_break_and_baseexception_unwind(self):
        events, resources = [], []
        acquire = fake_opener(events, resources)

        def first_line():
            with opened_texts(["A"], opener=acquire) as streams:
                return streams[0].readline()

        self.assertEqual(first_line(), "A\n")
        for _ in range(1):
            with opened_texts(["B"], opener=acquire):
                break
        with self.assertRaises(KeyboardInterrupt):
            with opened_texts(["C"], opener=acquire):
                raise KeyboardInterrupt()
        self.assertTrue(all(item.closed for item in resources))
        self.assertEqual(events[-1], ("exit", "C", KeyboardInterrupt))

    def test_cleanup_failure_still_unwinds_earlier_manager(self):
        events, resources = [], []
        cleanup_error = RuntimeError("close failed after release")
        body_error = ValueError("body failed")
        acquire = fake_opener(events, resources, exit_errors={"B": cleanup_error})
        with self.assertRaises(RuntimeError) as caught:
            with opened_texts(["A", "B"], opener=acquire):
                raise body_error
        self.assertIs(caught.exception, cleanup_error)
        self.assertIs(caught.exception.__context__, body_error)
        self.assertEqual(events[-2:], [("exit", "B", ValueError),
                                      ("exit", "A", RuntimeError)])
        self.assertTrue(all(item.closed for item in resources))

    def test_empty_input_single_path_rejection_and_fresh_factories(self):
        events, resources = [], []
        acquire = fake_opener(events, resources)
        with opened_texts([], opener=acquire) as streams:
            self.assertEqual(streams, ())
        manager = opened_texts("A", opener=acquire)
        self.assertEqual(events, [])
        with self.assertRaises(TypeError):
            with manager:
                self.fail("single path was not rejected")
        for _ in range(2):
            with opened_texts(["A"], opener=acquire):
                pass
        self.assertEqual(len(resources), 2)
        self.assertTrue(all(item.closed for item in resources))


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`, with environment-dependent timing. These checks establish normal unwinding and the injected failure paths. They do not prove crash recovery, successful release after an arbitrary closer fails, or protection against every file-descriptor limit.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: The with statement](https://docs.python.org/3.13/reference/compound_stmts.html#the-with-statement), with the chapter's finally semantics. Supports entry/target/body/exit ordering, cleanup after target-assignment failure, exception information, suppression, nonexception control-flow exits, nested managers, and failure chaining.
- Python Software Foundation, [Python 3.13 Data Model: With Statement Context Managers](https://docs.python.org/3.13/reference/datamodel.html#with-statement-context-managers), with asynchronous context-manager protocols. Supports the special-method contract and the distinction between manager objects and entered values; asynchronous behavior is explained but not implemented here.
- Python Software Foundation, [Python 3.13: contextlib](https://docs.python.org/3.13/library/contextlib.html), especially contextmanager, ExitStack, closing, nullcontext, and reusable/reentrant-manager discussions. Supports one-yield lifetimes, exception reinjection and suppression, dynamic cleanup registration, reverse unwinding, callback limitations, stack ownership, and manager reuse qualifications. The file-group helper's non-suppressing opener contract is an explicit application assumption.

Verification performed on CPython 3.13.11: all seven independent guided Python examples executed successfully, and the complete file-group manager plus appendix passed eight unit tests. Checks covered finally cleanup, entered-value identity, success/failure exit information, cleanup after target-assignment failure, absence of automatic exit after failed entry, narrow suppression, generator-managed cleanup, reverse exit order, actual temporary-file reads, successful-prefix cleanup after acquisition or path-enumeration failure, return/break unwinding, a simulated KeyboardInterrupt, continued unwinding after an injected cleanup error, exception identity/chaining, empty input, entry-time validation, and fresh manager factories. All three source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 47 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No real interruption signal, arbitrary failed-close release guarantee, allocation-failure injection, crash recovery, database rollback, asynchronous cancellation, concurrent use, file-descriptor stress workload, or performance benchmark was tested.

Verified on: 2026-12-10
