<a id="topic-2-3-3"></a>

# 2.3.3 Timeouts and cancellation

A handler has 200 milliseconds to return a document title. Its timeout fires, but cleanup continues. A retry starts while the old upload may still be running. Another handler catches every cancellation and returns an empty title, so its caller sees apparent success instead of an interrupted operation.

A time limit is a policy about waiting and execution, not proof that every consequence stopped at the deadline. To build a defensible timeout contract, follow four events separately: cancellation is requested, the coroutine receives it, cleanup settles, and the caller observes an outcome. Remote effects add a fifth boundary with its own guarantees.

**Scope:** [2.3.3 Timeouts and cancellation](README.md#topic-2-3-3): cooperative cancellation, cleanup, relative budgets and absolute deadlines, `asyncio.timeout`, `timeout_at`, `wait_for`, shielding, exception provenance, nested scopes, and ownership after the caller stops waiting. Detailed blocking-thread execution belongs to [2.3.4](README.md#topic-2-3-4); client/database guarantees require their own documented contracts.

**Prerequisites:** [2.3.1 Event loop and coroutines](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), [2.3.2 Tasks, gather, and TaskGroup](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2), and exception/cleanup reasoning from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17). In particular, retain Task references and distinguish a request to stop from a completed child lifetime.

**Setup:** CPython 3.13.11 on Linux; standard library, default asyncio scheduling. Run guided blocks independently, and save the complete implementation and appendix as named below. Events control work and cleanup boundaries. The `wait_for` experiments use a short real timer but assert no maximum elapsed duration. Other expiry experiments deliberately reschedule a deadline into the past to trigger on a later loop turn. No network, database, billing, GPU, or production latency behavior is measured. Scenarios are hypothetical.

## 2.3.3.1 Cancellation is a request that must reach execution

`Task.cancel()` requests that asyncio raise CancelledError in the task at a cancellation opportunity. If the task is awaiting a Future, cancellation can also propagate to that awaited object. A task running synchronous code cannot process a loop-driven cancellation callback until it lets the loop run; cancelling is not a general interrupt for arbitrary Python or native execution.

CancelledError derives directly from BaseException. An ordinary `except Exception` does not intercept it; a bare except or explicit BaseException handler can. Cleanup can catch it when necessary, but normally must re-raise it after performing its work so the task's owner can observe cancellation.

This guided example is independently runnable:

```python
import asyncio


async def work(started, events):
    started.set()
    try:
        await asyncio.Event().wait()
    finally:
        events.append("cleanup")


async def main():
    events = []
    started = asyncio.Event()
    task = asyncio.create_task(work(started, events))
    await started.wait()
    assert task.cancel()
    assert not task.cancelled()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert task.cancelled()
    assert events == ["cleanup"]

asyncio.run(main())
```

The worker announces entry, then waits on a flag nobody sets. The coordinator requests cancellation while the worker is suspended. Immediately after `cancel`, the worker has not run its cleanup or finished propagating the exception, so `cancelled()` is still false. Awaiting the task allows the cancellation to settle; its finally executes, then CancelledError reaches the coordinator. That terminal task is now reported as cancelled.

Catching that exception in the owner here acknowledges the outcome of a child it deliberately cancelled. Catching it inside the child and manufacturing a normal title would mean something different: the child would suppress the owner's stop request.

A useful trace is:

```text
owner requests cancel
        |
        v
worker receives CancelledError at an await
        |
        v
worker cleanup runs, possibly awaiting more work
        |
        v
worker exits by CancelledError
        |
        v
owner observes settled cancellation
```

A finally block is not an uninterruptible region. A second cancellation request can interrupt asynchronous cleanup at one of its awaits. Cleanup can also fail for its own reason. Protecting a specific cleanup obligation requires an explicit resource/lifetime policy; blindly swallowing all cancellation or shielding an arbitrary block is not such a policy.

`Task.cancelling()` counts cancellation requests minus requests removed with `uncancel`; it is not the same boolean as `cancelled()`, nor a simple measurement of how many exceptions remain to be delivered. Structured timeout/group implementations use cancellation bookkeeping. Application code should not routinely call `uncancel()` to make an inconvenient stop request disappear. Simultaneous internal/external cancellation is version-sensitive and needs targeted verification when a design depends on it.

