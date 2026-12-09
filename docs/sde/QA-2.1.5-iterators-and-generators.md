<a id="topic-2-1-5"></a>

# 2.1.5 Iterators and generators (`yield`)

A backend prepares a million document fragments before returning the first one. Replacing the output list with a generator improves the start of delivery, but introduces a surprise: input errors now appear during consumption, a second loop sees no data, and stopping early leaves unfinished work. The missing piece is an execution model, not another compact loop syntax.

**Scope:** [study unit 2.1.5](README.md#topic-2-1-5), synchronous iterators and generator functions: suspension, exhaustion, execution timing, delegation, control methods, and explicit cleanup. [1.3.5 Iterator designs](QA-1.3.5-iterator-designs.md#topic-1-3-5) developed cursor adapters and ownership contracts. Here we examine the Python language mechanism behind those designs rather than rebuild their lookahead and nested traversal classes. Prerequisites are functions, loops, exceptions, and [2.1.1 Object references](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1). Generator-expression syntax is introduced briefly; comprehension details and large-file reading have their own later roadmap units.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11. Guided Python blocks run independently. The final reference repeats the production example and includes focused tests. Inputs are finite for complete-consumption examples. Sources are borrowed, meaning the caller owns their cleanup. Advancement is synchronous and single-consumer: neither concurrent advancement nor asynchronous network cancellation is implemented. Backend and GenAI scenarios are hypothetical.

## 2.1.5.1 Distinguish a collection from a moving read position

A list retains its elements. An **iterable** is an object from which `iter(source)` obtains an **iterator**, a cursor with a changing read position. Calling `next(cursor)` asks for one value. If no value remains, the cursor raises `StopIteration`, the exception that a `for` loop recognizes as normal completion. Other exceptions indicate failure rather than successful exhaustion.

The protocol—the agreement that makes these objects work together—requires an iterator's `__iter__()` method to return itself and its `__next__()` method to advance. A conforming exhausted iterator stays exhausted. Returning `None` does not end iteration because `None` can be a valid item.

```python
values = ["cover", "body"]
first = iter(values)
second = iter(values)
assert next(first) == "cover"
assert next(first) == "body"
assert next(second) == "cover"
assert iter(first) is first
assert list(first) == []
assert list(second) == ["body"]
assert values == ["cover", "body"]
```

The two list cursors have independent positions. Reading the first does not delete values from the list or advance the second. In contrast, `alias = first` gives a second name to the same position, just as reference assignment in 2.1.1 shares an object. Repeatedly calling `iter(first)` does not rewind it.

A **generator object** is a particular kind of iterator. A **generator function** is the function that creates it. Calling the function again creates a new execution, but does not necessarily create independent upstream data: two executions can still borrow the same single-pass cursor.

## 2.1.5.2 Replace retained output with retained execution state

Begin with the obvious approach: collect doubled input numbers into a list and return it. Input `[2, 5]` produces `[4, 10]`, but the first result is unavailable until the whole loop finishes. The function must retain all output values at once.

```python
def collect_doubled(values):
    result = []
    for value in values:
        result.append(value * 2)
    return result

assert collect_doubled([2, 5]) == [4, 10]
```

Instead, produce four when it becomes available, stop there, and remember enough to continue with five later. `yield` expresses that boundary. It transfers a value to the caller and suspends the function's execution, retaining local bindings and its continuation point. It does not restart the function when the caller asks again.

```python
def doubled(values, events):
    events.append("started")
    for value in values:
        events.append(("read", value))
        yield value * 2
        events.append(("resumed", value))
    events.append("finished")

events = []
stream = doubled([2, 5], events)
assert events == []
assert iter(stream) is stream
assert next(stream) == 4
assert events == ["started", ("read", 2)]
assert next(stream) == 10
assert events == ["started", ("read", 2), ("resumed", 2), ("read", 5)]
assert list(stream) == []
assert events[-2:] == [("resumed", 5), "finished"]
assert list(stream) == []
```

Calling `doubled` creates the generator object without running its body. The first `next` appends the start event, reads two, and suspends at `yield 4`. The second resumes just after that yield, records the resumption of two, reads five, and suspends with ten. At that moment the function has yielded its last value but has not yet finished: another advancement must resume it to leave the loop and record completion.

```text
create -> ready
next   -> execute -> yield 4  -> suspended, value = 2
next   -> resume  -> yield 10 -> suspended, value = 5
next   -> resume  -> finish   -> exhausted
next   -> exhausted
```

This diagram describes observable execution, not a promise about frame layout. `yield` retains a computation; `return` finishes it. Falling off the end is also completion. A `return` inside a generator cannot hand control back for later resumption.

**Try it:** after obtaining ten, has the `finished` event happened? Will simply keeping the generator in a variable finish the work?

**Answer:** no to both. The generator is suspended before the second resumption event. It needs another advancement or an explicit termination action. There is no background worker moving it forward while the consumer waits.

## 2.1.5.3 Deferred execution changes error and observation timing

Consider document fragments labeled by their position. The caller chooses a starting position, which must be an ordinary nonnegative integer. A tempting generator validates it at the top of its body. That validation is still deferred until advancement. Argument expressions and Python's function-call argument binding happen at the call; statements inside the generator body do not.

An ordinary outer function can validate immediately and return an inner generator. The inner function is defined inside the outer one and retains access to the validated arguments. This deliberately separates construction errors from consumption errors.

```python
def numbered(values, start=0):
    if type(start) is not int:
        raise TypeError("start must be an integer")
    if start < 0:
        raise ValueError("start must be nonnegative")

    def generate():
        position = start
        for value in values:
            yield (position, value)
            position += 1

    return generate()

try:
    numbered([], -1)
except ValueError:
    pass
else:
    raise AssertionError("invalid start was accepted")

values = ["cover"]
stream = numbered(values, 7)
values[0] = "revised cover"
assert list(stream) == [(7, "revised cover")]
```

The wrapper contains no `yield`, so it runs normally and rejects the negative start during the call. Its inner generator obtains the input cursor only when consumption begins. The example changes a list element before then, so the observed text is the revised text. Capturing a reference does not take a snapshot.

In the loop, `position` names the next label, and `value` names the current input object. Yielding `(position, value)` retains that object by reference. Incrementing after resumption prepares the next label. This implementation is a deliberately small version of ordinary numbering behavior, chosen to expose execution timing; standard `enumerate` is normally preferable when no specialized validation contract is needed.

The wrapper has not validated every input value or even called `iter(values)`. A non-iterable source will therefore fail on advancement. A generator cannot promise eager validation of an arbitrary stream's entire contents without reading them, which would change its consumption contract.

A **generator expression** is the compact form `(value * 2 for value in source)`. Its output expression is deferred, but Python evaluates the leftmost iterable expression and obtains that iterator immediately. Do not generalize the timing of a generator function's body to every operation in a generator expression. More complex expression syntax belongs to 2.1.6.

## 2.1.5.4 Build a bounded batcher one decision at a time

A hypothetical embedding client accepts up to three fragments per request. Input A, B, C, D, E should produce batches `(A, B, C)` and `(D, E)`. Collecting every fragment first defeats streaming. Emitting one fragment at a time ignores the request shape. Retain only the batch being assembled.

Use a list named `pending` for assembly, then publish a tuple when it reaches the chosen size. A tuple fixes the batch's outer membership, not the mutability of the fragments themselves. This follows [2.1.3 List vs tuple](QA-2.1.3-list-vs-tuple.md#topic-2-1-3).

Here is the first piece for already-validated positive `size`. It emits full batches only; the next piece will handle the remainder.

```python
def full_batches(source, size):
    pending = []
    for item in source:
        pending.append(item)
        if len(pending) == size:
            batch = tuple(pending)
            pending = []
            yield batch

assert list(full_batches(["A", "B", "C", "D", "E"], 3)) == [
    ("A", "B", "C")
]
```

After A and B, `pending` has two references and nothing is emitted. C fills the batch. `tuple(pending)` creates a separate outer container; replacing `pending` with a new list prepares the next batch before suspension. D and E then remain buffered, but this preliminary version drops them when the loop ends. That is a correctness failure for our desired contract, not an acceptable optimization.

Add `if pending: yield tuple(pending)` after the loop, so a nonempty remainder is published without inventing an empty trailing batch. An empty source yields nothing. At exact multiples of the batch size, the last full batch has already replaced `pending` with an empty list, so no duplicate final batch appears.

```text
input read       pending after read       emitted
A                A                        -
B                A B                      -
C                A B C -> empty            (A, B, C)
D                D                        -
E                D E                      -
source ends      D E                      (D, E)
```

Before suspension at a full batch, every consumed item belongs to an emitted batch and `pending` is empty. While filling, consumed items are partitioned into earlier output batches and the current pending prefix. Source exhaustion publishes precisely that final prefix. This state argument explains why each successfully processed input appears once and in order during successful complete consumption.

A source error is a different boundary. If the source raises while D and E are pending, the generator propagates the failure and does not flush that partial batch as if input had ended normally. Earlier batches remain delivered. This implementation neither rolls them back nor retries the source; retrying an entire operation could duplicate downstream side effects.

The complete reference adds an ordinary wrapper like `numbered`: validate `size` immediately, obtain the borrowed iterator immediately, and return the inner generator without reading an element. That cursor-acquisition timing is intentional and differs from `numbered`. Reject Boolean sizes as well as nonintegers, zero, and negative values.

**Try it:** with size three, the consumer requests one batch and stops. How many source values has this batcher requested? Does that prove a remote provider fetched only three records?

**Answer:** three successful advancements, with no fourth lookahead. It says nothing about upstream prefetching or page sizes. Demand-driven advancement at this layer is not an end-to-end guarantee about a provider's network traffic or memory.

## 2.1.5.5 Delegation has a completion result as well as yielded values

`yield from child` forwards values from another iterable. When the child is itself a generator, delegation also supports its generator-control protocol and can receive its completion value. A normal `for` loop consumes yielded elements and discards that completion value.

```python
def fragments():
    yield "cover"
    yield "body"
    return 2


def document():
    count = yield from fragments()
    yield ("fragment count", count)

assert list(fragments()) == ["cover", "body"]
assert list(document()) == ["cover", "body", ("fragment count", 2)]
```

The child yields cover, then body. Its `return 2` completes the child rather than yielding a third element. The delegation expression receives two as its result and binds it to `count`; only then does the parent publish its summary tuple. At the iterator boundary the return value is carried in `StopIteration.value`. `list` and `for` use the exception to detect completion, so they do not append that value to the output.

Use `return` for deliberate generator completion, not `raise StopIteration`. PEP 479 makes an accidentally escaping `StopIteration` inside a generator become `RuntimeError`. For example, `yield next(iter(()))` contains an unintended inner exhaustion; it is a failure, not a clean empty generator. The earlier iterator-design lesson contains a runnable diagnostic for that case.

For forwarding values alone, a loop containing `yield item` may suffice. It does not by itself forward `send`, `throw`, and `close` interactions in the way generator delegation does. Those operations explain why `yield from` is more than loop abbreviation.

## 2.1.5.6 A yield expression can receive a value on resumption

Ordinary `next` resumes a suspended yield expression with `None`. `send(value)` instead makes that expression evaluate to the supplied value, and returns the next yielded output. These two directions are easier to see with a running total than with a large pipeline.

```python
def running_total():
    total = 0
    while True:
        amount = yield total
        if amount is None:
            return total
        total += amount

stream = running_total()
assert next(stream) == 0
assert stream.send(4) == 4
assert stream.send(3) == 7
try:
    stream.send(None)
except StopIteration as end:
    assert end.value == 7
else:
    raise AssertionError("generator did not finish")
assert list(stream) == []
```

The first `next` runs to `yield total` and returns zero; `amount` has not been assigned yet. Sending four resumes that yield with four, assigns it to `amount`, and advances to the next yield with total four. Sending three repeats the transition and returns seven. Sending `None` follows our explicit completion branch, whose return value is seven.

A fresh generator has no suspended yield ready to receive data, so it must be started with `next` or `send(None)`; sending a non-`None` value first raises `TypeError`. This is called **priming**, advancing to the initial receive point. Our convention makes `None` mean stop only because the function checks for it. Another generator may use it as ordinary data.

`throw(exception_instance)` resumes execution by raising that exception at the suspended yield. If the generator catches it, it can continue and yield a response; otherwise the failure propagates and the generator finishes. `close()` requests termination using `GeneratorExit`, a dedicated termination exception. An active `finally` block can release owned resources. Yielding another value while handling close causes `RuntimeError`; cleanup should finish rather than offer another output.

A small diagnostic makes exception injection visible. The first yield is inside the `try`, so throwing a `ValueError` at that suspension enters its handler. The handler yields a recovery response; a subsequent ordinary advancement completes the function.

```python
def recover_once():
    try:
        yield "ready"
    except ValueError as error:
        yield ("handled", str(error))

stream = recover_once()
assert next(stream) == "ready"
assert stream.throw(ValueError("bad fragment")) == (
    "handled", "bad fragment"
)
assert list(stream) == []

fresh = recover_once()
try:
    fresh.send("too soon")
except TypeError:
    pass
else:
    raise AssertionError("unstarted generator received a value")
fresh.close()
```

This handler is deliberately specific. Throwing an unrelated exception would propagate it, rather than turn every failure into successful output. A production stream needs an explicit policy for which failures may be recovered and what a recovery response means.

These methods give synchronous control over a suspended computation. They do not create threads or make blocking I/O asynchronous. Nor is a generator a durable workflow: its Python execution state is not an external checkpoint recoverable after process loss.

## 2.1.5.7 Make cleanup ownership observable

Stopping a loop does not generally close an externally retained generator. Here an event log stands in for an owned resource, so the experiment isolates lifetime behavior without introducing file APIs before the large-file lesson.

```python
from contextlib import closing


def owned_stream(events):
    events.append("acquired")
    try:
        yield "first"
        yield "second"
    finally:
        events.append("released")

events = []
stream = owned_stream(events)
for item in stream:
    assert item == "first"
    break
assert events == ["acquired"]
with closing(stream):
    pass
assert events == ["acquired", "released"]

untouched = []
never_started = owned_stream(untouched)
never_started.close()
assert untouched == []
```

The loop's `break` leaves `stream` alive and suspended inside its `try`. `closing` calls `stream.close()` when its `with` block exits, causing the active `finally` to run. A never-started generator has not entered its body or acquired this resource, so closing it does not execute that body. Acquire resources inside the lifetime you manage; an already-open resource supplied from outside needs a separate owner.

Our batcher borrows its upstream cursor. Closing the batcher stops its own computation but deliberately does not close upstream. This permits the caller to resume reading the remaining source. If the caller owns both lifetimes, it must close both where required. Garbage-collection timing is not an explicit external release deadline.

On Python 3.13, a generator that returns a value while closing can return that value from `close()`; older versions differ. The examples do not depend on a close return value. They depend on the documented cleanup path. An already-executing generator also rejects recursive advancement with `ValueError`; these functions assume a single consumer rather than implement synchronization.

## 2.1.5.8 Complete runnable batcher and focused checks

Save this reference as `generator_batches.py` and run `python3 generator_batches.py`. It combines the validated outer wrapper, bounded assembly, and remainder rule developed above. The tracking source records advancement attempts, including the terminal attempt needed to discover exhaustion. The tests verify consumption boundaries rather than only comparing final output.

```python
import unittest


def batches(source, size):
    if type(size) is not int:
        raise TypeError("size must be an integer")
    if size <= 0:
        raise ValueError("size must be positive")
    iterator = iter(source)

    def generate():
        pending = []
        for item in iterator:
            pending.append(item)
            if len(pending) == size:
                batch = tuple(pending)
                pending = []
                yield batch
        if pending:
            yield tuple(pending)

    return generate()


class TrackingSource:
    def __init__(self, values):
        self.values = iter(values)
        self.calls = 0
        self.closed = False

    def __iter__(self):
        return self

    def __next__(self):
        self.calls += 1
        return next(self.values)

    def close(self):
        self.closed = True


class BatchTests(unittest.TestCase):
    def test_empty_partial_and_exact_batches(self):
        for values, expected in [([], []), ([1], [(1,)]),
                                 ([1, 2], [(1, 2)]),
                                 ([1, 2, 3], [(1, 2), (3,)])]:
            with self.subTest(values=values):
                self.assertEqual(list(batches(values, 2)), expected)

    def test_no_lookahead_and_shared_source_remainder(self):
        source = TrackingSource([1, 2, 3, 4, 5])
        stream = batches(source, 3)
        self.assertEqual(source.calls, 0)
        self.assertEqual(next(stream), (1, 2, 3))
        self.assertEqual(source.calls, 3)
        stream.close()
        self.assertFalse(source.closed)
        self.assertEqual(list(source), [4, 5])

    def test_final_partial_and_permanent_exhaustion(self):
        source = TrackingSource([1, 2, 3])
        stream = batches(source, 2)
        self.assertEqual(list(stream), [(1, 2), (3,)])
        self.assertEqual(source.calls, 4)
        self.assertEqual(list(stream), [])
        self.assertEqual(source.calls, 4)

    def test_validation_happens_during_construction(self):
        for size, error in [(True, TypeError), (1.5, TypeError),
                            (0, ValueError), (-1, ValueError)]:
            with self.subTest(size=size):
                with self.assertRaises(error):
                    batches([], size)
        with self.assertRaises(TypeError):
            batches(42, 2)

    def test_source_error_discards_pending_partial_batch(self):
        def failing():
            yield 1
            yield 2
            yield 3
            raise ValueError("upstream failed")

        stream = batches(failing(), 2)
        self.assertEqual(next(stream), (1, 2))
        with self.assertRaisesRegex(ValueError, "upstream failed"):
            next(stream)
        self.assertEqual(list(stream), [])

    def test_outputs_share_payloads_but_not_outer_membership(self):
        payload = []
        result = list(batches([payload, None, False], 2))
        self.assertEqual(result, [(payload, None), (False,)])
        payload.append("changed")
        self.assertIs(result[0][0], payload)
        self.assertEqual(result[0][0], ["changed"])


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports six tests and `OK`, with environment-dependent timing. The three-item source in the exhaustion test records four advancement attempts because the final attempt discovers its end. Later reads of the exhausted batch generator do not touch upstream again.

With batch size b, the adapter retains O(b) payload references plus fixed local state, allowing for the just-published tuple and current item. Producing a full batch takes b successful input advancements and O(b) assembly work, excluding source costs; successful complete consumption of n items has O(n) assembly work. Caller-retained outputs, the source's own storage, and object sizes are additional memory. No measurement of bytes or throughput is implied.

A filter can inspect many inputs before yielding one output. A source can block indefinitely on its next value. A generator can retain a huge object through a local reference. Consequently, lazy production alone proves neither bounded latency nor small total memory. For a streamed GenAI response, separate decisions still govern provider buffering, client disconnects, resource release, retries, and whether already-delivered text may be repeated.

**Independent exercise:** two consumers need every batch. Is `left = stream; right = stream` sufficient? What changes if replay must remain possible after an hour?

**Solution:** aliases share one cursor and divide consumption rather than duplicate delivery. Fresh generators can repeat work only if the underlying input can be independently replayed. A finite materialized snapshot costs storage; coordinated replay buffers can grow with consumer lag. Long-lived replay may require persistent storage and explicit positions. Those are storage and delivery contracts, not features supplied by adding `yield`.

A generator trades retained output for retained execution state. Understand exactly when that state advances, fails, and releases ownership, and streaming becomes a contract you can reason about rather than a promise inferred from syntax.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: Yield expressions and generator-iterator methods](https://docs.python.org/3.13/reference/expressions.html#yield-expressions). Supports deferred body execution, suspension, delegation, completion values, `send`, `throw`, `close`, recursive-execution rejection, and the Python 3.13 change to close return values. The preceding generator-expression section documents immediate acquisition of the leftmost iterator.
- Python Software Foundation, [Python 3.13: Iterator Types and Generator Types](https://docs.python.org/3.13/library/stdtypes.html#iterator-types). Supports iterator methods, self-iteration, permanent exhaustion, and generators implementing the iterator protocol.
- Python Software Foundation, [Python 3.13: `contextlib.closing`](https://docs.python.org/3.13/library/contextlib.html#contextlib.closing). Supports explicit `close()` at the end of a managed lifetime, including early consumption stops.
- Chris Angelico and Guido van Rossum, [PEP 479: Change StopIteration handling inside generators](https://peps.python.org/pep-0479/), created November 15, 2014; fully applicable to Python 3.13. Supports distinguishing deliberate completion from accidentally escaping inner exhaustion.

Verification performed on CPython 3.13.11: all nine independent guided Python examples executed successfully, and the complete batcher reference passed six unit tests. Checks covered suspension order, deferred observation, delegation return values, send/throw behavior, rejected unprimed sends, explicit closing, partial batches, no lookahead, permanent exhaustion, immediate validation, source failures, and shared payload identity. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 38 existing QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No remote service, real resource descriptor, concurrent consumer, asynchronous integration, latency benchmark, or byte-level memory measurement was tested.

Verified on: 2026-12-09
