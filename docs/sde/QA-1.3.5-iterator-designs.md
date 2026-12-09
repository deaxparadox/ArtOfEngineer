<a id="topic-1-3-5"></a>

# 1.3.5 Iterator designs

A document renderer receives nested sections and wants to begin writing before collecting every paragraph. A validator wants to inspect the next paragraph without losing it. A metrics pass then tries to read the same stream and sees nothing: the renderer has already consumed its cursor.

All three components appear to “loop over data,” but they need different contracts. Is the data replayable? Does looking ahead advance an upstream reader? Who closes a resource when the loop stops early? An iterator design makes those decisions explicit instead of hiding them behind a convenient `for` loop.

**Scope:** only [study unit 1.3.5](README.md#topic-1-3-5): iterable versus iterator contracts, independent cursors, one-item lookahead, lazy nested traversal, bounded generator consumption, and resource ownership. Prerequisites are [1.2.3 Stacks](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), [1.2.8 Iterator and generator introduction](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8), and [1.2.9 Traversal state](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9). Python classes, methods, lists, tuples, and exceptions are assumed. We explain new protocol methods and generator lifecycle details before using them. Document and backend scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks build on preceding blocks; partial sketches use `text` fences. The complete reference later is self-contained. These are synchronous, single-consumer designs with no concurrent or reentrant advancement. Payloads are retained and returned by reference, including `None`, zero, and false values. Nested lists and tuples must be finite, acyclic, and structurally unchanged during traversal. General upstream iterators may have side effects or raise errors; each design states which actions it performs and when. Recovery from allocation failure is outside the guarantee.

## 1.3.5.1 A source of cursors is not the cursor itself

An **iterable** supplies an iterator through `iter(source)`. An **iterator** is a stateful cursor that supplies successive values through `next(cursor)`. The iterator protocol consists of `__iter__`, which returns the iterator itself, and `__next__`, which returns the next value or raises `StopIteration` when finished. A protocol is a behavioral agreement between objects and the code using them.

A list is iterable and normally produces a new cursor on each `iter` call. A cursor is also iterable, but `iter(cursor)` returns that same cursor; it does not rewind it.

```python
source = ['cover', 'body']
left = iter(source)
right = iter(source)
assert next(left) == 'cover'
assert next(left) == 'body'
assert next(right) == 'cover'
assert iter(left) is left
assert list(left) == []
assert list(right) == ['body']
```

The list still contains both strings. Exhaustion belongs to `left`, not to the source list. Conversely, `list(left)` after those reads sees only the unconsumed remainder, which is empty. Assigning `alias = left` would create another reference to one cursor, not another read position.

A `for` loop obtains a cursor, repeatedly requests the next value, and treats `StopIteration` as normal completion. Other exceptions are errors and normally propagate. Once a conforming iterator reports exhaustion, later `next` calls must keep reporting exhaustion. Returning `None` is not an end marker: it may be a legitimate element.

```text
iterable -- iter() --> cursor A -- next() --> next value
         -- iter() --> cursor B -- next() --> next value

one cursor -- alias assignment --> same cursor state
```

The two independent cursors in the diagram are a property of the iterable's design, not a universal promise that every iterable supports replay. A generator object, a file cursor, or a custom reader can be single-pass. Before performing a counting pass followed by a processing pass, determine whether the input actually provides two independent traversals.

**Try it:** `cursor = iter([10,20,30]); other = iter(cursor)`. After `next(cursor)` returns ten, what does `next(other)` return?

**Answer:** twenty. Both names refer to the same cursor. `iter` requests the object's iteration behavior; it is not a cloning operation.

## 1.3.5.2 Construct a replayable snapshot with independent cursors

Suppose a caller requires a stable sequence of paragraph references for several passes. We can snapshot the outer sequence into a tuple once, then give each cursor its own position. This deliberately pays for materialization. It is not a lazy fetch from an unbounded source.

Each cursor needs two fields: the shared tuple and the index of the next unread entry. `__next__` first checks the index, then reads the value and advances its position. The partial step is:

```text
if position equals tuple length:
    raise StopIteration
value = tuple[position]
position += 1
return value
```

Advance only on a successful read. At the end, keep the position at the length so future reads remain exhausted. Resetting it in `__iter__` would make an iterator restart merely because another component begins a loop over that same cursor.

```python
class SnapshotIterator:
    def __init__(self, values):
        self._values = values
        self._position = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._position == len(self._values):
            raise StopIteration
        value = self._values[self._position]
        self._position += 1
        return value


class Snapshot:
    def __init__(self, values):
        self._values = tuple(values)

    def __iter__(self):
        return SnapshotIterator(self._values)

original = ['cover', 'body']
paragraphs = Snapshot(original)
original.append('appendix')
a = iter(paragraphs)
b = iter(paragraphs)
assert next(a) == 'cover'
assert next(b) == 'cover'
assert list(a) == ['body']
assert list(b) == ['body']
assert list(paragraphs) == ['cover', 'body']
```

`Snapshot.__iter__` creates a new cursor each time; `SnapshotIterator.__iter__` returns the existing cursor. That distinction produces independent passes without making a cursor magically replayable. `SnapshotIterator` expects an immutable tuple supplied by `Snapshot`; callers should use the collection rather than passing a mutable sequence directly into its cursor class.

The snapshot stores references, not deep copies. Appending to `original` does not alter the tuple, but mutating an object already inside it remains visible through that shared object. Each cursor maintains `0 <= position <= len(values)`, returns the indexed entry once, and increments toward the fixed end. This establishes sequence order and permanent exhaustion.

For `n` elements, construction consumes the finite source and retains O(`n`) references. A cursor adds O(1) state; each next call costs O(1) structural work. Keeping many cursors does not copy the tuple for each one, but their references can keep that tuple and its payloads alive. Collecting a traversal into another list adds another O(`n`) result container.

## 1.3.5.3 Peek without losing an item to your caller

A parser may need to inspect the next paragraph before deciding how to process it. Calling `next(source)` for that inspection consumes the paragraph from the source. Calling it again to obtain the “same” paragraph instead returns the following one. Rewinding is not part of the iterator protocol.

Wrap the source with a one-item buffer. `peek()` fills the buffer if necessary and returns its value. `next(wrapper)` returns the buffered value before reading anything new. `has_next()` uses the same fill operation and reports whether the buffer contains an item.

The buffer's emptiness must be separate from its payload. Using `None`, zero, or a false-value test as an empty marker would lose legitimate elements. We use a list containing zero or one entries; a list holding `None` is still nonempty.

```text
source             buffer          operation       result
[None,0,'body']    []              peek            None
[0,'body']         [None]          peek            None
[0,'body']         [None]          next            None
[0,'body']         []              next            0
['body']           []              has_next        True
[]                 ['body']        next            'body'
```

The source column shows its unread remainder. The first peek advances the **upstream** source but preserves the item for the wrapper's caller. Repeated peeks perform no additional upstream read while that item remains buffered. “Non-consuming peek” means non-consuming through this wrapper's output contract, not absence of side effects in its source.

The fill helper is the only place that advances upstream:

```text
if buffer is empty and exhaustion has not been observed:
    try to obtain one upstream value
    on StopIteration, remember exhaustion
    otherwise, store that value in the buffer
```

```python
class Peekable:
    def __init__(self, source):
        self._source = iter(source)
        self._buffer = []
        self._done = False

    def __iter__(self):
        return self

    def _fill(self):
        if not self._buffer and not self._done:
            try:
                value = next(self._source)
            except StopIteration:
                self._done = True
            else:
                self._buffer.append(value)

    def has_next(self):
        self._fill()
        return bool(self._buffer)

    def peek(self):
        self._fill()
        if not self._buffer:
            raise StopIteration
        return self._buffer[0]

    def __next__(self):
        self._fill()
        if not self._buffer:
            raise StopIteration
        return self._buffer.pop()

reader = Peekable([None, 0, 'body'])
assert reader.peek() is None
assert reader.peek() is None
assert next(reader) is None
assert next(reader) == 0
assert reader.has_next()
assert list(reader) == ['body']
assert not reader.has_next()
assert not reader.has_next()
```

`_done` records that normal exhaustion was observed. It prevents repeated probing of an exhausted source, while also making the wrapper's exhaustion permanent. The invariant is that output already returned, followed by any buffered item, followed by the source's unread remainder, describes the original stream in order. Filling transfers one item between those final two parts; returning the buffer transfers that item into the completed output. Neither operation duplicates or skips it.

The wrapper owns its buffer, not the upstream cursor's entire lifecycle. Do not advance that upstream cursor independently after giving it to this wrapper: an outside read would remove an item from the remainder behind the wrapper's back. This is a single-consumer adapter, not a broadcast facility.

Each method performs O(1) local work and retains at most one payload reference, in addition to the upstream iterator. That excludes the source's own `next` cost: a peek may trigger disk access or expensive computation. `has_next` is also an active operation and can block or raise a source error. It is not a free property check.

**Try it:** a source contains one element, `False`. Should `has_next()` return false?

**Answer:** no. It returns true because there is one buffered entry. The payload's Boolean value does not determine whether the iterator has an item. The eventual `next` returns `False` normally.

## 1.3.5.4 Traverse nested sections without flattening everything first

The renderer receives `[1, [], [2, [3]], 4]` and needs leaves `1,2,3,4` in left-to-right order. A simple recursive function could build a complete flat list, but first output would wait for the entire traversal and require storage for every leaf. If the consumer stops after two leaves, most of that construction was unnecessary.

We can keep the unfinished traversal instead of its full result. Maintain a stack of iterators: one cursor for each currently open nesting level. The cursor at the top describes where to resume in the innermost active section.

At every step, ask the top cursor for an item. If it is a list or tuple, push a cursor over that child and continue inward. If it is anything else, return it as a leaf. If a cursor is exhausted, pop that cursor and resume its parent. Exhaustion of one child means “return to the parent,” not “the whole traversal is finished.”

```text
requested leaf    state changes before returning it
1                 root yields 1
2                 enter []; leave []; enter [2,[3]]
                  child yields 2
3                 child yields [3]; enter it; yield 3
4                 leave [3]; leave [2,[3]]
                  resume root; yield 4
end               root exhausted; cursor stack becomes empty
```

The root cursor has already advanced past a child when we descend into it, so it naturally remembers the next sibling to visit. No numeric parent index needs repair when returning. The implementation uses an explicit stack rather than recursive Python calls.

```python
class NestedIterator:
    def __init__(self, items):
        self._stack = [iter(items)]

    def __iter__(self):
        return self

    def __next__(self):
        while self._stack:
            try:
                item = next(self._stack[-1])
            except StopIteration:
                self._stack.pop()
                continue
            if isinstance(item, (list, tuple)):
                self._stack.append(iter(item))
            else:
                return item
        raise StopIteration

nested = [1, [], [2, [3]], 4]
cursor = Peekable(NestedIterator(nested))
assert next(cursor) == 1
assert cursor.peek() == 2
assert cursor.peek() == 2
assert next(cursor) == 2
assert list(cursor) == [3, 4]
assert not cursor.has_next()
assert list(NestedIterator(['body', (None, 0)])) == ['body', None, 0]
```

`isinstance` identifies lists and tuples as containers under this particular flattening contract. Strings, dictionaries, generators encountered as nested elements, and all other objects are leaves. This prevents accidentally splitting `'body'` into characters. The **root** is an iterable of items; passing a root string therefore iterates its characters. If an application wants a whole string as one leaf, pass `['body']`, or validate root types at the API boundary.

The stack records the ancestor continuation for every active child, with the top cursor always being the next place to inspect. Entering a child explores it before its parent's next sibling; leaving an exhausted child restores exactly that continuation. Each leaf is returned once in left-to-right traversal order. Once the stack is empty, later calls cannot recreate it, so exhaustion is permanent.

For a finite acyclic nesting structure, let `N` count all visited container occurrences and leaves, and let `d` be maximum active nesting depth. Full traversal takes O(`N`) local work and O(`d+1`) retained cursors, excluding source storage. A single `next` may walk through many empty sections before finding a leaf, so it is not worst-case O(1) per result. Infinite empty sections can prevent a next result forever; cyclic nesting can prevent termination. The constructor does not eagerly validate the entire structure, because doing so would defeat the stated consumption contract.

Mutating nested lists while cursors are active is excluded. This iterator is a live traversal, not the shallow outer snapshot from the earlier section. Using `Snapshot` on the root alone would not freeze mutable descendants.

**Try it:** what does `NestedIterator([[], ([],), [None]])` return? Does `None` end the traversal?

**Answer:** it returns one leaf, `None`, then exhausts. Empty containers contribute no leaves, and only `StopIteration` from the traversal signals its end. A payload that happens to be `None` is ordinary data.

## 1.3.5.5 A generator preserves a suspended computation

A **generator function** contains `yield`. Calling it creates a generator iterator; executing its body begins when that iterator is advanced. A yielded value suspends local state at that point, and the next request resumes after the yield. The heap lesson used this behavior for merging; here it determines validation timing and precise source consumption.

Suppose the renderer needs at most `count` leaves. A bounded adapter should consume no extra element after delivering that count. Materializing `list(source)[:count]` defeats this requirement: it exhausts the source first and cannot finish on an infinite source.

For each requested output, obtain at most one upstream value. Catch only normal source exhaustion and `return` from the generator when that happens. The partial inner loop is:

```text
repeat count times:
    try to read one upstream item
    on StopIteration: return from the generator
    yield the item
```

If validation sits inside that generator body, a bad count is not rejected when the function is called; it is rejected on its first advancement. We choose immediate count validation, so an ordinary outer function checks the arguments and returns a small inner generator. Only the inner function contains `yield`.

```python
def take(source, count):
    if type(count) is not int:
        raise TypeError('count must be an integer')
    if count < 0:
        raise ValueError('count must be nonnegative')
    iterator = iter(source)

    def generate():
        for _ in range(count):
            try:
                value = next(iterator)
            except StopIteration:
                return
            yield value

    return generate()

source = iter([10, 20, 30])
first_two = take(source, 2)
assert next(source) == 10  # Constructing the adapter read no item.
assert list(first_two) == [20, 30]

source = iter([10, 20, 30])
assert list(take(source, 2)) == [10, 20]
assert next(source) == 30
```

The first example deliberately advances the shared source externally to expose deferred reading. In ordinary composition, give the adapter exclusive advancement rights while using it, as with `Peekable`. Construction calls `iter(source)`, which may itself have user-defined behavior, but performs no `next` calls. Count zero still acquires that cursor and returns an empty generator without consuming an element.

A successful output corresponds to one upstream read. After `count` outputs, no further read is necessary. If the source ends earlier, one terminal read discovers exhaustion and the adapter returns. Local retained state is O(1), and obtaining `k` outputs takes O(`k+1`) adapter work plus source cost. A consumer collecting those outputs into a list retains O(`k`) additional references.

Do not manually `raise StopIteration` to end a generator body. Use `return` or let it finish. In current Python, an uncaught `StopIteration` escaping from inside a generator is converted to `RuntimeError`, as specified by PEP 479. That rule prevents an accidental inner exhaustion from silently truncating work.

```python
def broken_generator():
    yield next(iter(()))

try:
    next(broken_generator())
except RuntimeError as error:
    assert isinstance(error.__cause__, StopIteration)
else:
    raise AssertionError('unexpected exhaustion was hidden')
```

A normal generator `return` still tells its consumer that iteration ended. The distinction is between deliberate completion and an exception escaping the body's computation. In `take`, the narrow `try` catches exhaustion of the source before it can escape; it does not relabel unrelated errors as a clean end.

**Try it:** an infinite integer source is wrapped by `take(source, 0)`. How many upstream elements should be requested? Does that promise the source's `__iter__` method is never called?

**Answer:** zero elements are requested, but `iter(source)` is still called at adapter construction. Consumption contracts should distinguish obtaining a cursor from advancing it. If even cursor acquisition must be deferred, move that action into the inner generator and accept the changed timing of related errors.

## 1.3.5.6 Partial consumption needs an ownership contract

A consumer can stop early with `break`, abandon a cursor, or encounter a source error after several outputs. Iterator advancement is not a transaction: already returned data and upstream side effects cannot generally be undone. A retry that starts a fresh cursor can duplicate earlier work; retrying the same cursor may behave differently depending on its source.

`Peekable` catches only `StopIteration`. A `ValueError` or other upstream failure propagates and leaves its exhaustion flag false. A custom iterator might be able to continue on a later call, but that recovery is a source-specific contract. A generator whose execution terminates with an unhandled exception is finished; the wrapper cannot reconstruct the generator's local state or make that error automatically retryable.

Resource cleanup is another separate agreement. The iterator protocol does not require every iterator to have a `close()` method. The adapters above **borrow** their input cursors: they consume from them but do not close resources the caller owns. They expose no automatic upstream-close propagation. This is useful when taking a prefix and then continuing with the remaining source, but it means a resource owner must arrange cleanup.

A generator can use `try/finally` so cleanup runs when its active execution finishes or is explicitly closed. The following resource-lifecycle experiment uses a log instead of an actual file or network connection:

```python
from contextlib import closing


def tracked_values(values, events):
    events.append('opened')
    try:
        yield from values
    finally:
        events.append('closed')

events = []
with closing(tracked_values([10, 20], events)) as upstream:
    reader = Peekable(upstream)
    assert next(reader) == 10
    assert events == ['opened']
assert events == ['opened', 'closed']
```

`yield from` delegates iteration to its operand. `closing` calls the managed object's `close()` when its `with` block exits, making this ownership boundary explicit even though we read only one value. Closing this already-started generator exits its active `try` and executes `finally`.

Simply breaking a loop does not specify that an externally retained generator will be closed immediately. Also, closing a generator before it has ever started does not run an unentered body: our log would remain empty because no resource was opened. Acquire resources inside an appropriate managed lifetime, and do not depend on garbage-collection timing to satisfy an external release deadline.

For a hypothetical paginated API reader, a cursor token identifies where the provider says to continue; the Python iterator protocol does not establish that the provider's records form a consistent snapshot. Retries, page overlap, source updates, credentials, and close behavior belong to that adapter's explicit contract. Similarly, a streamed model response needs a defined cancellation and upstream-release path when its client disconnects. Synchronous iteration does not supply asynchronous waiting or cancellation semantics; an async adapter uses a different advancement protocol and requires its own tests.

## 1.3.5.7 Account for retained state, not only returned values

**Lazy** production means values are computed or fetched as requested rather than materializing all results first. It does not guarantee constant memory, bounded latency, or the ability to rewind. The source can retain a whole dataset; a nested traversal retains ancestor cursors; a lookahead adapter retains an item that upstream has already produced. Keeping a cursor alive can keep its sources and suspended local variables alive too.

Python's `itertools.tee` creates multiple single-pass iterators from one iterable by retaining data needed by lagging consumers. It does not independently rerun the source. If one consumer races ahead while another waits, buffered storage can grow with that gap. Its documented iterators are not thread-safe. If replay is required and the finite input fits in memory, an explicit snapshot may offer a clearer storage contract; if it does not fit, define a bounded replay or persistent checkpoint design instead.

| Design | Replay or sharing behavior | Retained adapter state |
| --- | --- | --- |
| `Snapshot` plus fresh cursors | Independent passes over a shallow snapshot | O(`n`) source snapshot; O(1) per cursor |
| `Peekable` | One shared traversal with one buffered next value | O(1) payload references |
| `NestedIterator` | One live traversal, no rewind | O(`d+1`) ancestor cursors |
| `take` | One borrowed-source prefix, no rewind | O(1) local state |
| `itertools.tee` | Separate consumer positions over shared input | Can grow with consumer lag |

The custom classes do not synchronize concurrent `next`, `peek`, or `has_next` operations. A check followed by a later consume can also race when several consumers share a cursor. Adding a lock to individual methods would not make “inspect then process this exact item” an indivisible operation unless that larger interaction is designed too. Prefer explicit single ownership when the surrounding pipeline allows it.

Nested depth, huge empty sections, and replay buffers can all consume unbounded resources when input structure is untrusted. Set application-level depth, work, and payload-size limits where appropriate. Such limits change failure behavior and need documented exceptions; they are not hidden guarantees of these introductory classes. None of the examples authenticates a caller, fetches a remote page, or makes previously emitted output reversible.

**Independent exercise:** define `peek_two()` that returns the next two values without consuming them from a wrapper's public output. What must change in the buffer, and what should happen when exactly one value remains? State a contract before implementing it.

**Solution:** one possible contract returns a tuple of up to two pending values, with `()` for exhaustion. Replace the one-item buffer with a queue supporting two positions, and fill until it reaches two items or observes exhaustion. `next` must remove the oldest buffered item, not the newest; repeated peeks must not advance upstream once the requested lookahead is already available. One remaining value produces a one-element tuple and stays buffered for the next public consume. This retains O(1) references for a fixed lookahead of two, while potentially fetching two upstream values earlier than ordinary iteration would.

## Complete runnable reference

This block collects the snapshot, lookahead, nested traversal, and bounded-consumption implementations. It runs independently on Python 3.13 without third-party packages. The lifecycle and deliberately broken generator experiments remain above as separate demonstrations.

```python
class SnapshotIterator:
    def __init__(self, values):
        self._values = values
        self._position = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._position == len(self._values):
            raise StopIteration
        value = self._values[self._position]
        self._position += 1
        return value


class Snapshot:
    def __init__(self, values):
        self._values = tuple(values)

    def __iter__(self):
        return SnapshotIterator(self._values)


class Peekable:
    def __init__(self, source):
        self._source = iter(source)
        self._buffer = []
        self._done = False

    def __iter__(self):
        return self

    def _fill(self):
        if not self._buffer and not self._done:
            try:
                value = next(self._source)
            except StopIteration:
                self._done = True
            else:
                self._buffer.append(value)

    def has_next(self):
        self._fill()
        return bool(self._buffer)

    def peek(self):
        self._fill()
        if not self._buffer:
            raise StopIteration
        return self._buffer[0]

    def __next__(self):
        self._fill()
        if not self._buffer:
            raise StopIteration
        return self._buffer.pop()


class NestedIterator:
    def __init__(self, items):
        self._stack = [iter(items)]

    def __iter__(self):
        return self

    def __next__(self):
        while self._stack:
            try:
                item = next(self._stack[-1])
            except StopIteration:
                self._stack.pop()
                continue
            if isinstance(item, (list, tuple)):
                self._stack.append(iter(item))
            else:
                return item
        raise StopIteration


def take(source, count):
    if type(count) is not int:
        raise TypeError('count must be an integer')
    if count < 0:
        raise ValueError('count must be nonnegative')
    iterator = iter(source)

    def generate():
        for _ in range(count):
            try:
                value = next(iterator)
            except StopIteration:
                return
            yield value

    return generate()

paragraphs = Snapshot(['cover', 'body'])
assert list(paragraphs) == list(paragraphs) == ['cover', 'body']
reader = Peekable(NestedIterator([1, [], [2, [3]], 4]))
assert reader.peek() == 1
assert list(take(reader, 2)) == [1, 2]
assert list(reader) == [3, 4]
assert not reader.has_next()
assert list(Peekable([None, False, 0])) == [None, False, 0]
```

## Closing thought

An iterator is a promise about state movement, not merely an object accepted by a loop. Specify what advances, what remains buffered, when exhaustion becomes final, and who owns cleanup; then lazy composition becomes something the reader can reason about rather than guess.

## Appendix: consumption and state verification

Run this block after the complete reference. `CountingIterator` records every advancement attempt, including the terminal one. This makes lookahead and bounded-consumption promises observable. Nested inputs are compared with a small recursive oracle; the iterative implementation is separately exercised beyond ordinary recursive depth.

```python
from itertools import product


class CountingIterator:
    def __init__(self, values):
        self._values = iter(values)
        self.calls = 0

    def __iter__(self):
        return self

    def __next__(self):
        self.calls += 1
        return next(self._values)


def result_of(operation):
    try:
        return ('value', operation())
    except StopIteration:
        return ('end',)


peek_sequences = 0
for values in ([], [None], [0, False, 'body']):
    for length in range(7):
        for operations in product(('peek', 'next', 'has_next'), repeat=length):
            peek_sequences += 1
            source = CountingIterator(values)
            reader = Peekable(source)
            position = 0
            furthest_observed = 0
            assert source.calls == 0
            for operation in operations:
                if position < len(values):
                    furthest_observed = max(furthest_observed, position + 1)
                    expected = ('value', True if operation == 'has_next' else values[position])
                else:
                    furthest_observed = len(values) + 1
                    expected = ('value', False) if operation == 'has_next' else ('end',)
                if operation == 'next':
                    actual = result_of(lambda: next(reader))
                    if position < len(values):
                        position += 1
                else:
                    actual = result_of(getattr(reader, operation))
                assert actual == expected
                assert source.calls == furthest_observed
                assert len(reader._buffer) <= 1

nested_cases = 0

def flatten_oracle(items):
    answer = []
    for item in items:
        if isinstance(item, (list, tuple)):
            answer.extend(flatten_oracle(item))
        else:
            answer.append(item)
    return answer

options = (None, 0, 'body', [], [1, []], (2, [3]))
for length in range(5):
    for items in product(options, repeat=length):
        nested_cases += 1
        cursor = NestedIterator(items)
        assert iter(cursor) is cursor
        assert list(cursor) == flatten_oracle(items)
        assert result_of(lambda: next(cursor)) == ('end',)
        assert result_of(lambda: next(cursor)) == ('end',)

deep = [7]
for _ in range(3000):
    deep = [deep]
assert list(NestedIterator(deep)) == [7]

prefix_cases = 0
for size in range(8):
    for count in range(10):
        prefix_cases += 1
        source = CountingIterator(range(size))
        prefix = take(source, count)
        assert source.calls == 0
        assert list(prefix) == list(range(size))[:count]
        expected_calls = count if count <= size else size + 1
        assert source.calls == expected_calls
        assert result_of(lambda: next(prefix)) == ('end',)
        assert source.calls == expected_calls

snapshot = Snapshot([None, 1, 2])
a, b = iter(snapshot), iter(snapshot)
assert next(a) is None and next(b) is None
assert next(a) == 1
assert list(b) == [1, 2] and list(a) == [2]
assert list(snapshot) == [None, 1, 2]
payload = []
snapshot = Snapshot([payload])
payload.append('shared')
assert next(iter(snapshot)) is payload

for bad, error_type in ((-1, ValueError), (True, TypeError), (1.5, TypeError)):
    try:
        take([], bad)
    except error_type:
        pass
    else:
        raise AssertionError('invalid count was not rejected immediately')

class FailThenValue:
    def __init__(self):
        self.calls = 0

    def __iter__(self):
        return self

    def __next__(self):
        self.calls += 1
        if self.calls == 1:
            raise ValueError('source failure')
        if self.calls == 2:
            return None
        raise StopIteration

reader = Peekable(FailThenValue())
try:
    reader.peek()
except ValueError as error:
    assert str(error) == 'source failure'
else:
    raise AssertionError('source error was hidden')
assert next(reader) is None
assert not reader.has_next()
marker = object()
reader = Peekable([False, 0, marker])
assert reader.peek() is False and next(reader) is False
assert type(next(reader)) is int
assert next(reader) is marker
assert result_of(lambda: next(reader)) == ('end',)

prefix = take(FailThenValue(), 2)
try:
    next(prefix)
except ValueError as error:
    assert str(error) == 'source failure'
else:
    raise AssertionError('generator hid source error')
assert result_of(lambda: next(prefix)) == ('end',)

assert result_of(lambda: next(a)) == ('end',)
assert result_of(lambda: next(a)) == ('end',)
print(f'{peek_sequences} lookahead sequences; {nested_cases} nested inputs; '
      f'{prefix_cases} bounded-prefix cases; depth-3000 traversal passed')
```

These checks cover partial reads, false-valued payloads, repeated exhaustion, source-error propagation, independent snapshot cursors, shallow identity, and immediate count validation. The oracle's recursive list construction is test-only; it is not the traversal implementation. No file descriptor, remote API, async adapter, concurrent consumer, or memory benchmark was tested.

## Sources

- Python 3.13 documentation, [Built-in Types: Iterator Types](https://docs.python.org/3.13/library/stdtypes.html#iterator-types), and [Built-in Functions: `iter`](https://docs.python.org/3.13/library/functions.html#iter) and [`next`](https://docs.python.org/3.13/library/functions.html#next). Support the iterable/iterator protocol, permanent exhaustion, cursor acquisition, and advancement behavior.
- Python 3.13 language reference, [Yield Expressions](https://docs.python.org/3.13/reference/expressions.html#yield-expressions), and [PEP 479: Change StopIteration handling inside generators](https://peps.python.org/pep-0479/), created November 15, 2014, fully applicable in Python 3.13. Support suspended generator execution, completion and close behavior, and conversion of accidentally escaping `StopIteration` to `RuntimeError`.
- Python 3.13 documentation, [`itertools.tee`](https://docs.python.org/3.13/library/itertools.html#itertools.tee). Supports shared-source consumers, potential buffering growth, and the documented lack of thread safety.
- Python 3.13 documentation, [`contextlib.closing`](https://docs.python.org/3.13/library/contextlib.html#contextlib.closing). Supports deterministic `close()` at the explicit ownership boundary used in the lifecycle experiment.

Verification: all seven guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. Checks covered 3,279 lookahead-operation sequences, 1,555 nested inputs, 80 bounded-prefix cases, and an explicit depth-3,000 traversal. Upstream advancement counts, false-valued and opaque payload identity, repeated exhaustion, independent snapshot cursors, shallow references, immediate invalid-count errors, and source-error propagation were checked. The generator lifecycle experiment verified explicit closing after partial consumption, and the PEP 479 experiment verified the expected error conversion. All seven source URLs returned HTTP 200 and documentation fragment anchors were checked. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All eighteen QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No external file descriptor, remote API, async integration, concurrent consumer, or memory benchmark was exercised; the resource experiment used an event log.

Verified on: 2026-12-09