**Try it:** the owner receives `True` from `cancel`. May it immediately reuse a mutable buffer still owned by that worker?

**Answer:** no. Acceptance of a cancellation request is not completion. Wait for the worker's lifetime/cleanup contract or give the next operation independent ownership. The worker may still be using the buffer while settling cancellation.

## 2.3.3.2 Give the whole operation one budget

A **relative timeout** is an allowed interval measured from a starting point. An **absolute deadline** is an end point on a particular clock. If a request has a 200-millisecond budget, giving each of three sequential steps a new 200-millisecond timeout can spend much more than the original budget.

For illustrative numbers, suppose queueing used 40 milliseconds and lookup used another 90. Only 70 milliseconds remain from the original 200. Resetting the next step to 200 discards the caller's constraint. These numbers are a worked budgeting example, not measurements.

Use the loop's monotonic clock to represent a local absolute deadline. **Monotonic** means it is not subject to wall-clock adjustments such as changing the calendar time. `loop.time()` supplies the clock used by asyncio deadlines. A timestamp from `time.time()` or another machine is not automatically interchangeable with that loop's clock.

This partial fragment assumes existing async operations:

```python
# Partial request-scope fragment; clients are defined elsewhere.
loop = asyncio.get_running_loop()
deadline = loop.time() + 0.2
async with asyncio.timeout_at(deadline):
    document = await fetch_document()
    title = await derive_title(document)
```

The same end point covers both awaits and intervening execution inside that scope. For nested helpers, pass a deadline or remaining budget rather than silently refreshing it. An outer request scope cannot retroactively include queueing time that elapsed before it began; create or receive the budget at the intended admission boundary.

The deadline also does not preempt a long synchronous calculation. If the loop cannot execute its timeout callback, delivery is late. A deadline already in the past schedules expiry for a subsequent loop iteration; code that never suspends can still leave the scope before that callback executes. When already-expired work must not be admitted at all, check the budget explicitly before beginning the operation, in addition to the cooperative timeout used while waiting.

### 2.3.3.2.1 timeout cancels the current task and translates its own cancellation

`asyncio.timeout(delay)` is an async context manager introduced in Python 3.11. It arranges cancellation of the current task when its scope expires. As the cancellation propagates out of that context, the context manager translates its own expiry into built-in TimeoutError. Catch that TimeoutError outside the context, not inside where the task is still receiving cancellation.

```python
# Partial fragment showing the exception boundary.
try:
    async with asyncio.timeout(0.2):
        title = await fetch_title()
except TimeoutError:
    report_title_deadline()
```

A finally inside the scope runs while unwinding, before the owner handles the translated TimeoutError. That cleanup can take time; the timeout is not a promise to return to the caller at exactly 200 milliseconds.

An external cancellation is not automatically the scope's timeout. If a caller or supervisor cancels the current task, preserve that cancellation rather than blindly translate it into “title provider slow.” The controlled test suite checks this distinction without depending on a simultaneous-race schedule.

TimeoutError can also originate inside the operation itself. A lower-level client might raise it for its own deadline while the outer scope still has time. Retaining the scope object and inspecting `expired()` can help identify whether this scope expired; the exception class alone does not identify which timer fired. Real clients may expose their own distinct error categories and phase information.

Timeout scopes can be nested. An inner scope can expire while an outer scope remains unexpired, and application policy decides whether to recover and continue. `asyncio.timeout(None)` starts without an active deadline; its `reschedule(absolute_loop_time)` method can set one after more information becomes available. Rescheduling changes that scope's deadline, so do not extend a caller's overall budget by accident.

## 2.3.3.3 wait_for places the cancellation boundary around an awaitable

`asyncio.wait_for(awaitable, timeout)` waits for one awaitable. A coroutine supplied directly is scheduled as a Task. On expiry, wait_for cancels the awaited operation and waits for cancellation to settle before raising TimeoutError. If cancellation cleanup raises another exception, that failure can propagate instead. If the outer wait is cancelled, cancellation also affects the awaited work under this interface's contract.

Contrast the main boundaries:

