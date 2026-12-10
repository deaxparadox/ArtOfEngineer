<a id="topic-2-6-1"></a>

# 2.6.1 Shared mutable state and locks

A document service has one expensive processing slot left. Two requests arrive. Each checks the remaining capacity, each sees one, and both start a job. The dashboard still says zero slots remain, which looks reasonable until the machine runs two jobs where only one should fit.

The counter did not become negative. The decision was wrong before either job began. We will follow that admission decision from a stale-read failure to an owned reservation, then move the same design from threads to asynchronous tasks and see why the lock must change.

**Scope:** [2.6.1 Shared mutable state and locks](README.md#topic-2-6-1): compound state transitions, thread/task mutual exclusion, owned reservations, coherent snapshots, short critical sections, reentrancy, deadlock, and local coordination limits. Cancellation policy continues in [2.6.2](README.md#topic-2-6-2), bounded task populations in [2.6.3](README.md#topic-2-6-3), and build-dependent GIL behavior in [2.6.4](README.md#topic-2-6-4).

**Prerequisites:** the forced lost update and GIL distinction in [2.2.1](QA-2.2.1-gil.md#topic-2-2-1), asyncio scheduling from [2.3.1](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), and ownership/cleanup from [2.5.4](QA-2.5.4-resource-cleanup.md#topic-2-5-4). The new question is how to keep a multi-step admission decision and its later release consistent, not how to make a counter run faster.

**Setup:** CPython 3.13.11, Linux, pytest 9.0.2; standard-library runtime dependencies only. All job and capacity scenarios are hypothetical. The experiments coordinate local threads/tasks and perform no model inference or remote request. Their small timeouts are diagnostic guards, not measured service targets.

## 2.6.1.1 Two successful checks can still be one bad decision

Start with remaining=1. Request A reads it into a local value. Before A stores anything, B reads the same one. Both decide that capacity exists, and both write their local value minus one. The last write still stores zero.

```text
step                         remaining     admitted jobs
A reads 1                        1               0
B reads 1                        1               0
A accepts, writes 0              0               1
B accepts, writes 0              0               2
```

The shared variable is mutable: both workers can change the same state. Their local snapshots do not update when another worker writes. A **race condition** occurs when a result depends on an interleaving that the design did not account for. Here the result violates the admission rule even though each worker executed plausible sequential code.

We can force the stale observations instead of hoping a stress loop encounters them. Save this independent guided script:

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

state = {"remaining": 1}
both_read = Barrier(2, timeout=2)


def admit(_):
    observed = state["remaining"]
    both_read.wait()
    if observed <= 0:
        return False
    state["remaining"] = observed - 1
    return True


with ThreadPoolExecutor(max_workers=2) as workers:
    decisions = list(workers.map(admit, range(2)))
assert decisions == [True, True]
assert state["remaining"] == 0
print("two admitted for one slot; stored remaining is zero")
```

A Barrier waits for a fixed number of participants. Each worker reaches it only after reading, so neither can write until both hold one. Afterward each returns True. Materializing the executor's map result waits for both calls and propagates worker errors; its result order is input order, not a scheduling trace. The two-second barrier timeout exposes a missing participant instead of waiting forever.

This is a constructed counterexample on an ordinary GIL-enabled runtime. It does not rely on a claim that every spelling of an increment has a particular bytecode sequence. The GIL coordinates interpreter execution; it does not combine these application-level reads, decisions, and writes into one business operation.

**Try it:** would a second check of `observed > 0` immediately before writing help?

**Answer:** no. observed is still the same stale local value. Even rereading shared state leaves a gap before a separate write unless the full decision and reservation are coordinated. We need to control the interval, not add another opinion about an old value.

## 2.6.1.2 Reserve the slot before starting the job

A **lock** provides mutual exclusion: one participating worker at a time enters a protected interval called a **critical section**. For admission, that interval must include both checking capacity and recording the successful reservation. Protecting only the assignment would let both workers decide from stale state before they acquire the lock.

```python
# Partial admission fragment; the complete implementation follows.
with self._lock:
    if len(self._tokens) >= self._capacity:
        return None
    token = object()
    self._tokens.add(token)
    return token
```

Why a set of tokens instead of only a remaining counter? Each successful call now receives a unique object representing its particular reservation. The set remembers which obligations still exist. A later release must return a token actually held by this pool; double release cannot silently add extra capacity.

For capacity one, A enters while the token set is empty. It creates token A, inserts it, and returns. B can enter only after A leaves. It now sees one held token, equal to capacity, and returns None without starting work. Which request wins is intentionally unspecified; exactly one may hold the available slot.

The successful insertion is a **linearization point** for this local reserve operation: we can reason about it as taking effect at that instant relative to other participating operations. The proof follows the state we just traced. Starting from no tokens, admission adds one only when the count is below capacity, and release removes one existing token. Therefore the number of held reservations stays between zero and capacity, provided all accesses use this same pool's synchronization discipline.

A separate lock created in each call would not exclude the other calls. Likewise, a property exposing the live token set would let callers mutate it without the lock. The implementation keeps the mutable set private and returns a detached occupancy snapshot for observation.

**Try it:** if a release arrives twice for token A, should the second call quietly increase available capacity?

**Answer:** no. There is only one reservation obligation. Our API raises ValueError on an unknown or already released token. Another API could deliberately make release idempotent, but it would still need to distinguish real outstanding reservations rather than incrementing a counter blindly.

## 2.6.1.3 Let work overlap without letting admission race

The lock must cover reservation bookkeeping, not the entire remote job. Once A has a token, the set remembers its use of capacity while the lock is free for B to check. If there are two slots, B can reserve the second while A waits for a model response. If there is one, B can reject promptly rather than waiting for A to release the bookkeeping lock.

```text
A: lock -> reserve A -> unlock -> perform work -> release A
B:          lock -> inspect occupancy -> unlock
```

The lines show bookkeeping and work as separate intervals. This design rejects when full; it does not queue waiting jobs or implement requests-per-second rate limiting. The occupancy set represents outstanding local reservations. A context manager can pair a successful reservation with release on ordinary exit or an exception:

```python
# Partial scope body; decorator and definitions appear below.
token = self.try_reserve()
if token is None:
    raise NoCapacity("no processing slot available")
try:
    yield token
finally:
    self.release(token)
```

The context manager owns the release. A caller using this scope must not also release its token manually. A failed job still leaves the scope through finally, restoring local capacity. That does not prove a remote job stopped: returning a local slot while remote work continues can overstate real downstream capacity. Tie the reservation's lifetime to the actual operation you intend to bound; the next unit develops cancellation and uncertain completion more deeply.

Mutual exclusion is not rollback. If a critical section changes several fields and then raises, the lock is released, but its earlier writes remain. Validate before mutation where possible and define recovery for fallible multi-step updates. Our reservation changes one private set only after the capacity decision; the lock itself does not supply database transaction semantics.

## 2.6.1.4 Move the same reservation to one event loop

The service is rewritten with async handlers. Only one task executes ordinary Python code on its event-loop thread at a time, but a task can suspend while awaiting. An admission function that reads capacity, awaits another operation, then writes from that old observation can reproduce the same two-acceptances bug.

For two tasks, the trace is familiar: A reads one and suspends; B reads one and suspends; both resume with the same stored observation. No OS-thread parallelism is required. In a single event loop, a short read/check/write sequence with no suspension can be indivisible relative to other ordinary tasks on that loop, but introducing an await can invalidate that reasoning. Threads touching the same objects introduce a different boundary again.

asyncio.Lock is a task synchronization primitive. A task awaiting a held lock suspends so the holder can run and release it. threading.Lock instead blocks its calling OS thread while waiting. If that is the event-loop thread, the blocked thread cannot resume the task that must unlock it: the service can deadlock.

Changing that lock to threading.RLock is not the solution. An RLock allows its owning thread to acquire it again. Two different asyncio tasks on the same thread therefore do not become mutually exclusive owners. The verification appendix demonstrates both entering such a scope before either leaves, without intentionally hanging the process.

The async pool will use async with on one asyncio.Lock shared by its tasks. Its protected set operations contain no additional await. Waiting to acquire can suspend; once acquired, the admission transition is short. This lock is not thread-safe and must not protect callers from other threads or independent event loops.

| Participants changing this pool | Relevant coordination |
| --- | --- |
| Threads sharing one in-process object | One threading lock around its transitions |
| Tasks sharing one async runtime | One asyncio lock with compatible lifetime |
| Separate processes or hosts | Shared external authority or deliberately partitioned capacity |

The last row does not become correct by choosing a more sophisticated local lock. If four workers each create a pool of capacity one, the service can hold four local reservations. A genuinely global cap needs a storage/coordination design with its own atomicity and failure rules.

## 2.6.1.5 Complete reservation owners

Save slots.py in a fresh directory. ThreadSlots and AsyncSlots deliberately present similar operations so the reader can compare who waits and how the state changes. They are separate objects; they do not coordinate with one another. SlotState is a frozen dataclass containing only two integers, so returning it does not expose the live mutable token set.

```python file=slots.py
import asyncio
from contextlib import contextmanager, asynccontextmanager
from dataclasses import dataclass
from threading import Lock


class NoCapacity(Exception):
    pass


@dataclass(frozen=True)
class SlotState:
    capacity: int
    used: int


def validate_capacity(capacity):
    if type(capacity) is not int or capacity <= 0:
        raise ValueError("capacity must be a positive integer")


class ThreadSlots:
    def __init__(self, capacity):
        validate_capacity(capacity)
        self._capacity = capacity
        self._tokens = set()
        self._lock = Lock()

    def try_reserve(self):
        with self._lock:
            if len(self._tokens) >= self._capacity:
                return None
            token = object()
            self._tokens.add(token)
            return token

    def release(self, token):
        with self._lock:
            if token not in self._tokens:
                raise ValueError("unknown reservation")
            self._tokens.remove(token)

    def snapshot(self):
        with self._lock:
            return SlotState(self._capacity, len(self._tokens))

    @contextmanager
    def reservation(self):
        token = self.try_reserve()
        if token is None:
            raise NoCapacity("no processing slot available")
        try:
            yield token
        finally:
            self.release(token)


class AsyncSlots:
    def __init__(self, capacity):
        validate_capacity(capacity)
        self._capacity = capacity
        self._tokens = set()
        self._lock = asyncio.Lock()

    async def try_reserve(self):
        async with self._lock:
            if len(self._tokens) >= self._capacity:
                return None
            token = object()
            self._tokens.add(token)
            return token

    async def release(self, token):
        async with self._lock:
            if token not in self._tokens:
                raise ValueError("unknown reservation")
            self._tokens.remove(token)

    async def snapshot(self):
        async with self._lock:
            return SlotState(self._capacity, len(self._tokens))

    @asynccontextmanager
    async def reservation(self):
        token = await self.try_reserve()
        if token is None:
            raise NoCapacity("no processing slot available")
        try:
            yield token
        finally:
            await self.release(token)
```

None means rejection, while a returned object is the lease token. A token is local bookkeeping, not a serialized credential or distributed lease. Its holder must keep it until release. Capacity validation rejects booleans as well as nonpositive or non-integer inputs; this makes the example's integer budget explicit.

snapshot reads capacity and used while holding the same lock as the writers. Its result is coherent for that observation, but immediately afterward another job can reserve. Do not perform admission by reading snapshot and deciding to act later; that would rebuild the original check-then-act gap outside try_reserve.

The async release is itself awaitable. The tests cover normal exceptions and one cooperative cancellation while using reservation; they do not make finally immune to a second cancellation. Never suppress all cancellation merely to claim that capacity was recovered. If reservation lifetime can outlive a request, give it an explicit supervisor and recovery policy rather than relying on request-local cleanup.

**Small variation:** keep a snapshot taken while the pool is empty, reserve a token, then inspect that earlier snapshot. Should its used field change to one?

**Answer:** no. It is a detached observation, not a live view. A new snapshot reports one; the old one stays zero. Keeping live mutable internals out of the public interface helps preserve the locking discipline.

## 2.6.1.6 When one lock stops being the whole answer

Suppose admission also updates a separate metrics object. A path holds the slot lock and waits for the metrics lock, while a reporting path holds the metrics lock and asks for the slot snapshot. Neither can finish. This dependency cycle is a **deadlock**:

```text
admission holds slot lock   -> waits for metrics lock
reporter holds metrics lock -> waits for slot lock
```

Choose one consistent acquisition order when several locks are truly necessary, or avoid nested locking by collecting a snapshot and updating observational metrics outside the slot lock. The latter may permit slightly stale metrics, which is acceptable only if those metrics are not used as the authority for admission. Adding another lock without defining ordering can make correctness worse.

A primitive threading.Lock is not reentrant: a thread cannot recursively acquire the held lock and proceed. RLock can support intentional nested same-thread acquisition, but does not repair inconsistent ownership or cross-task exclusion. Prefer simple non-nested transitions here; a release method that called another public lock-taking method internally would need redesign rather than an accidental recursive acquire.

Lock contention means workers wait for the same protected interval. Keep work proportional to a small state transition inside it; do not call user callbacks, perform network operations, or emit potentially blocking logs there. Measure contention on representative workloads before considering per-key locks or a single-owner message queue. More locks add ordering and lifecycle costs, while a queue changes admission and overload policy.

The GIL and a container's internal protection do not establish the reservation invariant for us. Free-threaded CPython also does not turn a sequence of container operations into a business transaction. This implementation's reasoning comes from its explicit shared lock and private state, not an undocumented promise about individual set/dict operations. We verify on the stated runtime and leave cross-build behavior to 2.6.4.

## 2.6.1.7 Appendix: controlled schedules and ownership checks

Save test_slots.py beside slots.py. The thread admission test uses barriers before and after the decision, outside the critical section. Putting its two-party barrier inside the lock would prevent the second participant from arriving. Async experiments use events to establish that both observations or scopes exist before proceeding.

```python file=test_slots.py
import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, RLock
import pytest
from slots import ThreadSlots, AsyncSlots, SlotState, NoCapacity


@pytest.mark.parametrize("factory", [ThreadSlots, AsyncSlots])
@pytest.mark.parametrize("capacity", [0, -1, True, 1.5])
def test_capacity_validation(factory, capacity):
    with pytest.raises(ValueError, match="positive integer"):
        factory(capacity)


def test_threads_admit_one_and_release_once():
    slots = ThreadSlots(1)
    ready, decided = Barrier(2, timeout=2), Barrier(2, timeout=2)
    def attempt(_):
        ready.wait()
        token = slots.try_reserve()
        try:
            decided.wait()
            return token is not None
        finally:
            if token is not None:
                slots.release(token)
    with ThreadPoolExecutor(max_workers=2) as workers:
        decisions = list(workers.map(attempt, range(2)))
    assert sorted(decisions) == [False, True]
    assert slots.snapshot() == SlotState(1, 0)


def test_thread_snapshot_and_invalid_releases():
    slots = ThreadSlots(1)
    before = slots.snapshot()
    token = slots.try_reserve()
    assert before == SlotState(1, 0)
    assert slots.snapshot() == SlotState(1, 1)
    assert slots.try_reserve() is None
    with pytest.raises(ValueError, match="unknown"):
        slots.release(object())
    assert slots.snapshot().used == 1
    slots.release(token)
    with pytest.raises(ValueError, match="unknown"):
        slots.release(token)
    assert slots.snapshot().used == 0


def test_thread_reservation_releases_after_failure():
    slots = ThreadSlots(1)
    failure = RuntimeError("job failed")
    with pytest.raises(RuntimeError) as caught:
        with slots.reservation():
            with pytest.raises(NoCapacity):
                with slots.reservation():
                    raise AssertionError("full pool must reject")
            raise failure
    assert caught.value is failure
    assert slots.snapshot().used == 0


def test_waiting_job_does_not_hold_bookkeeping_lock():
    slots = ThreadSlots(2)
    entered, finish = Event(), Event()
    def job():
        with slots.reservation():
            entered.set()
            assert finish.wait(timeout=2)
    with ThreadPoolExecutor(max_workers=1) as worker:
        result = worker.submit(job)
        try:
            assert entered.wait(timeout=2)
            token = slots.try_reserve()
            assert token is not None
            assert slots.try_reserve() is None
            slots.release(token)
        finally:
            finish.set()
        result.result(timeout=2)
    assert slots.snapshot().used == 0


def test_async_stale_observation_can_over_admit():
    async def scenario():
        state = {"remaining": 1}
        observed = [asyncio.Event(), asyncio.Event()]
        proceed = asyncio.Event()
        async def attempt(index):
            old = state["remaining"]
            observed[index].set()
            await proceed.wait()
            if old > 0:
                state["remaining"] = old - 1
                return True
            return False
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(attempt(index)) for index in range(2)]
            try:
                async with asyncio.timeout(2):
                    await observed[0].wait()
                    await observed[1].wait()
            finally:
                proceed.set()
        assert [task.result() for task in tasks] == [True, True]
        assert state["remaining"] == 0
    asyncio.run(scenario(), debug=True)


def test_async_admission_and_release_ownership():
    async def scenario():
        slots = AsyncSlots(1)
        decided, proceed = [asyncio.Event(), asyncio.Event()], asyncio.Event()
        async def attempt(index):
            token = await slots.try_reserve()
            decided[index].set()
            try:
                await proceed.wait()
                return token is not None
            finally:
                if token is not None:
                    await slots.release(token)
        async with asyncio.TaskGroup() as group:
            tasks = [group.create_task(attempt(index)) for index in range(2)]
            try:
                async with asyncio.timeout(2):
                    await decided[0].wait()
                    await decided[1].wait()
                assert await slots.snapshot() == SlotState(1, 1)
            finally:
                proceed.set()
        assert sorted(task.result() for task in tasks) == [False, True]
        assert await slots.snapshot() == SlotState(1, 0)
        token = await slots.try_reserve()
        with pytest.raises(ValueError):
            await slots.release(object())
        await slots.release(token)
        with pytest.raises(ValueError):
            await slots.release(token)
    asyncio.run(scenario(), debug=True)


@pytest.mark.parametrize("cancel", [False, True])
def test_async_scope_releases_after_body_failure_or_single_cancel(cancel):
    async def scenario():
        slots, entered = AsyncSlots(1), asyncio.Event()
        async def job():
            async with slots.reservation():
                entered.set()
                if not cancel:
                    raise RuntimeError("job failed")
                await asyncio.Event().wait()
        task = asyncio.create_task(job())
        try:
            async with asyncio.timeout(2):
                await entered.wait()
            if cancel:
                task.cancel()
            expected = asyncio.CancelledError if cancel else RuntimeError
            with pytest.raises(expected):
                await task
            assert await slots.snapshot() == SlotState(1, 0)
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    asyncio.run(scenario(), debug=True)


def test_thread_rlock_does_not_exclude_sibling_tasks():
    async def scenario():
        lock = RLock()
        entered = [asyncio.Event(), asyncio.Event()]
        release = asyncio.Event()
        events = []
        async def contender(index):
            with lock:
                events.append(index)
                entered[index].set()
                await release.wait()
        async with asyncio.TaskGroup() as group:
            for index in range(2):
                group.create_task(contender(index))
            try:
                async with asyncio.timeout(2):
                    await entered[0].wait()
                    await entered[1].wait()
                assert sorted(events) == [0, 1]
            finally:
                release.set()
    asyncio.run(scenario(), debug=True)
```

Run these commands from the scratch project:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expected result: seventeen passing cases, including eight invalid-capacity cases. Tests establish particular schedules and invariants under the stated operations, not exhaustive verification of every scheduler interleaving or catastrophic allocation failure. Async tests run with debug enabled. No deliberately deadlocking threading.Lock experiment is executed in the event-loop thread.

## 2.6.1.8 The slot count is now trustworthy within its boundary

The original dashboard looked plausible because the counter hid a duplicate admission. The repaired state records ownership, and every decision that changes it passes through the same short critical section. Observation is still separate from authority: a displayed zero or one is not a reservation.

**Independent exercise:** the service now has four worker processes, each with ThreadSlots(2). A proposed fix for a global limit of two is to wrap snapshot and job startup in a new lock created inside each request. Explain why it fails twice, then describe two plausible designs.

**Solution:** process-local pools can each admit two jobs, so the combined service can admit eight. A new per-request lock does not coordinate even two requests in the same process, and snapshot followed by startup remains separate from the authoritative reservation. One design partitions a total budget deliberately among workers, accepting reduced flexibility. Another uses a shared authority that atomically grants/releases reservations and defines expiry/recovery for worker failure. Neither design can be inferred from the GIL or a local container operation; each needs its own failure and capacity accounting.

A lock is useful when it protects the decision that creates an obligation, not merely the assignment at the end. Give that obligation an owner and a clear lifetime, and shared state becomes something you can reason about rather than something you hope the scheduler treats kindly.

## Sources

- Python Software Foundation, [Python 3.13: threading](https://docs.python.org/3.13/library/threading.html). Supports Lock, RLock thread ownership/reentrancy, Barrier/Event coordination, context-managed release, and thread synchronization semantics used in the experiments.
- Python Software Foundation, [Python 3.13: asyncio synchronization primitives](https://docs.python.org/3.13/library/asyncio-sync.html). Supports task locks/events, cooperative lock acquisition, and the explicit lack of thread-safety. No thread synchronization is attributed to asyncio.Lock.
- Python Software Foundation, [Python 3.13: experimental free-threading HOWTO](https://docs.python.org/3.13/howto/free-threading-python.html). Supports the distinction between container implementation protection and application synchronization, and version/build qualification. Only the reported local runtime is tested here.
- Python Software Foundation, [Python 3.13: dataclasses](https://docs.python.org/3.13/library/dataclasses.html). Supports the frozen detached SlotState representation. The reservation invariant is derived from application operations rather than provided by dataclasses.

Verification: executed on Linux with CPython 3.13.11, GIL enabled, and pytest 9.0.2, with unrelated plugin auto-loading disabled. The independent threaded stale-read counterexample produced two admissions for one slot and remaining zero. All 17 focused cases passed and collection confirmed the expected cases, including 8 invalid-capacity combinations. Checks exercised controlled thread/task admission, coherent detached snapshots, invalid/double release, failure and single-cancellation cleanup, work outside the bookkeeping lock, forced async stale reads, and thread-RLock reentrancy across sibling tasks. Async scenarios ran with debug enabled. All 4 primary reference URLs, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Free-threaded builds, multiple processes/hosts, real downstream job termination, repeated cancellation, and exhaustive scheduler exploration were not verified.

Verified on: 2026-12-10
