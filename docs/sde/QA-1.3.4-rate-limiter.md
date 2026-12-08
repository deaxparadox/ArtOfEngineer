<a id="topic-1-3-4"></a>

# 1.3.4 Rate limiter

A document-generation endpoint receives a hundred requests at once. Each request is individually valid, but starting all of them can exhaust the downstream model budget. Counting requests in each calendar minute looks sufficient until callers send one full allowance just before the minute ends and another immediately afterward.

A rate limiter must define what its allowance actually means. “Five per minute” could mean five in each aligned calendar interval, five in every moving minute, or a steady refill rate with a permitted burst. Those are different contracts. We will construct two precise policies and keep their clock, accounting, and concurrency boundaries visible.

**Scope:** only [study unit 1.3.4](README.md#topic-1-3-4): admission-rate policies, an exact sliding-window log, a weighted token bucket, local synchronization, HTTP rejection behavior, and distributed-state limits. Prerequisites are [1.2.3 Queues and deque](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2), and [1.3.1 Cache state and concurrency boundaries](QA-1.3.1-lru-cache.md#topic-1-3-1). Python functions, classes, and integer arithmetic are assumed. Lock and clock behavior needed here is explained before use. All service workloads are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks run in order with assertions enabled. Partial sketches use `text` fences; the complete reference later is self-contained. Each limiter instance represents **one quota identity**, such as one authenticated customer's allowance or one service-wide allowance. Both implementations reject immediately rather than sleeping or queuing. Time is integer nanoseconds from an injected nondecreasing clock; equal readings and an arbitrary signed origin are valid. Defaults use `time.monotonic_ns`. Positive configuration integers and token costs are validated, with Boolean values rejected. The clock must return promptly and must not reenter the same limiter. Allocation-failure recovery is outside these teaching implementations' guarantee.

## 1.3.4.1 Decide what is being limited

A **rate limiter** controls how much work may be admitted over time. **Admission** means permission to begin the accounted work, not proof that it will complete successfully. We charge admitted attempts and do not refund failed or canceled work. A denied attempt consumes no additional request or token allowance.

A concurrency limit answers a different question: how many operations are in progress right now? A **semaphore** is a synchronization mechanism with a limited number of permits; acquiring one occupies a slot until it is released. It can bound concurrent work, but a fast caller can repeatedly acquire and release a slot many times per second. Conversely, an arrival-rate limit can admit several long-running operations that overlap. A backend may need both controls.

```text
incoming request
      |
      v
rate decision ---- denied ---> rejection response
      |
    admitted
      |
      v
concurrency permit -> work -> release permit
```

This flow charges rate allowance before acquiring a work slot. Waiting or failing to acquire that slot does not automatically undo the admission charge. A different ordering can be reasonable, but the accounting contract must describe it rather than assuming the two controls are interchangeable.

A **fixed window** counter groups times into aligned intervals such as `[0,60)` and `[60,120)` seconds and grants up to five requests in each. Five requests at second 59 and five at second 60 obey that rule. They also place ten admissions within a short interval crossing the boundary. This is not an implementation race; it follows from what the counter promises.

An **exact sliding window** instead asks how many admitted request timestamps remain in the most recent duration. For limit `L` and window `W`, our rule at decision time `t` is at most `L` admissions in `(t-W, t]`. The left endpoint is excluded, so a request exactly `W` old has expired. The right endpoint is included, so several requests at the same timestamp still count separately.

**Try it:** limit is two in ten seconds; admissions occurred at seconds zero and one. At second ten, which admission has expired, and may one new request enter?

**Answer:** zero has expired because the window is `(0,10]`. The admission at one remains. There is one available slot, so a request at ten may enter. Using `<` instead of `<=` when removing the cutoff would enforce a different boundary.

## 1.3.4.2 Save only admitted timestamps still in the window

A simple baseline retains all historical admissions and scans them for every decision. A deque improves that representation because decisions are processed in nondecreasing time order. The oldest admission is at the left; expired entries form a removable prefix. Rejected requests are never appended.

For two admissions in ten seconds, trace these decisions:

```text
time   deque after expiry    decision    deque afterward
0      []                    admit       [0]
0      [0]                   admit       [0,0]
0      [0,0]                 deny        [0,0]
9      [0,0]                 deny        [0,0]
10     []                    admit       [10]
```

The duplicate zero timestamps represent distinct admitted requests. At nine, the oldest slot becomes reusable in one second. At ten, both old admissions expire together. A denial must not append its timestamp, or repeated denied retries would create an unintended penalty history.

The partial decision is:

```text
remove every timestamp <= now - window
if retained count < limit:
    append now and admit
else:
    deny until oldest timestamp + window
```

The retry delay is evidence about the current state, not a reservation. If another caller uses the next available slot first, a later retry can still be denied.

### Read a clock suitable for elapsed time

A wall clock describes civil time and may be adjusted. A **monotonic clock** supplies readings that do not go backwards; only differences between readings have a defined elapsed-time meaning. `monotonic_ns()` returns an integer number of nanoseconds, avoiding floating-point timestamp rounding. A nanosecond is one billionth of a second; integer nanosecond units do not promise that the physical clock resolves every nanosecond.

We inject the clock so tests can control time without sleeping. `FakeClock` is test support, not a substitute for the default production clock. The helper rejects malformed or regressing readings before limiter state is modified.

```python
from collections import deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic_ns

SECOND = 1_000_000_000


def positive_integer(name, value):
    if type(value) is not int:
        raise TypeError(f'{name} must be an integer')
    if value <= 0:
        raise ValueError(f'{name} must be positive')
    return value


def read_time(clock, previous):
    now = clock()
    if type(now) is not int:
        raise TypeError('clock must return integer nanoseconds')
    if previous is not None and now < previous:
        raise ValueError('clock must not move backwards')
    return now


@dataclass(frozen=True)
class Decision:
    allowed: bool
    retry_after_ns: int


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now
```

`@dataclass` creates a small record with the named fields; `frozen=True` prevents ordinary reassignment of those fields. The annotations identify a Boolean decision and an integer delay; the algorithms below are responsible for constructing valid values. Allowed decisions carry zero delay. Denied decisions carry a positive delay for the same request, assuming no intervening consumption.

`__call__` makes the fake clock callable, so the same `clock()` expression works with either clock. The fake permits a test to set an invalid value deliberately; `read_time`, not the fake, checks the limiter's clock contract.

### Keep checking and consuming indivisible to local callers

With one remaining slot, two threads could both read the old count and both append. A **lock** provides mutual exclusion: while one caller owns it, another cannot enter the protected block. Protect clock sampling, expiry, checking, and consumption together. This gives each decision one serial position in the local object's history.

The `with self._lock:` statement acquires the lock on entry and releases it on exit, including when an exception propagates. We sample the clock **after** acquiring it. Sampling before waiting could let an older reading reach the state after a newer one, even when the underlying clock is correct.

```python
class SlidingWindowLimiter:
    def __init__(self, limit, window_ns, *, clock=monotonic_ns):
        self._limit = positive_integer('limit', limit)
        self._window = positive_integer('window_ns', window_ns)
        self._clock = clock
        self._last = None
        self._events = deque()
        self._lock = Lock()

    def allow(self):
        with self._lock:
            now = read_time(self._clock, self._last)
            self._last = now
            cutoff = now - self._window
            while self._events and self._events[0] <= cutoff:
                self._events.popleft()
            if len(self._events) < self._limit:
                self._events.append(now)
                return Decision(True, 0)
            wait = self._events[0] + self._window - now
            return Decision(False, wait)

clock = FakeClock()
window = SlidingWindowLimiter(2, 10 * SECOND, clock=clock)
assert window.allow() == Decision(True, 0)
assert window.allow() == Decision(True, 0)
assert window.allow() == Decision(False, 10 * SECOND)
clock.now = 9 * SECOND
assert window.allow() == Decision(False, SECOND)
clock.now = 10 * SECOND
assert window.allow() == Decision(True, 0)
```

After expiry, the deque contains exactly the still-relevant admitted timestamps, in nondecreasing order. Admission occurs only while fewer than `limit` remain; appending one preserves the bound. Denials do not add events. Induction over the locked decision order proves the rolling-window guarantee at the sampled decision timestamps. At an intermediate time with no new admission, expiry can only reduce the relevant count.

Each admitted timestamp is appended once and removed at most once. Over `m` attempts, timestamp processing is O(`m`) amortized, excluding lock waiting and numeric-size costs. One attempt can remove up to `L` expired timestamps, so its worst-case cleanup is O(`L`). Retained history is O(`L`), and denial storms do not grow it. This is a one-instance memory bound, not a bound on an unlimited registry of identities.

## 1.3.4.3 A token bucket states a different burst contract

An exact moving-window cap can be too rigid when occasional bursts are acceptable. A **token bucket** holds up to `B` units of permission. It refills at rate `r`; an admitted operation consumes its cost, while an insufficient balance causes denial. The bucket begins full in this lesson. A permission token is an abstract accounting unit, not automatically a language-model token.

Consider capacity three and refill of two tokens per ten seconds. A request costs two tokens. At time zero it succeeds, leaving one. Another cost-two request is denied: one more token requires five seconds. At second three the balance is 1.6, still insufficient; at second five it reaches two and the request can enter.

```text
time   cost   balance before charge   decision   after
0      2      3                       admit      1
0      2      1                       deny       1
3      2      1.6                     deny       1.6
5      2      2                       admit      0
5      1      0                       deny       0
100    3      3, capped               admit      0
100    1      0                       deny       0
```

The decimal balances illustrate exact fractions, not floating-point measurements. At second one hundred, the bucket may have been idle long enough to earn much more than three tokens, but capacity discards that excess. After spending the full bucket, old idle time cannot be spent again.

This differs from “at most two in every ten seconds.” A full bucket permits a burst of three one-token requests immediately, then permits additional work as refill accumulates. For any interval of duration `d`, admitted cost is bounded by `B + r*d`: at most the available starting balance plus newly produced allowance. That bound describes a burst-and-rate envelope, not a fixed rolling count.

### Preserve fractional refill with integer arithmetic

Dropping fractional tokens on every call loses earned credit. With one token per ten seconds and calls once per second, rounding each refill down to zero and advancing the timestamp can prevent any token from appearing. Floating-point balances avoid that particular loss but introduce numerical boundary questions we do not need here.

Let refill be `R` tokens per `P` nanoseconds. Store credit scaled by `P`, so one whole token costs `P` credit units. Each elapsed nanosecond adds exactly `R` credit units. Capacity becomes `B*P`, and a request costing `q` tokens needs `q*P`. All these values are integers.

For two tokens per ten seconds, `P=10*SECOND` and `R=2`. The remaining one token after the first request is `10*SECOND` credit units. Three elapsed seconds add `6*SECOND` units, giving `16*SECOND`, or 1.6 tokens. The missing `4*SECOND` units take `2*SECOND` nanoseconds to produce.

The partial refill and decision are:

```text
credit = min(B * P, old_credit + elapsed_ns * R)
required = cost * P
if credit >= required:
    credit -= required
    admit
else:
    wait_ns = ceil((required - credit) / R)
    deny
```

`ceil` means round up to the next integer. For positive integers, `(missing + R - 1) // R` computes that ceiling without floating point; `//` is integer floor division. Rounding down would sometimes advertise a retry earlier than enough credit exists.

```python
class TokenBucket:
    def __init__(self, capacity, refill_tokens, period_ns, *, clock=monotonic_ns):
        self._capacity = positive_integer('capacity', capacity)
        self._refill = positive_integer('refill_tokens', refill_tokens)
        self._period = positive_integer('period_ns', period_ns)
        self._maximum = self._capacity * self._period
        self._credit = self._maximum
        self._clock = clock
        self._last = read_time(clock, None)
        self._lock = Lock()

    def allow(self, cost=1):
        positive_integer('cost', cost)
        if cost > self._capacity:
            raise ValueError('cost exceeds bucket capacity')
        with self._lock:
            now = read_time(self._clock, self._last)
            elapsed = now - self._last
            credit = min(self._maximum, self._credit + elapsed * self._refill)
            self._last = now
            required = cost * self._period
            if credit >= required:
                self._credit = credit - required
                return Decision(True, 0)
            self._credit = credit
            missing = required - credit
            wait = (missing + self._refill - 1) // self._refill
            return Decision(False, wait)

clock = FakeClock()
bucket = TokenBucket(3, 2, 10 * SECOND, clock=clock)
assert bucket.allow(2) == Decision(True, 0)
assert bucket.allow(2) == Decision(False, 5 * SECOND)
clock.now = 3 * SECOND
assert bucket.allow(2) == Decision(False, 2 * SECOND)
clock.now = 5 * SECOND
assert bucket.allow(2) == Decision(True, 0)
assert bucket.allow() == Decision(False, 5 * SECOND)
clock.now = 100 * SECOND
assert bucket.allow(3) == Decision(True, 0)
assert bucket.allow() == Decision(False, 5 * SECOND)
```

Unlike the window limiter, the bucket samples its initial clock during construction to begin its refill history. Every later attempt samples under the lock and advances `_last`, including a denial. A denial preserves earned credit; advancing time does not discard its fractional remainder. Advancing `_last` even when capacity caps the balance prevents idle time above capacity from being banked for later reuse.

A cost greater than capacity can never fit, even after unlimited waiting. We reject it as an invalid request rather than returning a misleading finite retry delay. Invalid costs are checked before reading the clock or modifying state. Regressing and non-integer clock readings also raise before changing credit or `_last`.

The credit invariant is `0 <= credit <= B*P`. Refill adds exactly elapsed production but caps the result. Admission subtracts a cost only when sufficient; denial subtracts nothing. These transitions establish the invariant and the `B+r*d` envelope under the clock and accounting assumptions. Each call has O(1) state operations and O(1) integer slots, excluding lock waiting; arithmetic cost and retained bits depend on configuration and integer sizes.

**Try it:** capacity is one token, refill is two tokens per three nanoseconds, and the bucket is empty. How long until a one-token request can enter at integer clock readings?

**Answer:** it needs three credit units and earns two per nanosecond, so the delay is `ceil(3/2)=2` nanoseconds. One nanosecond is too early. At two nanoseconds the balance caps at one whole token; extra production above that capacity is discarded.

## 1.3.4.4 Decide what a rejection tells the caller

HTTP, the Hypertext Transfer Protocol used for web requests, provides status **429 Too Many Requests** for a client that has sent too many requests in a given time. RFC 6585 permits a `Retry-After` response field telling the client how long to wait. The protocol does not choose a quota identity or counting algorithm for us.

`Retry-After` can carry an HTTP date or a nonnegative integer number of seconds. Our decisions carry a duration in nanoseconds, so round a denial delay **up** when constructing a seconds value. Never serialize the monotonic reading itself as a calendar timestamp.

```python
denied = Decision(False, SECOND + 1)
retry_seconds = (denied.retry_after_ns + SECOND - 1) // SECOND
assert retry_seconds == 2
```

An illustrative response could contain:

```text
HTTP/1.1 429 Too Many Requests
Retry-After: 2
Content-Type: application/json

{"error": "rate_limit_exceeded"}
```

This is a response-format example, not a running web application. The delay describes when the same cost can next fit the observed state without intervening consumption. It does not reserve capacity or promise success at that time. Clients should avoid synchronized retry bursts; waiting at least the stated delay and adding a bounded random spread can reduce callers arriving together. Any retry still needs the request's application-level safety rules: admission rejection should occur before executing the protected work.

Status **503 Service Unavailable** describes a service temporarily unable to handle a request, for example because of overload or maintenance. It can also carry `Retry-After`. Do not label a broken quota store as proof that the caller exceeded its quota. A service choosing to reject while enforcement is unavailable should communicate that availability failure according to its API contract.

## 1.3.4.5 Local locks do not create a global quota

The implementations lock one in-process object. Several threads sharing that instance serialize expiry/refill, checking, and consumption. The lock does not span separate objects, worker processes, machines, or regions. Creating one “ten per second” instance in each of four independent workers can admit four independent allowances. A guarantee about one quota identity requires all its decisions to share the intended state or a deliberate partition of its budget.

```text
worker A -> shared quota state <- worker B
                    |
                    v
      one check-and-consume decision boundary
```

A shared store needs an **atomic operation**, meaning other participating decisions cannot interleave inside the state transition in a way that observes or spends an intermediate balance. A separate read, comparison, and write is insufficient: two workers can both read the last available unit and both spend it. The local lock illustrates the indivisible region; a remote design needs its own documented serialization mechanism.

Redis documents rate-counter patterns around `INCR`. It also identifies a specific race when a client increments a newly created counter but fails before separately setting its expiry. The counter can remain without the intended cleanup. An atomic server-side operation can group the dependent steps; using a fast counter command alone does not establish the whole limiter contract. This lesson includes no Redis script or deployment, so no cross-process atomicity or failover guarantee is claimed.

The time source must belong to that shared design too. Python's monotonic timestamps have an undefined origin; they are useful for elapsed time on the applicable clock, not portable timestamps to mix across unrelated hosts. Using one store's time can align decisions at that store, but it does not by itself resolve replication, restart, or unavailable-store behavior. Our classes keep all timestamps inside their instance's execution context.

### Identity and cleanup are correctness decisions

Bind a quota identity to trusted authentication or another deliberate rule. An arbitrary request header is not reliable evidence of who owns an allowance. Different API keys, routes, customer organizations, and service-wide budgets may need different policies. IP addresses can group unrelated callers behind one network address, so an IP-based limit is a product choice rather than a universal user identity.

A dictionary of one limiter per identity can grow with distinct identities even though each bucket has bounded state. Cap creation and define cleanup. Unlike a response cache, discarding quota state through LRU eviction can reset an exhausted caller to a fresh allowance. The [cache lesson](QA-1.3.1-lru-cache.md#topic-1-3-1) treats eviction as losing an optimization; here it can remove enforcement history.

For a sliding log, removal is behaviorally safe once every stored admission would have expired, provided deletion and concurrent decisions are coordinated. A token bucket can be recreated full only when its previous state would already have refilled to capacity at that time. Arbitrary short expiration is not equivalent to those conditions. Reloading a process with fresh full buckets also changes enforcement history; choose whether that reset is acceptable.

If the store is unavailable, **fail open** means allowing requests without that enforcement, while **fail closed** means refusing them because enforcement cannot be performed. The first preserves access while losing the quota guarantee; the second preserves the decision not to exceed unverified allowance while reducing availability. A documented bounded local fallback is another policy with its own aggregate allowance, not a silent equivalent to the global state. Decide based on the protected resource and expose the chosen failure behavior.

Several simultaneous quotas need a combined accounting contract. Spending a user's allowance and then discovering that the service-wide budget is exhausted may charge an attempt that never starts. That can be intentional, but all-or-nothing consumption across budgets requires coordination. Two separately correct limiters do not automatically provide that combined transaction.

## 1.3.4.6 Match the unit to backend and GenAI work

| Requirement | Suitable evidence | Important qualification |
| --- | --- | --- |
| At most `L` requests in each aligned interval | Fixed-window counter | Boundary bursts are permitted |
| At most `L` admissions in every moving duration | Exact timestamp log | History and cleanup cost scale with `L` |
| Average allowance with bounded bursts | Token-bucket balance | It is not an exact moving-window count |
| At most `K` operations in progress | Concurrency permits | Fast sequential work can still have high rate |

A request-count policy treats a tiny lookup and an expensive generation as equal. Token costs can model known work units, but choosing that unit is an application decision. Derive the cost from trusted server-side rules or validated work estimates rather than letting an untrusted caller choose a cheaper charge. If actual output-token usage is unknown before generation, an exact pre-admission budget for that final usage is impossible without additional assumptions. One design reserves a bounded estimate or maximum first, then reconciles observed usage according to a separate policy. Refunds, overruns, and cancellation must be specified; the teaching bucket performs none of that reconciliation.

Likewise, an admitted request can create several downstream calls or retries. Limiting only the original request count does not bound those internal attempts unless their fan-out and retry behavior are bounded or separately charged. A rate limit also does not establish fairness among callers waiting on a concurrency permit. The locks here provide mutual exclusion, not a promised acquisition order or an async waiting queue.

The implementations are synchronous and reject promptly after obtaining their lock. They do not hold the lock while work executes. A deployment that needs asynchronous waiting, cancellation, or deadlines should define those behaviors explicitly instead of sleeping inside the state-update lock. A slow injected clock would also extend lock hold time, which is why its prompt-return contract matters.

**Independent exercise:** configure a bucket with capacity five, refill one token per second, and cost three per request. Two requests arrive at the same instant when it is full. Predict both decisions and the earliest retry delay for the denied request. Then explain why making five identical independent instances does not enforce a five-token global burst.

**Solution:** the first request spends three and leaves two. The second is denied until one more token arrives, so its earliest delay is one second with no intervening consumption. Five independent full buckets provide up to twenty-five initial tokens in aggregate, even though each correctly enforces its local capacity. Share state or explicitly partition the intended global budget; identical configuration is not coordination.

## Complete runnable reference

The reference combines the two limiters and their shared support. It includes `FakeClock` for reproducible examples; omitting the `clock` argument selects the monotonic clock. No web framework, Redis server, or earlier code block is required.

```python
from collections import deque
from dataclasses import dataclass
from threading import Lock
from time import monotonic_ns

SECOND = 1_000_000_000


def positive_integer(name, value):
    if type(value) is not int:
        raise TypeError(f'{name} must be an integer')
    if value <= 0:
        raise ValueError(f'{name} must be positive')
    return value


def read_time(clock, previous):
    now = clock()
    if type(now) is not int:
        raise TypeError('clock must return integer nanoseconds')
    if previous is not None and now < previous:
        raise ValueError('clock must not move backwards')
    return now


@dataclass(frozen=True)
class Decision:
    allowed: bool
    retry_after_ns: int


class FakeClock:
    def __init__(self, now=0):
        self.now = now

    def __call__(self):
        return self.now


class SlidingWindowLimiter:
    def __init__(self, limit, window_ns, *, clock=monotonic_ns):
        self._limit = positive_integer('limit', limit)
        self._window = positive_integer('window_ns', window_ns)
        self._clock = clock
        self._last = None
        self._events = deque()
        self._lock = Lock()

    def allow(self):
        with self._lock:
            now = read_time(self._clock, self._last)
            self._last = now
            cutoff = now - self._window
            while self._events and self._events[0] <= cutoff:
                self._events.popleft()
            if len(self._events) < self._limit:
                self._events.append(now)
                return Decision(True, 0)
            wait = self._events[0] + self._window - now
            return Decision(False, wait)


class TokenBucket:
    def __init__(self, capacity, refill_tokens, period_ns, *, clock=monotonic_ns):
        self._capacity = positive_integer('capacity', capacity)
        self._refill = positive_integer('refill_tokens', refill_tokens)
        self._period = positive_integer('period_ns', period_ns)
        self._maximum = self._capacity * self._period
        self._credit = self._maximum
        self._clock = clock
        self._last = read_time(clock, None)
        self._lock = Lock()

    def allow(self, cost=1):
        positive_integer('cost', cost)
        if cost > self._capacity:
            raise ValueError('cost exceeds bucket capacity')
        with self._lock:
            now = read_time(self._clock, self._last)
            elapsed = now - self._last
            credit = min(self._maximum, self._credit + elapsed * self._refill)
            self._last = now
            required = cost * self._period
            if credit >= required:
                self._credit = credit - required
                return Decision(True, 0)
            self._credit = credit
            missing = required - credit
            wait = (missing + self._refill - 1) // self._refill
            return Decision(False, wait)

clock = FakeClock()
window = SlidingWindowLimiter(2, 10 * SECOND, clock=clock)
assert window.allow() == Decision(True, 0)
assert window.allow() == Decision(True, 0)
assert window.allow() == Decision(False, 10 * SECOND)
clock.now = 10 * SECOND
assert window.allow() == Decision(True, 0)
clock = FakeClock()
bucket = TokenBucket(3, 2, 10 * SECOND, clock=clock)
assert bucket.allow(2) == Decision(True, 0)
assert bucket.allow(2) == Decision(False, 5 * SECOND)
clock.now = 5 * SECOND
assert bucket.allow(2) == Decision(True, 0)
```

## Closing thought

A limiter's guarantee comes from the allowance model, its clock, and the exact boundary where checking becomes consumption. Keep those three aligned with the identity and resource being protected; a correct counter in the wrong scope can enforce the wrong promise perfectly.

## Appendix: deterministic and concurrent verification

Run this block after the complete reference. A list-based oracle filters admitted timestamps directly. A separate `Fraction` oracle tracks exact token balances in whole-token units, independently of the implementation's scaled integers. All simulated durations below are nanoseconds, kept tiny to exercise rounding without waiting.

```python
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from itertools import product
from math import ceil

window_sequences = 0
for limit in (1, 2, 3):
    for length in range(7):
        for gaps in product((0, 1, 3), repeat=length):
            window_sequences += 1
            clock = FakeClock(-10)
            limiter = SlidingWindowLimiter(limit, 3, clock=clock)
            history = []
            for gap in gaps:
                clock.now += gap
                history = [t for t in history if t > clock.now - 3]
                if len(history) < limit:
                    expected = Decision(True, 0)
                    history.append(clock.now)
                else:
                    expected = Decision(False, history[0] + 3 - clock.now)
                assert limiter.allow() == expected
                assert list(limiter._events) == history

bucket_sequences = 0
choices = tuple(product((0, 1, 3), (1, 2)))
for capacity, rate, period in ((2, 1, 3), (3, 2, 5)):
    for length in range(6):
        for actions in product(choices, repeat=length):
            bucket_sequences += 1
            clock = FakeClock(-10)
            limiter = TokenBucket(capacity, rate, period, clock=clock)
            balance = Fraction(capacity)
            for gap, cost in actions:
                clock.now += gap
                balance = min(Fraction(capacity), balance + Fraction(gap * rate, period))
                if balance >= cost:
                    balance -= cost
                    expected = Decision(True, 0)
                else:
                    wait = ceil((cost - balance) * Fraction(period, rate))
                    expected = Decision(False, wait)
                assert limiter.allow(cost) == expected
                assert Fraction(limiter._credit, period) == balance
                assert 0 <= limiter._credit <= limiter._maximum

# Many callers share one instance; a constant clock grants no refill.
for limiter in (SlidingWindowLimiter(10, 100, clock=lambda: 0),
                TokenBucket(10, 1, 100, clock=lambda: 0)):
    with ThreadPoolExecutor(max_workers=16) as workers:
        results = list(workers.map(lambda _: limiter.allow(), range(100)))
    assert sum(result.allowed for result in results) == 10
    assert all(result.retry_after_ns == 100 for result in results if not result.allowed)

invalid_constructors = [
    lambda: SlidingWindowLimiter(0, 3),
    lambda: SlidingWindowLimiter(2, -1),
    lambda: SlidingWindowLimiter(True, 3),
    lambda: TokenBucket(0, 1, 3),
    lambda: TokenBucket(2, 0, 3),
    lambda: TokenBucket(2, 1, 1.5),
]
for construct in invalid_constructors:
    try:
        construct()
    except (ValueError, TypeError):
        pass
    else:
        raise AssertionError('invalid configuration accepted')

clock = FakeClock(10)
limiter = TokenBucket(2, 1, 3, clock=clock)
assert limiter.allow().allowed
before = (limiter._credit, limiter._last)
for bad in (0, -1, 3, True, 1.5):
    try:
        limiter.allow(bad)
    except (ValueError, TypeError):
        pass
    else:
        raise AssertionError('invalid cost accepted')
    assert (limiter._credit, limiter._last) == before

for make in (lambda c: SlidingWindowLimiter(2, 3, clock=c),
             lambda c: TokenBucket(2, 1, 3, clock=c)):
    clock = FakeClock(10)
    limiter = make(clock)
    assert limiter.allow().allowed
    for reading, error_type in ((9, ValueError), (10.5, TypeError), (True, TypeError)):
        clock.now = reading
        previous = (limiter._last,
                    tuple(limiter._events) if isinstance(limiter, SlidingWindowLimiter)
                    else limiter._credit)
        try:
            limiter.allow()
        except error_type:
            pass
        else:
            raise AssertionError('invalid clock reading accepted')
        current = (limiter._last,
                   tuple(limiter._events) if isinstance(limiter, SlidingWindowLimiter)
                   else limiter._credit)
        assert current == previous
    clock.now = 10
    assert limiter.allow().allowed
    assert not limiter.allow().allowed

print(f'{window_sequences} sliding-window sequences; '
      f'{bucket_sequences} token-bucket sequences; shared-instance bursts passed')
```

The concurrent bursts check one controlled shared-instance scenario, not every possible thread schedule or any multi-process guarantee. Fake clocks validate arithmetic and boundary behavior without asserting physical clock resolution. No HTTP server, distributed store, restart recovery, load benchmark, or asynchronous integration was exercised.

## Sources

- IETF, [RFC 3290: An Informal Management Model for Diffserv Routers, Appendix A.2](https://www.rfc-editor.org/rfc/rfc3290.html#appendix-A.2), May 2002. Supports token-bucket burst/rate reasoning. The application-level integer-credit implementation and its cost contract are developed for this lesson.
- IETF, [RFC 6585, Section 4: 429 Too Many Requests](https://www.rfc-editor.org/rfc/rfc6585.html#section-4), April 2012, and [RFC 9110, Section 10.2.3: Retry-After](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3), June 2022. Support quota rejection, optional retry guidance, and retry field formats. RFC 9110 also defines temporary service unavailability separately from client rate excess.
- Python 3.13 documentation, [`time.monotonic_ns`](https://docs.python.org/3.13/library/time.html#time.monotonic_ns), with the preceding monotonic-clock description. Supports nondecreasing elapsed-time readings, integer nanosecond values, and the undefined clock origin.
- Python 3.13 documentation, [`threading`: Lock Objects](https://docs.python.org/3.13/library/threading.html#lock-objects). Supports mutual exclusion and context-managed acquisition/release, with no guaranteed order among waiting threads.
- Redis documentation, [`INCR`: Rate Limiter patterns](https://redis.io/docs/latest/commands/incr/#pattern-rate-limiter-2), current documentation checked on the verification date. Supports counter-based rate limiting and the increment/expiry race requiring a combined atomic design. No claim about a deployed Redis version or failover behavior is inferred.

Verification: all four guided Python blocks, the independent complete reference, and the reference-plus-appendix checks executed successfully on CPython 3.13.11. Deterministic oracles checked 3,279 sliding-window sequences and 18,662 weighted token-bucket sequences. Shared-instance thread-pool bursts exercised 100 calls per limiter with exactly ten admissions and no refill. Explicit checks covered duplicate timestamps, exact expiry, fractional refill, capacity capping, invalid configuration and costs, signed clock origins, and rejected malformed or regressing clock readings without state mutation. The HTTP retry-duration example also passed. All six source URLs returned HTTP 200 and fragment anchors were checked. Relative links, numbering, ASCII diagram widths, and whitespace passed checks. All seventeen QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No HTTP server, distributed store, failover or restart recovery, asynchronous integration, or load benchmark was tested; the local concurrency experiment does not establish those guarantees.

Verified on: 2026-12-08