| Tool | Primary boundary | Important consequence |
| --- | --- | --- |
| `timeout` / `timeout_at` | Current task's enclosed scope | Own expiry becomes TimeoutError outside the scope |
| `wait_for` | One awaited operation | Expiry requests its cancellation and waits for settlement |
| `shield` | Propagation along one await relationship | Does not supply a deadline or a new lifetime owner |

`wait_for` can therefore exceed its numeric timeout while cleanup runs. The complete experiment makes this visible with an Event that prevents cleanup from finishing: after expiry has reached the worker, the wait_for Task is still unfinished. Opening the cleanup gate lets it finish reporting TimeoutError. No stopwatch threshold is needed to prove that dependency.

Nonpositive wait_for timeouts can cancel a coroutine before its body starts; do not treat a zero timeout as a general readiness probe or assume its internal cleanup body has begun. Check an already exhausted request budget before creating new work when that is the intended admission policy.

A cancellation-suppressing child can even return an ordinary result after wait_for's timeout initiated cancellation. This independently runnable, deliberately incorrect worker demonstrates that behavior on the stated version:

```python
import asyncio


async def misleading_worker():
    try:
        await asyncio.Event().wait()
    except asyncio.CancelledError:
        return "pretend success"


async def main():
    result = await asyncio.wait_for(misleading_worker(), timeout=0.01)
    assert result == "pretend success"

asyncio.run(main())
```

The wait_for timer triggers cancellation, but the child converts that into a normal return. This example teaches why cooperative cancellation is part of the called function's contract. Do not adopt it as a method for keeping a deadline-sensitive request successful. Swallowing cancellation can also interfere with the TaskGroup lifetime guarantees studied in 2.3.2.

**Predict the consequence:** a function's cleanup waits indefinitely for another service. Will wait_for's original 200-millisecond number necessarily stop that cleanup?

**Answer:** no. Expiry requests cancellation and then waits for settlement; it is not an independent hard-kill mechanism. Design cleanup and external-resource timeouts explicitly, with an owner for work that outlives the original wait.

## 2.3.3.4 Shield a relationship only when someone still owns the work

`asyncio.shield(task)` prevents cancellation of its awaiter from automatically cancelling that inner Task through this await relationship. The caller can still receive CancelledError, while the inner task continues. A timeout around `await shield(task)` can therefore end the caller's timed wait without ending the task's work.

Shielding does not protect a task from direct `task.cancel()` or from another owner cancelling it, including a TaskGroup that owns it. It does not make the caller ignore cancellation. It also does not create durable work that survives process failure or turn a local operation into a guaranteed commit.

Retain the inner Task reference and define who observes its outcome after the first waiter leaves. An application-owned operation that must finish may need a separate supervisor, bounded shutdown policy, or a durable job system, depending on the actual requirement. “Shield it and forget it” loses both error handling and lifetime control.

Our experiment keeps the same coordinator alive after its timeout, verifies that the shielded child is still pending, then opens its gate and awaits its result. That is a complete local ownership path for a controlled demonstration. It does not claim that a request handler should extend its response deadline to wait for arbitrary protected background work.

## 2.3.3.5 Construct the cancellation and cleanup boundaries

The controlled operation below has separate gates for completing its main work and completing cleanup. It signals `started` before waiting for work, and `cleanup_started` upon entering finally. For the delayed-cleanup cases, the owner can prove cancellation arrived while the task is still settling.

The consequential partial body is:

```python
# Partial fragment inside ControlledOperation.run.
self.started.set()
try:
    await self.release.wait()
    return "Document 2"
finally:
    self.cleanup_started.set()
    await self.cleanup_release.wait()
```

If `release` remains unset, a cancellation interrupts the main wait. The finally block starts and waits on its separate gate. With one cooperative cancellation request, that async cleanup can make progress; a further cancellation could interrupt it, as discussed earlier. We restrict the experiment to that single-request path rather than imply general cancellation immunity.

### 2.3.3.5.1 Complete runnable implementation

Save as `deadline_flow.py`, then run `python3 deadline_flow.py`. The four demonstrations are intentionally small and have no external effects. `finish_owned` is local test cleanup, not an application-wide shutdown manager.

