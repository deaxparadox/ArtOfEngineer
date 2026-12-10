<a id="topic-2-1-10"></a>

# 2.1.10 Write timing, retry, and caching decorators from scratch

A document loader needs three improvements: report how long a call takes, survive a brief upstream failure, and avoid repeating a stable lookup. Each sounds like a small wrapper. Combined carelessly, they can hide failures, duplicate an external action, return another tenant's data, or measure a different interval from the one the engineer intended.

The challenge is not placing three at signs above a function. It is specifying what each layer observes, what state it retains, and which behavior it is allowed to change. We will construct small synchronous implementations, then test their boundaries without real waiting or fabricated performance results.

**Scope:** [study unit 2.1.10](README.md#topic-2-1-10), elapsed-call timing, bounded exception-based retries with capped randomized delays, bounded function-result caching, composition, and focused verification. Prerequisites are [2.1.8 Decorator factories](QA-2.1.8-decorators-and-closures.md#topic-2-1-8), [2.1.9 Metadata preservation](QA-2.1.9-preserve-decorator-metadata-with-functools-wraps.md#topic-2-1-9), [2.1.4 Key equality](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4), and [1.3.1 LRU caches](QA-1.3.1-lru-cache.md#topic-1-3-1). We reuse `OrderedDict` for recency rather than repeat its linked-structure derivation. Runtime annotation checking belongs to 2.1.11.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11. Guided Python examples are independent. The complete reference contains all three implementations; appendix checks run after that block. Inputs and retained cache values are ordinary objects under the stated contracts. Calls are synchronous, sequential, and nonreentrant; no callback mutates these wrappers during an active call. Async functions, generators, concurrent consumers, persistent caches, and remote retries are not implemented. Document-service scenarios are hypothetical.

## 2.1.10.1 Measure an interval before calling it a performance result

For elapsed duration, subtract two readings from a clock intended for measuring intervals. `time.perf_counter_ns()` returns integer nanoseconds—a nanosecond is one billionth of a second. The integer representation avoids floating-point precision loss in the readings; it does not promise one-nanosecond physical accuracy. The counter's origin is unspecified, so differences are meaningful while the raw value is not a calendar timestamp.

The measured interval includes waiting during the call, not only CPU execution. A system-clock timestamp used for dates can have a different purpose; use the performance counter for this interval. Clock resolution, scheduling, input, cache state, and measurement overhead still affect any real experiment.

First construct a timing decorator around one ordinary call:

```python
from functools import wraps
from time import perf_counter_ns


def timed(sink, *, clock=perf_counter_ns):
    def decorate(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            started = clock()
            try:
                return function(*args, **kwargs)
            finally:
                sink(function.__qualname__, clock() - started)
        return wrapper
    return decorate

samples = []
readings = iter([100, 145])

@timed(lambda name, elapsed: samples.append(elapsed),
       clock=lambda: next(readings))
def load():
    return "document"

assert load() == "document"
assert samples == [45]
```

`sink` is a callback accepting the operation name and elapsed nanoseconds. The first clock reading establishes the start. Python evaluates the wrapped call's return value, then executes `finally` before returning that value to the caller. If the call raises, `finally` still attempts to record the interval before the exception propagates.

The readings 100 and 145 are controlled test inputs, not a measured 45-nanosecond load time. Replacing the clock lets the test prove subtraction and control flow without depending on scheduling noise. The measured region excludes the sink's own execution and includes the wrapped call plus surrounding measurement overhead.

This simple timer assumes clock and sink calls succeed. If the sink raises in `finally`, its exception can replace a successful return or become the outward failure while an original exception is already propagating. A production metrics policy must decide whether to fail, drop, or separately report telemetry failures. Silently claiming transparent error preservation would be incorrect for this implementation.

**Try it:** a function raises `ValueError`. Should the timer record zero because it did not return successfully?

**Answer:** no. An unsuccessful call still occupied an interval. The timer attempts its second reading and recording on the exception path too. Whether the callback should additionally record a success/failure label is a separate metric-schema decision.

## 2.1.10.2 Retry an eligible failure without changing the stopping rule

A **retry** is another attempt at the same logical operation after a failure. A **transient failure** is one that may disappear without changing the request, such as a short-lived connection problem. That is a classification made by the application's failure contract, not something a broad `except Exception` can discover automatically.

Begin with a tiny operation that fails twice, then succeeds. Here `TransientError` is our own exception class representing an explicitly retryable failure. The label does not establish whether a real network action is safe to repeat.

```python
class TransientError(Exception):
    pass


def retry_transient(operation, attempts, sleep):
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except TransientError:
            if attempt == attempts:
                raise
            sleep(0.1)

outcomes = iter([TransientError("one"), TransientError("two"), "ready"])
waits = []

def operation():
    outcome = next(outcomes)
    if isinstance(outcome, Exception):
        raise outcome
    return outcome

assert retry_transient(operation, 3, waits.append) == "ready"
assert waits == [0.1, 0.1]
```

This introductory function assumes `attempts` is already a positive integer. Attempt one fails and requests a wait; attempt two does the same. Attempt three returns ready. The attempt limit includes the initial call, so three attempts permit at most two waits. On the final eligible failure, bare `raise` preserves that exception instead of returning `None` or sleeping pointlessly after the operation has already given up.

Only eligible exceptions enter this handler. A different application error propagates immediately, and a successful false value such as `None` is still a success. The general decorator will preserve these rules while adding configuration validation and forwarding arbitrary arguments.

```text
attempt -> success ----------------------> return result
   |
   v
eligible failure? -- no -----------------> propagate
   | yes
   v
last attempt? ----- yes -----------------> re-raise
   | no
   v
wait -> next attempt
```

This flow bounds attempts. It does not bound time. A single blocking call may never return. An end-to-end deadline needs a remaining-time budget carried into per-attempt I/O timeouts and waits; a synchronous wrapper cannot interrupt arbitrary blocking code merely by counting attempts.

## 2.1.10.3 Separate retry eligibility, repeat safety, and delay policy

A timeout may mean the server did nothing, or that it completed the operation and the response was lost. Repeating a payment or document-creation request can therefore duplicate its effect. An **idempotent** operation has a contract under which repeating the same logical request does not add another effect beyond that intended request. A stable request identifier is useful only if the server actually enforces the corresponding deduplication policy.

The AWS Builders' Library discussion of timeouts, retries, and jitter distinguishes transient recovery from the danger of repeated side effects and extra load. We use that documented reasoning, not an invented outage story. Retry eligibility and repeat safety remain the caller's responsibility here; selecting an exception class does not supply server-side idempotency.

For repeated failures, **backoff** increases the delay between attempts. Our cap begins at `base_delay`, doubles after each wait, and stops growing at `max_delay`. **Jitter** randomizes the actual delay to reduce synchronized retries by many clients. We choose a random delay from zero up to the current cap; this policy is often called full jitter.

With illustrative caps 0.1, 0.2, and 0.4 seconds, the waits are selected from those respective ranges. They are not necessarily exactly those numbers. The test reference injects a selector that always chooses the upper endpoint so the expected schedule is reproducible. That tests cap progression, not the statistical distribution of the random generator.

Keep retry state local to each invocation: a new call starts again at the base cap. Do not retain the current delay in the factory's shared state unless calls intentionally share a retry budget. Repeated layers can multiply attempts: three attempts in a caller and three in its client can cause up to nine downstream calls in the failure case. That arithmetic is a composition consequence, not a measurement.

The reference accepts only a nonempty tuple of exception classes derived from `Exception`. It rejects termination-level classes such as `KeyboardInterrupt`. Configuration accepts finite nonnegative delays with the maximum at least the base, and positive ordinary integer attempt counts. The supplied clock, sleep, sink, and random-selector callbacks are dependencies with trusted behavior; their own failures are not treated as upstream retryable failures. In particular, `choose(low, high)` must return a finite delay within the supplied range, and `sleep` accepts seconds. Finite configuration validation does not promise that every platform can sleep for every representable float; runtime callback failures propagate.

## 2.1.10.4 Cache stable answers under an explicit key policy

**Memoization** caches a function's successful result under a key derived from its inputs. The function must return an answer appropriate for reuse under that key. If it reads changing external state, include a version in the key or choose an invalidation policy; a decorator cannot infer freshness from equal arguments.

For this teaching implementation, allow only ordinary strings, bytes, integers, Booleans, and `None` as argument values. Restricting the domain avoids pretending a universal serialization or freezing rule is obvious. Each key includes the immediate value's type, so integer one and Boolean true remain distinct despite their numeric equality. Keyword names and their supplied order are retained, because a function accepting `**kwargs` can observe that order.

```python
def scalar_key(args, kwargs):
    allowed = (str, bytes, int, bool, type(None))
    values = args + tuple(kwargs.values())
    if any(type(value) not in allowed for value in values):
        raise TypeError("cache arguments must be supported scalar values")
    positional = tuple((type(value), value) for value in args)
    named = tuple((name, type(value), value) for name, value in kwargs.items())
    return positional, named

assert scalar_key((1,), {}) != scalar_key((True,), {})
assert scalar_key(("A",), {}) != scalar_key((), {"document": "A"})
assert scalar_key((), {"a": 1, "b": 2}) != scalar_key((), {"b": 2, "a": 1})
```

This key describes the supplied call form. It does not canonicalize a positional argument and an equivalent named argument, or fill in omitted defaults. Those forms may occupy different entries. This may miss reuse opportunities, but preserves the distinctions the stated function contract can observe. Normalizing with signature binding is a possible extension, provided that it matches the function's actual semantics.

Once the key is chosen, reuse [1.3.1's LRU mechanism](QA-1.3.1-lru-cache.md#topic-1-3-1). LRU means least recently used: a successful hit moves its entry to the newest end; a successful miss inserts there and evicts the oldest entry if capacity is exceeded. With capacity two, calls A, B, A, C leave A and C, because the second A makes B oldest. Failures produce no stored result.

Do not use `if cache.get(key)` to detect a hit. Cached `None`, zero, or false are valid results, so truth testing would execute the function again. Check membership separately. Returned mutable objects are retained and returned by reference; reuse does not create a fresh copy.

The cache exposes `cache_clear()` for explicit invalidation. Capacity zero still validates the narrow key domain but stores no results. Capacity counts entries, not bytes: two enormous results can still be enormous. There is no expiration timer or automatic external-state invalidation.

**Try it:** a document loader receives only document ID, but its answer depends on the current tenant and model version. Is a bounded LRU cache enough to make reuse correct?

**Answer:** no. The key omits distinctions affecting the answer. Pass the required scope and version explicitly, or use a different cache boundary. Eviction manages retention; it cannot repair an incorrect identity contract or enforce authorization.

## 2.1.10.5 Complete runnable implementations

The following reference assembles the mechanisms already developed. `timed` uses `finally`. `retry_on` creates a fresh cap per call, retries only its configured exceptions, and stops before sleeping after the last failure. `memoize` creates a separate ordered store for each decorated function, even when one factory is reused.

`finite_delay` converts permitted numeric delay inputs to finite floats and rejects Booleans, infinities, and invalid values. Factory validation runs at construction, before target calls. Each nested wrapper uses `wraps` for the metadata contract taught in 2.1.9. Helper attributes such as `cache_clear` are attached after metadata copying so an original attribute cannot overwrite that helper during decoration.

Save this block as `decorator_policies.py`. Append the verification block later on this page, then run `python3 decorator_policies.py`. There are no third-party dependencies.

```python
from collections import OrderedDict
from functools import wraps
from math import isfinite
from random import uniform
from time import perf_counter_ns, sleep as real_sleep


def timed(sink, *, clock=perf_counter_ns):
    if not callable(sink) or not callable(clock):
        raise TypeError("sink and clock must be callable")

    def decorate(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            started = clock()
            try:
                return function(*args, **kwargs)
            finally:
                sink(function.__qualname__, clock() - started)
        return wrapper
    return decorate


def finite_delay(value):
    if type(value) not in (int, float):
        raise TypeError("delays must be ordinary numbers")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError("delay must be finite") from error
    if not isfinite(result) or result < 0:
        raise ValueError("delay must be finite and nonnegative")
    return result


def retry_on(exceptions, *, attempts=3, base_delay=0.1, max_delay=1.0,
             sleep=real_sleep, choose=uniform):
    if type(attempts) is not int:
        raise TypeError("attempts must be an integer")
    if attempts < 1:
        raise ValueError("attempts must be positive")
    if type(exceptions) is not tuple or not exceptions:
        raise TypeError("exceptions must be a nonempty tuple of classes")
    if any(not isinstance(cls, type) or not issubclass(cls, Exception)
           for cls in exceptions):
        raise TypeError("retry classes must derive from Exception")
    base = finite_delay(base_delay)
    maximum = finite_delay(max_delay)
    if maximum < base:
        raise ValueError("maximum delay must be at least the base delay")
    if not callable(sleep) or not callable(choose):
        raise TypeError("sleep and choose must be callable")

    def decorate(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            cap = base
            for attempt in range(1, attempts + 1):
                try:
                    return function(*args, **kwargs)
                except exceptions:
                    if attempt == attempts:
                        raise
                    sleep(choose(0.0, cap))
                    cap = min(maximum, cap * 2)
        return wrapper
    return decorate


def scalar_key(args, kwargs):
    allowed = (str, bytes, int, bool, type(None))
    values = args + tuple(kwargs.values())
    if any(type(value) not in allowed for value in values):
        raise TypeError("cache arguments must be supported scalar values")
    positional = tuple((type(value), value) for value in args)
    named = tuple((name, type(value), value) for name, value in kwargs.items())
    return positional, named


def memoize(maxsize=128):
    if type(maxsize) is not int:
        raise TypeError("maxsize must be an integer")
    if maxsize < 0:
        raise ValueError("maxsize must be nonnegative")

    def decorate(function):
        cache = OrderedDict()

        @wraps(function)
        def wrapper(*args, **kwargs):
            key = scalar_key(args, kwargs)
            if key in cache:
                cache.move_to_end(key)
                return cache[key]
            result = function(*args, **kwargs)
            if maxsize:
                cache[key] = result
                cache.move_to_end(key)
                if len(cache) > maxsize:
                    cache.popitem(last=False)
            return result

        wrapper.cache_clear = cache.clear
        return wrapper
    return decorate
```

Follow the successful cache miss in code: construct the key, observe absence, invoke the function, then insert the returned object. If invocation raises, execution never reaches insertion. On a hit, no target invocation occurs; recency changes before returning the retained object. Clearing affects subsequent calls, not references already handed to consumers.

Each wrapper adds work. Timing makes clock and sink calls. Retrying retains fixed control state but can multiply target cost and waiting. Caching constructs a key proportional to supplied argument count and hashes its contents, then performs expected constant container work under ordinary distribution; long strings and bytes still have their own hashing/equality costs. Retained storage depends on entry capacity and retained argument/result sizes. These are cost models, not benchmark measurements.

## 2.1.10.6 Decide what each layer should observe

Consider an immutable document revision fetched by an explicitly versioned and scoped key. The first attempt fails, the next succeeds, and a later identical request can reuse the successful value. Place timing outside retry to measure the whole logical call, including retry waits. Place timing inside retry to observe individual attempts instead.

```text
timer -> retry -> loader
one recorded interval includes calls and intervening waits

retry -> timer -> loader
one recorded interval per attempt; waits are outside timer
```

Similarly, `timer(cache(loader))` times hits and misses, whereas `cache(timer(loader))` times only cache misses. Neither placement is universally right: one measures caller-visible wrapper work, the other measures work that actually reaches the target. An outer cache can suppress inner metrics entirely on a hit.

The complete composition test uses `timer(retry(cache(loader)))`. First call: cache miss, transient failure, wait, another miss, successful insertion, outer timing event. Second call: cache hit, no loader execution, another outer timing event. Because failures are not cached, the second attempt does not mistake the first failure for an answer.

No arrangement makes unsafe side effects safe to repeat. The toy loader's failure happens before it returns a value; a real remote timeout can conceal a committed change. Likewise, the timer's sink could fail after the loader succeeded; if an outer retry treats that sink failure as retryable, it can repeat completed target work. Classification must account for the layer that produced the failure, not merely its exception class name.

Choose one owner for retries where possible and understand retries already built into clients. Bound retry traffic and consider the remaining deadline before starting another attempt. This implementation supplies neither a global retry budget nor a network timeout, and its attempt limit should not be described as an end-to-end latency guarantee.

## 2.1.10.7 Know where the teaching implementations stop

All three decorators assume ordinary synchronous calls. Timing creation of a coroutine or generator is different from timing its eventual execution. Caching either object can reuse an already-consumed execution object rather than a stable completed answer. Sleeping synchronously also blocks the calling thread. Supporting asynchronous work requires different wrappers, asynchronous waiting, and explicit cancellation/cleanup tests.

The cache is process-local and lacks synchronization. It does not provide **single-flight loading**, where simultaneous misses for one key share one in-progress operation. Even the standard `functools.lru_cache`, which documents coherent internal state across threads, can execute the underlying function more than once for concurrent misses. That documented library guarantee must not be attributed to this custom implementation.

Prefer the standard library cache when its behavior fits. Prefer a maintained client or retry library when you need protocol-aware response handling, deadlines, cancellation, shared budgets, or richer observability. Writing these mechanisms establishes understanding; it does not make every resulting teaching wrapper the best dependency for a deployed service.

**Independent exercise:** a defaulted parameter allows `load("A")` and `load("A", revision=1)` to mean the same thing. Our key treats them differently. How would you investigate canonicalization without accidentally merging meaningful distinctions?

**Solution:** inspect the target signature, bind each call to named parameters, and consider applying defaults before constructing a key. Then state which distinctions the target can observe: variadic keyword order, scalar type, tenant scope, version, and mutable inputs all matter. Test proposed equal keys against those semantics. Merely sorting keyword items or using `repr(arguments)` is not a general correctness argument.

A wrapper's promise is defined by what it measures, repeats, or retains. Make those three verbs precise, then trace their composition; the decorator syntax should be the least surprising part of the design.

## 2.1.10.8 Appendix: deterministic verification

Append this block after the complete implementations. `upper` deliberately selects each delay cap, and fake clock readings are illustrative test inputs. No real sleeping, provider calls, or performance measurements occur. The tests count actual target executions and inspect retention behavior instead of claiming speedups.

```python
import unittest


class TransientError(Exception):
    pass


def upper(low, high):
    return high


class PolicyTests(unittest.TestCase):
    def test_timing_success_and_failure(self):
        samples = []
        readings = iter([10, 25, 30, 50])
        decorate = timed(lambda name, elapsed: samples.append(elapsed),
                         clock=lambda: next(readings))
        payload = []
        self.assertIs(decorate(lambda: payload)(), payload)
        failure = ValueError("bad")

        @decorate
        def broken():
            raise failure

        with self.assertRaises(ValueError) as caught:
            broken()
        self.assertIs(caught.exception, failure)
        self.assertEqual(samples, [15, 20])

    def test_timing_sink_failure_can_replace_success(self):
        readings = iter([0, 1])

        def failed_sink(name, elapsed):
            raise RuntimeError("metrics unavailable")

        operation = timed(failed_sink, clock=lambda: next(readings))(lambda: 7)
        with self.assertRaisesRegex(RuntimeError, "metrics unavailable"):
            operation()

    def test_retry_success_backoff_cap_and_reset(self):
        calls, waits = [], []

        @retry_on((TransientError,), attempts=4, base_delay=0.1,
                  max_delay=0.2, sleep=waits.append, choose=upper)
        def operation():
            calls.append(1)
            if len(calls) % 4:
                raise TransientError("not yet")
            return None

        self.assertIsNone(operation())
        self.assertIsNone(operation())
        self.assertEqual(len(calls), 8)
        self.assertEqual(waits, [0.1, 0.2, 0.2, 0.1, 0.2, 0.2])

    def test_final_retry_preserves_exception_and_does_not_sleep_after(self):
        calls, waits = [], []
        failure = TransientError("down")

        @retry_on((TransientError,), attempts=2, sleep=waits.append, choose=upper)
        def operation():
            calls.append(1)
            raise failure

        with self.assertRaises(TransientError) as caught:
            operation()
        self.assertIs(caught.exception, failure)
        self.assertEqual(len(calls), 2)
        self.assertEqual(waits, [0.1])

    def test_ineligible_error_is_not_retried(self):
        calls, waits = [], []

        @retry_on((TransientError,), sleep=waits.append, choose=upper)
        def operation():
            calls.append(1)
            raise ValueError("permanent")

        with self.assertRaises(ValueError):
            operation()
        self.assertEqual(calls, [1])
        self.assertEqual(waits, [])

    def test_cache_lru_none_and_clear(self):
        calls = []

        @memoize(2)
        def operation(key):
            calls.append(key)
            return None

        for key in ["A", "B", "A", "C", "B"]:
            self.assertIsNone(operation(key))
        self.assertEqual(calls, ["A", "B", "C", "B"])
        operation.cache_clear()
        operation("B")
        self.assertEqual(calls, ["A", "B", "C", "B", "B"])

    def test_cache_key_domain_type_and_call_form(self):
        calls = []

        @memoize(8)
        def operation(value=1):
            calls.append((type(value), value))
            return type(value).__name__

        self.assertEqual(operation(1), "int")
        self.assertEqual(operation(True), "bool")
        self.assertEqual(operation(value=1), "int")
        self.assertEqual(operation(1), "int")
        self.assertEqual(len(calls), 3)
        with self.assertRaises(TypeError):
            operation([])
        self.assertEqual(len(calls), 3)
        self.assertNotEqual(scalar_key((), {"a": 1, "b": 2}),
                            scalar_key((), {"b": 2, "a": 1}))

    def test_cache_errors_zero_capacity_and_shared_results(self):
        attempts = []

        @memoize(2)
        def broken(key):
            attempts.append(key)
            raise ValueError("failure")

        for _ in range(2):
            with self.assertRaises(ValueError):
                broken("A")
        self.assertEqual(attempts, ["A", "A"])
        builds = []

        @memoize(0)
        def uncached(key):
            builds.append(key)
            return []

        self.assertIsNot(uncached("A"), uncached("A"))
        self.assertEqual(builds, ["A", "A"])
        cached = memoize(1)(lambda key: [])
        payload = cached("A")
        payload.append("changed")
        self.assertIs(cached("A"), payload)
        self.assertEqual(cached("A"), ["changed"])

    def test_composed_call_and_cache_hit(self):
        calls, waits, samples = [], [], []
        readings = iter([0, 100, 100, 105])

        @timed(lambda name, elapsed: samples.append(elapsed),
               clock=lambda: next(readings))
        @retry_on((TransientError,), sleep=waits.append, choose=upper)
        @memoize(2)
        def load(tenant, document, revision):
            calls.append((tenant, document, revision))
            if len(calls) == 1:
                raise TransientError("brief failure")
            return "immutable revision text"

        self.assertEqual(load("T", "A", 1), "immutable revision text")
        self.assertEqual(load("T", "A", 1), "immutable revision text")
        self.assertEqual(len(calls), 2)
        self.assertEqual(waits, [0.1])
        self.assertEqual(samples, [100, 5])
        self.assertEqual(load.__name__, "load")

    def test_configuration_is_rejected_early(self):
        for value, error in [(True, TypeError), (0, ValueError)]:
            with self.assertRaises(error):
                retry_on((TransientError,), attempts=value)
        for classes in [(), (KeyboardInterrupt,), (42,)]:
            with self.assertRaises(TypeError):
                retry_on(classes)
        for delay in [-1, float("inf"), float("nan")]:
            with self.assertRaises(ValueError):
                retry_on((TransientError,), base_delay=delay)
        with self.assertRaises(TypeError):
            retry_on((TransientError,), base_delay=True)
        with self.assertRaises(ValueError):
            retry_on((TransientError,), base_delay=1, max_delay=0.5)
        with self.assertRaises(ValueError):
            memoize(-1)
        with self.assertRaises(TypeError):
            memoize(True)
        with self.assertRaises(TypeError):
            timed(None)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports ten tests and `OK`. These checks exercise outcome paths, final-failure behavior, delay reset, recency updates, successful `None` retention, key distinctions, exception nonretention, capacity zero, shared results, explicit clearing, and three-layer composition. Fake durations are not evidence that a cache hit takes five nanoseconds, and requested sleeps are not measured elapsed waiting.

## Sources

- Python Software Foundation, [Python 3.13: `time.perf_counter_ns`](https://docs.python.org/3.13/library/time.html#time.perf_counter_ns), with `perf_counter` and `sleep`. Supports interval-counter behavior, nanosecond representation, inclusion of sleep in elapsed measurement, unspecified origin, and qualifications on requested sleep duration.
- Python Software Foundation, [Python 3.13: `functools.lru_cache`](https://docs.python.org/3.13/library/functools.html#functools.lru_cache), with `wraps`. Supports metadata preservation, standard caching alternatives, retained arguments/results, call-form distinctions, concurrent-miss limitations, and restrictions on caching deferred execution objects. The custom cache's narrow scalar key policy is specified by this lesson, not attributed to the library.
- Python Software Foundation, [Python 3.13: OrderedDict objects](https://docs.python.org/3.13/library/collections.html#collections.OrderedDict). Supports recency movement with `move_to_end` and oldest-entry removal with `popitem(last=False)`.
- AWS Builders' Library, [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/), published December 5, 2019. First-party engineering reasoning supporting side-effect ambiguity after timeout, idempotency requirements, bounded backoff, randomized delays, and retry-load amplification. No company incident or benchmark is invented here.
- Python Software Foundation, [Python 3.13: `random.uniform`](https://docs.python.org/3.13/library/random.html#random.uniform). Supports the uniform delay selector; floating-point endpoint behavior is documented. Test selectors are controlled dependencies rather than random-distribution measurements.

- Marc Brooker, AWS Architecture Blog, [Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/), published March 4, 2015. Supports the capped exponential-backoff mechanism and the named full-jitter alternative. Its simulation results are not reported as measurements of this implementation.

Verification performed on CPython 3.13.11: all three independent guided examples executed successfully, and the complete implementation plus appendix passed ten unit tests. Checks covered elapsed subtraction on success and failure, sink-failure propagation, retry eligibility, final exception identity, no final sleep, capped delay progression and per-call reset, cached None results, recency and eviction, explicit clearing, typed scalar key distinctions, unsupported inputs, nonretention of errors, capacity zero, shared mutable results, early configuration validation, metadata, and timer/retry/cache composition. Fake clock readings and captured sleep requests were used; no real performance result is inferred. All six source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 43 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No real waiting, random-distribution measurement, network request, server idempotency behavior, deadline implementation, concurrent execution, asynchronous integration, or throughput/memory benchmark was tested.

Verified on: 2026-12-09
