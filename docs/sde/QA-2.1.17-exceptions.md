<a id="topic-2-1-17"></a>

# 2.1.17 Exceptions

A worker reads a document revision from a small file. When the file is missing, it should report absence. When reading is denied, it should report an access or availability failure. When the file contains invalid text, it should report invalid input. A broad handler that returns None for every failure makes those situations indistinguishable—and can hide a programming bug as well.

An exception is a structured failure signal with a type, a value, and an execution history. Good exception handling preserves the distinctions a caller can act on while keeping cleanup and diagnostics reliable. Catching something is not the same as recovering from it.

**Scope:** [study unit 2.1.17](README.md#topic-2-1-17), propagation, exception hierarchy, narrow handlers, `try`/`except`/`else`/`finally`, re-raising and chaining, domain errors, notes, and exception groups. Prerequisites are functions, basic file reading, [2.1.14 Cleanup and suppression](QA-2.1.14-context-managers.md#topic-2-1-14), and [2.1.16 Validation boundaries](QA-2.1.16-pydantic.md#topic-2-1-16). The examples develop error design without repeating the complete context-manager or Pydantic implementations.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11. Guided Python blocks run independently. The final revision-file loader and appendix form one runnable script. Inputs are ordinary local files that remain unchanged during reading, or controlled binary file-like objects. File-error tests use injected exceptions instead of relying on machine-specific permission settings. Exception groups are constructed directly; no concurrent execution is implemented. Backend scenarios are hypothetical.

## 2.1.17.1 Trace failure across calls before choosing a handler

Python can reject source code during parsing with a syntax error, or raise exceptions while executing syntactically valid code. A syntax error in a module prevents that invalid module from running normally; a try block inside source that cannot be parsed does not get a chance to catch its own parsing failure.

For execution-time failures, follow a small call chain. The input `"oops"` cannot be converted to an integer:

```python
events = []


def parse(text):
    events.append("parse entered")
    return int(text)


def process(text):
    events.append("process entered")
    revision = parse(text)
    events.append("processing revision")
    return revision

try:
    process("oops")
except ValueError as error:
    events.append("outer handler")
    assert isinstance(error, ValueError)
assert events == ["process entered", "parse entered", "outer handler"]
```

The integer conversion raises ValueError. Parse has no matching handler, so its normal return path is abandoned. Process does not resume after the failed call; its processing marker is never appended. The exception propagates to the surrounding handler, which handles that failure and allows execution to continue after the try statement.

This movement through active calls is **stack unwinding**. A **frame** records one executing call's state, and a **traceback** describes the relevant frames and locations associated with a raised exception. A traceback is diagnostic information, not a mechanism that reruns those calls.

```text
outer try -> process -> parse -> integer conversion
    ^                               |
    |                               v
    +---------- ValueError propagates

processing-after-parse does not run
```

Earlier side effects remain. Both entry markers were already appended; raising did not undo them. Likewise, an exception after an external write does not prove that write failed to happen. Recovery, rollback, and retry safety need their own contracts.

## 2.1.17.2 Match types and inheritance, not message text

`except SomeError` matches that exception class and its subclasses. For one propagated failure, Python selects the first matching handler in the relevant try statement. Put more specific handlers before broader ones when their policies differ.

```text
partial hierarchy

BaseException
+-- Exception
|   +-- ValueError
|   +-- OSError
|       +-- FileNotFoundError
|       +-- PermissionError
+-- KeyboardInterrupt
+-- SystemExit
+-- GeneratorExit
```

The same FileNotFoundError matches both a FileNotFoundError handler and an OSError handler. If the broad OSError clause comes first, the narrower missing-file policy is unreachable for that error. The final loader will separate them deliberately.

Ordinary application exceptions generally derive from Exception. KeyboardInterrupt, SystemExit, and GeneratorExit instead derive through BaseException outside that ordinary branch. A bare except catches those too. Broadly swallowing them can interfere with interruption, process exit, or generator shutdown. `except Exception` preserves that distinction, but still catches many failures the application cannot reasonably recover from; it is not a universal “safe errors only” filter.

Match structured types rather than parsing `str(error)` for words such as missing or timeout. Messages can vary by platform, version, and context. Even a type is not sufficient to decide retryability: a PermissionError is usually not fixed by repeating the same read immediately. The retry policy from [2.1.10](QA-2.1.10-timing-retry-and-caching-decorators.md#topic-2-1-10) remains a separate decision.

A tuple of classes in an except clause permits several equivalent failure categories to share a policy. It does not mean every member should always be collapsed into one public error; preserve distinctions callers actually need.

## 2.1.17.3 Keep the protected operation narrow

Suppose a lookup legitimately reports absence with KeyError, but later processing can also raise KeyError because of a bug or missing internal field. Catching both in one large try can turn broken processing into a false not-found result.

```python
def lookup_then_process(lookup, process):
    try:
        record = lookup()
    except KeyError:
        return "not found"
    else:
        return process(record)

assert lookup_then_process(lambda: {"A": 1}["missing"], str) == "not found"


def broken_processing(record):
    return record["required_internal_field"]

try:
    lookup_then_process(lambda: {}, broken_processing)
except KeyError:
    pass
else:
    raise AssertionError("processing defect was mislabeled as absence")
```

The try protects only lookup. Its else runs when the protected suite finishes normally and is outside the matching except handlers' protected region. Consequently the KeyError from broken_processing escapes instead of becoming not found.

Use else when it makes that boundary clearer; it is not obligatory decoration for every try statement. An exception raised inside a handler also propagates outward unless handled by another surrounding try. It is not sent backward through sibling handlers in the original statement.

Returning a default value is appropriate only when the contract gives that value a clear meaning. In the reader protocol from [2.1.15](QA-2.1.15-typing-and-protocol.md#topic-2-1-15), None meant ordinary absence, not database outage or malformed response. Catching every exception and returning None would silently change that interface's failure semantics.

**Try it:** move `process(record)` into the protected try above. What does the broad KeyError handler now incorrectly classify?

**Answer:** a missing field inside processing would become not found even though lookup succeeded. The location of a handler's protected region can matter as much as its exception class.

## 2.1.17.4 Preserve identity and causality when crossing abstraction boundaries

A handler can recover, deliberately suppress, re-raise, or translate. **Translation** raises an application-facing exception for a lower-level failure. The new type tells a caller which abstraction failed; explicit chaining preserves the underlying cause.

```python
class InvalidRevision(Exception):
    pass

original = ValueError("low-level conversion detail")
try:
    try:
        raise original
    except ValueError as error:
        raise InvalidRevision("revision could not be interpreted") from error
except InvalidRevision as translated:
    assert translated.__cause__ is original
    assert translated.__context__ is original
    assert str(translated) == "revision could not be interpreted"
```

`raise NewError(...) from error` sets an explicit `__cause__`. Raising another exception while handling one also establishes implicit `__context__`. Default traceback formatting uses those links to show the failure story rather than display an unrelated new error with no explanation.

Use bare `raise` when the current exception should simply continue. It re-raises the active exception; `raise error` is another explicit raise and can add a raise location to its traceback. Do not create a fresh same-type error just to repeat its message: that discards useful identity and diagnostic information unless done as a deliberate translation.

`raise PublicError(...) from None` suppresses the previous context in the default traceback display. It does not erase the original context object or sanitize every captured frame. Choose public error representations separately from internal diagnostics. A short top-level message can coexist with a chained cause containing a path, input, or credentials that should not be returned to an external caller.

Exception messages should explain the failed contract, while classes and optional attributes support machine-readable decisions. Our loader uses fixed messages and classes rather than including raw file contents. Its internal causes remain available to an appropriately controlled diagnostic boundary.

## 2.1.17.5 Cleanup is not recovery, and finally can hide failures

A finally block runs while leaving the protected execution through normal completion, an exception, or ordinary control flow such as return. Use it for necessary cleanup, or prefer an existing context manager when that expresses ownership directly.

A return from finally can discard a pending exception. This intentionally incorrect function demonstrates the danger on the stated runtime:

```python
def broken_success():
    try:
        raise ValueError("processing failed")
    finally:
        return "success"

assert broken_success() == "success"
```

The function's caller sees success even though processing failed. Do not copy this pattern into a resource wrapper. A cleanup exception can similarly become the outward failure while retaining the earlier failure as context. The context-manager lesson tests that path in detail; cleanup is attempted code, not an infallible operation.

An assertion is also not a durable boundary check. Python can omit assert statements under optimization, so validate external input with explicit conditionals and raises. Assertions in this lesson are test checks run without optimization, not application requirements that silently disappear under a different invocation.

If catching an exception only to record diagnostics, re-raise unless you have actually handled the failure. Logging at every layer can duplicate the same chain and disclose more data than intended. Prefer a clear diagnostic owner with enough context to investigate the full cause.

## 2.1.17.6 Build an explicit revision-input policy

The revision file is small UTF-8 text containing ASCII decimal digits, with optional surrounding whitespace. Leading zeroes are accepted and normalize to the same integer. Signs, decimal points, underscores, and non-ASCII numeral characters are rejected. The permitted value range is one through 1,000,000, and the complete file may contain at most 128 bytes. These are illustrative application policies.

Separate malformed bytes from a decoded value that violates that policy:

```python
class InvalidRevision(Exception):
    pass


def parse_revision(raw):
    if len(raw) > 128:
        raise InvalidRevision("revision input exceeds byte limit")
    try:
        text = raw.decode("utf-8").strip()
    except UnicodeDecodeError as error:
        raise InvalidRevision("revision input is not valid UTF-8") from error
    if not text or any(character not in "0123456789" for character in text):
        raise InvalidRevision("revision must contain ASCII decimal digits")
    revision = int(text)
    if not 1 <= revision <= 1_000_000:
        raise InvalidRevision("revision is outside the permitted range")
    return revision

assert parse_revision(b" 0002\n") == 2
try:
    parse_revision(b"\xff")
except InvalidRevision as error:
    assert isinstance(error.__cause__, UnicodeDecodeError)
else:
    raise AssertionError("invalid encoding was accepted")
```

First the byte limit protects this decoding/conversion path. Decoding failure has a lower-level cause to preserve. Once text exists, a character-policy failure is a new domain rejection, not necessarily a wrapper around another exception. Only after confirming ASCII digits do we convert to an integer and check its allowed range.

The input cap also bounds the number of digits reaching this conversion in the example. The original unconstrained `int(text)` demonstration was useful for propagation, but did not by itself define this stricter file format. Parsing and domain acceptance are separate decisions.

The loader must now distinguish opening failure from reading failure. A missing path during opening is a missing revision file. An error after opening, including an OSError while reading or closing, is an unavailable-input failure. The I/O handlers will protect only those operations; parsing will happen after the owned file has closed.

## 2.1.17.7 Complete loader with a domain error hierarchy

A **domain exception** describes failure in the application's vocabulary. RevisionError is the common application base. A caller can handle all revision-load failures through that base, or distinguish missing, unavailable, and invalid cases. A programming error such as passing an inappropriate path object can remain a TypeError rather than be disguised as invalid file content.

Save this reference as `revision_errors.py`, append the tests later on this page, and run `python3 revision_errors.py`.

```python
MAX_FILE_BYTES = 128
MAX_REVISION = 1_000_000


class RevisionError(Exception):
    pass


class RevisionMissing(RevisionError):
    pass


class RevisionUnavailable(RevisionError):
    pass


class InvalidRevision(RevisionError):
    pass


def parse_revision(raw):
    if len(raw) > MAX_FILE_BYTES:
        raise InvalidRevision("revision input exceeds byte limit")
    try:
        text = raw.decode("utf-8").strip()
    except UnicodeDecodeError as error:
        raise InvalidRevision("revision input is not valid UTF-8") from error
    if not text or any(character not in "0123456789" for character in text):
        raise InvalidRevision("revision must contain ASCII decimal digits")
    revision = int(text)
    if not 1 <= revision <= MAX_REVISION:
        raise InvalidRevision("revision is outside the permitted range")
    return revision


def load_revision(path, *, opener=open):
    try:
        source = opener(path, "rb")
    except FileNotFoundError as error:
        raise RevisionMissing("revision input was not found") from error
    except OSError as error:
        raise RevisionUnavailable("revision input could not be opened") from error

    try:
        with source:
            raw = source.read(MAX_FILE_BYTES + 1)
    except OSError as error:
        raise RevisionUnavailable("revision input could not be read or closed") from error

    return parse_revision(raw)
```

For a file containing `2\n`, opening succeeds, the read obtains at most 129 bytes, with closes the file, and parsing returns two. Reading the extra byte makes a file exceeding the 128-byte contract observable without loading its entire contents. The injected opener must return an ordinary blocking binary file-like manager with non-suppressing exit behavior.

A FileNotFoundError from opening becomes RevisionMissing with its cause attached. PermissionError is an OSError and becomes RevisionUnavailable. A decode or grammar failure becomes InvalidRevision after cleanup, without falling inside the I/O handlers. A TypeError from a broken opener or invalid call remains visible to the caller because no catch-all clause intercepts it.

These classes classify the local failure; they do not decide whether to retry, skip work, or reject a request. The policy owner must consider whether the input is optional, whether access can change, and whether repeated external effects are safe. If callers prefer an ordinary result for expected absence, build that policy above this loader by handling RevisionMissing specifically, not every RevisionError.

The code owns no transaction and performs no external write. A failure does not establish that earlier unrelated operations were undone. Its bounded read controls this local input buffer, not arbitrary downstream payload retention or process-wide memory. No throughput or exception-cost benchmark is claimed.

## 2.1.17.8 Add diagnostics without changing the error category

Python 3.11 added exception notes. `add_note` appends a string for diagnostic display without changing the exception's class or replacing it with another object.

```python
failure = ValueError("invalid revision")
failure.add_note("operation=load_revision; phase=validation")
try:
    raise failure
except ValueError as caught:
    assert caught is failure
    assert caught.__notes__ == ["operation=load_revision; phase=validation"]
```

Notes can preserve a useful operation or phase when a layer lacks enough context to recover. They are still text that diagnostic tools may display, so avoid treating notes as a place to store arbitrary request bodies. Chained exceptions, notes, and tracebacks have different purposes: causality, contextual explanation, and execution locations.

Retaining exception objects can retain traceback frames and objects reachable through those frames. An application accumulating every failure object indefinitely may therefore retain far more than its short messages suggest. Store a deliberate bounded diagnostic representation when a long-lived collection does not need live tracebacks. Also, the name bound by `except ... as error` is cleared when that handler finishes; do not rely on that binding remaining available afterward.

## 2.1.17.9 Handle several failures without flattening them into one

One sequential call normally propagates one active exception at a time. Batch and concurrent APIs may need to report several independent failures. Python 3.11 introduced ExceptionGroup and `except*` for that purpose. An exception group contains exception objects; catching one does not mean the group is simply a message containing a list.

```python
handled = []
remaining_types = []
group = ExceptionGroup("batch rejected", [ValueError("A"), TypeError("B")])
try:
    try:
        raise group
    except* ValueError as selected:
        handled.extend(type(item) for item in selected.exceptions)
except ExceptionGroup as remaining:
    remaining_types.extend(type(item) for item in remaining.exceptions)

assert handled == [ValueError]
assert remaining_types == [TypeError]
```

The group initially contains two failures. The starred handler receives the matching ValueError subgroup and handles it. The unmatched TypeError remains grouped and propagates to the outer handler. The original group is not modified into a success value, and handling one branch does not silently discard the other.

Nested groups preserve their grouping structure when matched; do not assume every selected subgroup is a flat list like this introductory example. Ordinary except can catch a whole ExceptionGroup as one exception, while except-star matches its contained failures. Python does not allow ordinary except and except-star clauses in the same try statement, which is why this demonstration uses nesting.

This lesson constructs the group directly to isolate its behavior. It does not establish cancellation, scheduling, or failure aggregation rules for any asynchronous framework. Those belong to the APIs that produce such groups.

**Independent exercise:** a group contains two ValueErrors and one PermissionError. An except-star ValueError handler finishes normally. Which failures should remain, and does handling the ValueErrors prove that any partially processed records were rolled back?

**Solution:** the PermissionError remains in the unmatched group. The two ValueErrors are handled under that handler's policy. Neither action undoes prior record processing; grouping is a way to represent and select failures, not a transaction mechanism.

An exception should preserve the distinction a caller needs to make its next decision. Catch narrowly, translate deliberately, and keep cleanup and recovery separate; then a failure report becomes part of the interface rather than an obstacle to silence.

## 2.1.17.10 Appendix: focused verification

Append these checks after the complete loader. They exercise real temporary-file success and controlled failure injection. `ReadFailure` and `CloseFailure` isolate different I/O phases, avoiding permission tests whose outcome could depend on the account running the suite.

```python
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class ReadFailure(BytesIO):
    def read(self, size=-1):
        raise PermissionError("read denied")


class CloseFailure(BytesIO):
    def __exit__(self, exc_type, exc_value, traceback):
        super().__exit__(exc_type, exc_value, traceback)
        raise OSError("close failed after release")


class RevisionErrorTests(unittest.TestCase):
    def test_real_file_success(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "revision.txt"
            path.write_bytes(b"2\n")
            self.assertEqual(load_revision(path), 2)

    def test_valid_grammar_and_range(self):
        for raw, expected in [(b"1", 1), (b" 0002\n", 2), (b"1000000", 1000000)]:
            with self.subTest(raw=raw):
                self.assertEqual(parse_revision(raw), expected)

    def test_invalid_grammar_and_range(self):
        for raw in [b"", b" ", b"0", b"1000001", b"-1", b"+1", b"1.0",
                    b"1_000", b"1\n2", "١".encode("utf-8")]:
            with self.subTest(raw=raw):
                with self.assertRaises(InvalidRevision):
                    parse_revision(raw)

    def test_byte_limit_boundary(self):
        accepted = b"2" + b" " * (MAX_FILE_BYTES - 1)
        self.assertEqual(parse_revision(accepted), 2)
        with self.assertRaises(InvalidRevision):
            parse_revision(accepted + b" ")
        source = BytesIO(b"9" * 1000)
        with self.assertRaises(InvalidRevision):
            load_revision("unused", opener=lambda path, mode: source)
        self.assertTrue(source.closed)

    def test_open_error_translation_and_cause(self):
        for failure, category in [(FileNotFoundError("private-path"), RevisionMissing),
                                  (PermissionError("private-path"), RevisionUnavailable)]:
            with self.subTest(category=category):
                def fail(path, mode):
                    raise failure
                with self.assertRaises(category) as caught:
                    load_revision("unused", opener=fail)
                self.assertIs(caught.exception.__cause__, failure)
                self.assertIsInstance(caught.exception, RevisionError)
                self.assertNotIn("private-path", str(caught.exception))

    def test_read_error_closes_and_translates(self):
        source = ReadFailure(b"2")
        with self.assertRaises(RevisionUnavailable) as caught:
            load_revision("unused", opener=lambda path, mode: source)
        self.assertIsInstance(caught.exception.__cause__, PermissionError)
        self.assertTrue(source.closed)

    def test_decode_error_occurs_after_close_and_has_cause(self):
        source = BytesIO(b"\xff")
        with self.assertRaises(InvalidRevision) as caught:
            load_revision("unused", opener=lambda path, mode: source)
        self.assertIsInstance(caught.exception.__cause__, UnicodeDecodeError)
        self.assertTrue(source.closed)

    def test_programming_error_is_not_disguised(self):
        failure = TypeError("broken opener")

        def fail(path, mode):
            raise failure

        with self.assertRaises(TypeError) as caught:
            load_revision("unused", opener=fail)
        self.assertIs(caught.exception, failure)
        self.assertNotIsInstance(caught.exception, RevisionError)

    def test_close_failure_prevents_successful_return(self):
        source = CloseFailure(b"2")
        with self.assertRaises(RevisionUnavailable) as caught:
            load_revision("unused", opener=lambda path, mode: source)
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertTrue(source.closed)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports nine tests and `OK`, with environment-dependent timing. The closing-failure fixture closes before raising, so the test does not claim every failed closer releases its resource. The public-message assertion concerns only the top-level message, not the potentially sensitive chained cause or traceback.

## Sources

- Python Software Foundation, [Python 3.13 Tutorial: Errors and Exceptions](https://docs.python.org/3.13/tutorial/errors.html). Supports propagation across function calls, handler matching, user-defined exceptions, re-raising, chaining, cleanup, notes, and introductory exception-group behavior.
- Python Software Foundation, [Python 3.13 Language Reference: The try statement](https://docs.python.org/3.13/reference/compound_stmts.html#the-try-statement). Supports protected-region boundaries, else/finally behavior, first matching handlers, except-star matching, and the restriction on mixing ordinary and starred clauses.
- Python Software Foundation, [Python 3.13 Language Reference: The raise statement](https://docs.python.org/3.13/reference/simple_stmts.html#the-raise-statement), with the same chapter's assert statement. Supports bare re-raise, explicit causes, suppressed display context, traceback behavior, and omission of assertions under optimization.
- Python Software Foundation, [Python 3.13: Built-in Exceptions](https://docs.python.org/3.13/library/exceptions.html). Supports the exception hierarchy, context/cause attributes, notes, OSError subclasses, and ExceptionGroup. File-format constraints and domain error categories are application policies defined in this lesson.

Verification: all seven independent guided examples and all nine appendix tests passed on CPython 3.13.11 without optimization. The four primary sources were checked against Python 3.13 documentation; all returned HTTP 200, and linked source fragments exist. Numbering, relative links and anchors, ASCII diagram widths, whitespace, README linkage for all 50 QA files, unchanged study checkboxes, and preservation of earlier lessons were checked. No unresolved verification gaps remain within the stated scope. Tests use controlled I/O failures and do not establish deployment-specific permission behavior or performance.

Verified on: 2026-12-10