```python
import asyncio


class ControlledOperation:
    def __init__(self, *, delay_cleanup=False):
        self.started = asyncio.Event()
        self.release = asyncio.Event()
        self.cleanup_started = asyncio.Event()
        self.cleanup_release = asyncio.Event()
        self.events = []
        if not delay_cleanup:
            self.cleanup_release.set()

    async def run(self):
        self.events.append("work started")
        self.started.set()
        try:
            await self.release.wait()
            return "Document 2"
        finally:
            self.events.append("cleanup started")
            self.cleanup_started.set()
            await self.cleanup_release.wait()
            self.events.append("cleanup finished")


async def finish_owned(tasks, operation):
    operation.cleanup_release.set()
    for task in tasks:
        if not task.done():
            task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def cancellation_demo():
    operation = ControlledOperation(delay_cleanup=True)
    task = asyncio.create_task(operation.run())
    try:
        await operation.started.wait()
        accepted = task.cancel()
        cancelled_immediately = task.cancelled()
        await operation.cleanup_started.wait()
        pending_during_cleanup = not task.done()
        operation.cleanup_release.set()
        try:
            await task
        except asyncio.CancelledError:
            pass
        return accepted, cancelled_immediately, pending_during_cleanup, task.cancelled()
    finally:
        await finish_owned([task], operation)


async def timeout_scope_demo():
    events = []
    scope = None
    try:
        async with asyncio.timeout(None) as scope:
            loop = asyncio.get_running_loop()
            scope.reschedule(loop.time() - 1)
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                events.append("inner CancelledError")
                raise
            finally:
                events.append("inner cleanup")
    except TimeoutError:
        events.append("outer TimeoutError")
    return scope.expired(), events


async def wait_for_cleanup_demo():
    operation = ControlledOperation(delay_cleanup=True)
    task = asyncio.create_task(operation.run())
    owned = [task]
    try:
        await operation.started.wait()
        waiter = asyncio.create_task(asyncio.wait_for(task, timeout=0.01))
        owned.append(waiter)
        await operation.cleanup_started.wait()
        waiter_pending = not waiter.done()
        operation.cleanup_release.set()
        try:
            await waiter
        except TimeoutError:
            reported_timeout = True
        else:
            reported_timeout = False
        return waiter_pending, reported_timeout, operation.events
    finally:
        await finish_owned(owned, operation)


async def shield_demo():
    operation = ControlledOperation()
    task = asyncio.create_task(operation.run())
    try:
        await operation.started.wait()
        try:
            async with asyncio.timeout_at(asyncio.get_running_loop().time() - 1):
                await asyncio.shield(task)
        except TimeoutError:
            pending_after_timeout = not task.done()
        operation.release.set()
        result = await task
        return pending_after_timeout, result
    finally:
        await finish_owned([task], operation)


async def main():
    print("cancel request/immediate/cleanup pending/final:", await cancellation_demo())
    print("timeout scope:", await timeout_scope_demo())
    pending, reported, events = await wait_for_cleanup_demo()
    print("wait_for pending during cleanup:", pending)
    print("wait_for reported TimeoutError:", reported)
    print("cleanup trace:", events)
    print("shield pending/result:", await shield_demo())


if __name__ == "__main__":
    asyncio.run(main(), debug=True)
```

`cancellation_demo` separates acceptance, immediate state, pending cleanup, and final task status. It does not infer completion from `cancel()`'s return. The owner deliberately consumes the settled child cancellation because cancellation was the requested outcome of this demonstration.

`timeout_scope_demo` initially creates a scope without a deadline, then reschedules it to a time in the past. The pending Event await gives the loop an opportunity to deliver cancellation. Inside, the coroutine records and re-raises CancelledError; finally records cleanup; outside, the scope's translated TimeoutError is observed. These records are causally ordered rather than inferred from elapsed wall time.

`wait_for_cleanup_demo` starts the worker before scheduling the short timeout. Waiting for `cleanup_started` proves the cancellation reached it. Since the cleanup gate is still closed, the wait_for task cannot yet finish. Only after opening that gate does the owner collect the TimeoutError. The 0.01-second value triggers a timer; it is not an asserted return-time guarantee.

`finish_owned` opens the cleanup gate, requests cancellation of unfinished owned tasks, and retrieves their outcomes. It prevents the demonstrations from deliberately leaving work behind during ordinary unwinding. It does not solve repeated external cancellation, noncooperating children, or failing resource cleanup. Those require an application-specific lifecycle design, not a stronger interpretation of this helper.

Expected output is:

```text
cancel request/immediate/cleanup pending/final:
(True, False, True, True)
timeout scope:
(True, ['inner CancelledError', 'inner cleanup',
        'outer TimeoutError'])
wait_for pending during cleanup: True
wait_for reported TimeoutError: True
cleanup trace:
['work started', 'cleanup started', 'cleanup finished']
shield pending/result: (True, 'Document 2')
```

The display wraps long print lines for readability; the real script prints each labeled value on one line. No numerical performance result is inferred from these outcomes.

## 2.3.3.6 Decide what remains unknown after a timeout

A local timeout can establish that a particular waiting policy expired. It cannot alone establish whether a server accepted a request, whether a write committed, whether a model provider stopped generation, or whether a retry will duplicate an effect. A **commit** is the durable completion of a state change under the storage system's contract; its relation to a client disconnect must come from that system's guarantees.

For writes, use request identity, idempotency, status reconciliation, and recovery appropriate to the service. **Idempotency** means repeated attempts under the defined operation identity do not duplicate the intended effect. The retry lesson in [2.1.10](QA-2.1.10-timing-retry-and-caching-decorators.md#topic-2-1-10) explains why retry policy must distinguish failures. Do not translate “I stopped waiting” into “nothing happened remotely.”

Connection acquisition, name resolution, connection establishment, reading, and overall request completion can have different time limits in a real client. Record which boundary failed instead of collapsing every TimeoutError into the same diagnostic. Also include queueing and retry backoff in the overall request budget when that is the caller's intended limit.

TaskGroup integrates child cleanup and grouped failures, but it does not remove these distinctions. Wrapping a group in a timeout can cancel the enclosing task and its owned children; cleanup can extend observed duration, and cleanup failures can change the outward exception shape. Avoid translating every grouped failure into a timeout solely because it occurred near the deadline. The previous lesson's cleanup-failure experiment supplies the underlying error-aggregation mechanism.

Shielding is especially consequential near shutdown. Work that survives a request's timed wait still needs retained state, capacity, error observation, and an eventual shutdown owner. A local shield is not durable scheduling. For an obligation that must survive process loss, use a system designed to record and recover work rather than rely on an asyncio Task reference.

**Independent exercise:** a handler has an overall 500-millisecond deadline. Its first attempt times out after 400 milliseconds, but the remote write's status is unknown. The team proposes a new 500-millisecond timeout and an immediate retry with a fresh operation ID. Identify both the budget error and the correctness risk.

**Solution:** the original budget has at most 100 milliseconds left, including remaining cleanup and any retry delay; resetting it changes the caller's contract. A fresh operation ID can create a second write if the first succeeded. Use the service's defined idempotency/reconciliation mechanism and remaining deadline, or report an explicitly uncertain outcome according to the API contract. These numbers are illustrative, not a recommendation for a particular timeout policy.

A deadline tells an owner when to stop expecting timely progress; cancellation asks cooperating work to change course. Correctness comes from accounting for cleanup and effects that those two mechanisms cannot erase.

## 2.3.3.7 Appendix: focused timeout and ownership checks

Save as `test_deadline_flow.py` beside the complete script. Run `python3 -W error::RuntimeWarning -m unittest -v test_deadline_flow.py`. The tests use fresh isolated runners, controlled gates, and deadline-state assertions. They do not assert a maximum number of elapsed milliseconds or claim coverage of simultaneous cancellation races.

```python
import asyncio
import unittest

from deadline_flow import (
    ControlledOperation, cancellation_demo, finish_owned, shield_demo,
    timeout_scope_demo, wait_for_cleanup_demo,
)


class DeadlineFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancellation_request_is_not_completion(self):
        self.assertEqual(await cancellation_demo(), (True, False, True, True))

    async def test_scope_translates_only_after_cleanup(self):
        expired, events = await timeout_scope_demo()
        self.assertTrue(expired)
        self.assertEqual(events, [
            "inner CancelledError", "inner cleanup", "outer TimeoutError",
        ])

    async def test_wait_for_waits_for_cancellation_cleanup(self):
        pending, reported, events = await wait_for_cleanup_demo()
        self.assertTrue(pending)
        self.assertTrue(reported)
        self.assertEqual(events[-1], "cleanup finished")

    async def test_shield_preserves_owned_child_after_scope_timeout(self):
        self.assertEqual(await shield_demo(), (True, "Document 2"))

    async def test_inner_timeout_error_does_not_prove_scope_expired(self):
        with self.assertRaisesRegex(TimeoutError, "client timer"):
            async with asyncio.timeout(None) as scope:
                raise TimeoutError("client timer")
        self.assertFalse(scope.expired())

    async def test_external_cancellation_is_not_translated_to_timeout(self):
        started = asyncio.Event()

        async def worker():
            async with asyncio.timeout(None):
                started.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(worker())
        await started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(task.cancelled())

    async def test_unexpired_scope_preserves_result(self):
        async with asyncio.timeout_at(asyncio.get_running_loop().time() + 60) as scope:
            await asyncio.sleep(0)
            result = "Document 2"
        self.assertEqual(result, "Document 2")
        self.assertFalse(scope.expired())

    async def test_wait_for_can_return_if_child_suppresses_cancellation(self):
        async def misleading_worker():
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return "pretend success"

        result = await asyncio.wait_for(misleading_worker(), timeout=0.01)
        self.assertEqual(result, "pretend success")

    async def test_inner_deadline_can_expire_without_outer_expiry(self):
        async with asyncio.timeout(None) as outer:
            with self.assertRaises(TimeoutError):
                async with asyncio.timeout_at(asyncio.get_running_loop().time() - 1) as inner:
                    await asyncio.Event().wait()
            self.assertTrue(inner.expired())
        self.assertFalse(outer.expired())

    async def test_shield_does_not_prevent_direct_child_cancellation(self):
        operation = ControlledOperation()
        task = asyncio.create_task(operation.run())
        try:
            await operation.started.wait()
            protected = asyncio.shield(task)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await protected
            self.assertTrue(task.cancelled())
        finally:
            await finish_owned([task], operation)


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). Supports cooperative cancellation and counters, timeout scopes, absolute deadlines, rescheduling/expiry inspection, wait_for settlement and suppression behavior, shielding, and TaskGroup interactions. The controlled operation and ownership gates are original teaching examples.
- Python Software Foundation, [Timeout implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/timeouts.py). Supports tested-version expiry scheduling, cancellation bookkeeping, and the distinction between scope-owned timeout conversion and external cancellation. Private implementation details are evidence, not application interfaces.
- Python Software Foundation, [Task and wait_for implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/tasks.py). Supports cancellation-state distinctions, wait_for cancellation settlement and nonpositive-timeout handling, and shielding propagation for the tested version.
- Python Software Foundation, [Python 3.13: asyncio Exceptions](https://docs.python.org/3.13/library/asyncio-exceptions.html). Supports CancelledError's hierarchy and propagation guidance, and built-in TimeoutError rather than a distinct modern asyncio timeout exception class.
- Python Software Foundation, [Python 3.13: Event loop, loop.time](https://docs.python.org/3.13/library/asyncio-eventloop.html#asyncio.loop.time). Supports the loop's monotonic clock and local deadline clock domain.

Verification: both independent guided examples, all four complete-program demonstrations with asyncio debug enabled, and all ten focused tests passed on Linux with CPython 3.13.11. RuntimeWarning was configured as an error. Recorded results match the displayed cancellation-state, scope-conversion, cleanup-settlement, and shield-ownership outcomes; output wrapping is explained above. Tests additionally cover external cancellation, deadline provenance, nested scopes, normal completion, cancellation suppression, and direct cancellation of a shielded child. No elapsed-time ceiling was asserted. All five primary-source URLs returned HTTP 200, with linked fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 57 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the stated demonstrations. Real remote effects, other runtimes, repeated/simultaneous cancellation races, and failing external cleanup were not exercised; their limits are described without claiming local production verification.

Verified on: 2026-12-10
