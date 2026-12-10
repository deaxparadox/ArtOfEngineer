<a id="topic-2-3-4"></a>

# 2.3.4 Blocking calls in async code and run_in_executor

An async document handler calls an older synchronous client. While the client waits, unrelated requests stop progressing on the same event loop. Moving the call into a worker thread helps, but a timeout introduces another problem: the handler releases its resources while that worker still uses them. A later change loses the request ID in worker logs.

Offloading solves one specific problem: suitable work executes away from the loop's thread. It does not automatically solve client thread safety, cancellation, context propagation, admission control, or shutdown. We will construct the boundary and inspect each responsibility separately.

**Scope:** [2.3.4 Blocking calls in async code and run_in_executor](README.md#topic-2-3-4): recognizing loop-blocking work, executor submission, `to_thread`, argument binding, result/error delivery, context variables, cross-thread notification, worker ownership after cancellation, pool lifecycle, and capacity pitfalls. Process-pool construction is already developed in [2.2.3](QA-2.2.3-threads-processes-and-asyncio.md#topic-2-2-3); queue/semaphore implementations belong to [2.3.6](README.md#topic-2-3-6).

**Prerequisites:** [2.3.1 Coroutine and loop execution](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), [2.3.2 Task ownership](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2), and [2.3.3 Cancellation and shielding](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3). The GIL qualification from [2.2.1](QA-2.2.1-gil.md#topic-2-2-1) still applies: threads do not automatically parallelize pure-Python CPU work on this conventional interpreter.

**Setup:** CPython 3.13.11 on Linux, GIL enabled; standard library only. Guided Python blocks are independently runnable. Save the complete script and appendix as named below. The full example has at most a few controlled submissions, one loop thread, an explicitly owned two-thread pool, and a default pool used only for the context demonstration. Worker gates use a five-second fixture safety timeout, not a service latency guarantee. No real client, network throughput, or production cancellation race is measured. Scenarios are hypothetical.

## 2.3.4.1 Find the operation that occupies the loop thread

An async function still executes ordinary Python statements on its event-loop thread until it suspends. Calling a blocking client, `time.sleep`, or a long synchronous parsing function there occupies that thread. Other tasks on that loop cannot run their Python continuations during the call.

A blocking operation may release the GIL internally and still block the loop. The GIL and the loop's thread are different boundaries: another operating-system thread may execute Python while the thread running this event loop remains trapped in the synchronous call. An `async def` wrapper does not move the call anywhere.

```python
# Partial, deliberately blocking counterexample.
async def title(document_id):
    return synchronous_client.fetch_title(document_id)
```

Nor does `await asyncio.sleep(0)` immediately before the call help once the blocking call begins. It creates an earlier scheduling opportunity but does not change where the subsequent function executes. Diagnose the expensive call itself, including third-party logging, compression, or filesystem work that may occur under an otherwise async-looking interface.

The intended thread-offload path is:

```text
loop thread: submit -> await pending result -> resume
                    |                       ^
                    v                       |
worker thread:      call blocking function -> finish
```

The loop can process other ready work while awaiting the result. The worker can still block on its operation. If the work is a long pure-Python calculation, a process may be the better execution boundary for throughput, while offloading to a thread can still change responsiveness. Measure both rather than equating “not on the loop” with “uses more CPU cores.”

## 2.3.4.2 Pass a callable to run_in_executor, not its result

`loop.run_in_executor(executor, function, *args)` submits a synchronous callable and returns an asyncio Future for its eventual result. Passing None selects the loop's default executor, normally a lazily created ThreadPoolExecutor. Passing an explicit thread or process executor selects that boundary instead.

Submission occurs when `run_in_executor` is called; it is not delayed until the returned Future is awaited. The job may begin whenever a worker is available. The Future is the loop-facing result handle, not an instruction that runs the entire function on the loop when awaited.

The most consequential distinction is between these partial calls:

```python
# Partial correct submission: pass the callable and argument.
future = loop.run_in_executor(pool, blocking_fetch, document_id)
```

```python
# Partial incorrect submission: Python evaluates this call first.
future = loop.run_in_executor(pool, blocking_fetch(document_id))
```

In the second fragment, Python evaluates `blocking_fetch(document_id)` before entering `run_in_executor`. The blocking work therefore already happened on the caller's thread. Its returned value is then passed where a callable was expected. Offloading cannot undo that earlier evaluation.

The executor interface accepts positional function arguments. To pass a keyword-only argument, `functools.partial` creates a new callable with selected arguments already bound. `asyncio.to_thread` is a higher-level alternative for the default thread pool: it accepts positional and keyword arguments directly and returns a coroutine.

This guided block is independently runnable:

```python
import asyncio
from functools import partial


def blocking_title(document_id, *, prefix):
    return f"{prefix} {document_id}"


async def main():
    loop = asyncio.get_running_loop()
    call = partial(blocking_title, 2, prefix="Document")
    via_executor = await loop.run_in_executor(None, call)
    via_thread = await asyncio.to_thread(blocking_title, 2, prefix="Document")
    assert via_executor == via_thread == "Document 2"

asyncio.run(main())
```

The function is intentionally small so the example isolates argument binding; it does not demonstrate a measurable blocking delay or speedup. The complete implementation later uses an actual worker-side wait so we can observe the loop progressing while that worker remains occupied.

Do not pass an async function to a thread executor expecting it to run the coroutine. On the tested CPython build, run_in_executor with debug mode enabled rejects such a function immediately with TypeError. With debug mode disabled, calling that function in the worker creates a coroutine object and returns it without driving its body. The loop-facing await then yields that coroutine object rather than the intended title, potentially leaving never-awaited work. The appendix verifies both paths. An async-capable client should normally be awaited through its existing loop instead of being treated as a synchronous callable.

### 2.3.4.2.1 Submission timing differs for to_thread

`asyncio.to_thread(function, ...)` creates a coroutine. Its work is submitted when that coroutine executes, such as when it is awaited or scheduled as a Task. Merely storing the coroutine object has not submitted the blocking function.

```python
# Partial comparison; pool and function are already defined.
submitted = loop.run_in_executor(pool, blocking_fetch, 2)
deferred = asyncio.to_thread(blocking_fetch, 2)
```

The first line already requests execution. The second creates deferred work. Starting a Task for the second can schedule it before its result is awaited, but then Task ownership rules apply. Do not infer that two operations overlap if the code awaits one before the other is even submitted.

| Property | run_in_executor | to_thread |
| --- | --- | --- |
| Returned object | asyncio Future | Coroutine |
| Submission point | The call itself | When the coroutine executes |
| Executor selection | Explicit executor or default | Loop's default thread executor |
| Keyword arguments to function | Bind them in a callable | Accepted directly |
| Current context propagation | Arrange explicitly when needed | Copied by the standard implementation |

The context distinction matters even if both calls reach the same pool. We will verify it on the stated interpreter rather than assume every execution boundary carries request-local state.

## 2.3.4.3 Carry request context deliberately

A **context variable** holds a value in the current execution context, allowing request-local state such as a diagnostic request ID to remain distinct across concurrent tasks. It is not simply a global variable whose latest value every thread reads. `ContextVar.get` reads the current context's value, or its declared default when no value is set.

`to_thread` copies the current context when its coroutine runs and executes the function under that copy. Calling `run_in_executor` directly on the target conventional CPython build does not automatically copy the submitting task's context. A reused worker may have its own context state; do not assume it contains the desired request identity.

To propagate explicitly, obtain a separate `contextvars.copy_context()` for the job and submit a callable that invokes `context.run(function, ...)`. That enters the copied context for this invocation and restores the worker's prior context afterward. Do not concurrently enter the very same Context object from multiple workers; create a copy per submission.

A copied context does not deep-copy the objects stored in it. If a context variable holds a mutable dictionary, copies can still refer to the same dictionary. Use it for deliberately scoped values, not as a replacement for client thread safety or data isolation. Also, a request ID carried to a worker is diagnostic context, not proof that an authorization decision remains valid.

The complete example records three values: the context seen by a deferred to_thread call, the value seen by a fresh explicit pool worker without propagation, and the value seen with an explicit snapshot. The worker functions only read that context variable, so they do not contaminate the pool for later jobs.

**Try it:** set a request ID to A, create a to_thread coroutine without scheduling it, change the ID to B, then await the coroutine. Which value does the tested implementation copy?

**Answer:** B, because the coroutine executes and copies context at the await, not at the earlier creation of the coroutine object. If capture at the earlier point matters, make that snapshot explicit or deliberately schedule work under the intended task context.

## 2.3.4.4 Keep thread ownership after the awaiter leaves

There are two distinct result abstractions. A `concurrent.futures.Future` represents executor work and has a blocking `result` interface. `run_in_executor` returns an asyncio Future suitable for awaiting in the loop. Cancellation of the loop-facing await can request cancellation of underlying work, but a thread call that is already running cannot be stopped merely by cancelling its Future.

Never call a pending executor Future's synchronous `.result()` on the loop thread to wait for it. That recreates the blocking problem. Use the asyncio bridge; if a design submits directly to an executor, `asyncio.wrap_future` can adapt its concurrent Future for awaiting.

After caller cancellation, the loop-facing wrapper can be cancelled while the function continues in its worker. A cancelled wrapper is not evidence that a buffer, connection, or client instance is no longer in use. The operation's actual lifetime and its result/error still require an owner.

Our full cancellation experiment intentionally retains the loop-facing Future returned by run_in_executor and shields that Future from the request Task's cancellation. The request ends with CancelledError; the coordinator confirms the worker is still waiting, then releases it and collects its real result. Shielding is used to demonstrate an explicit local owner, not to recommend that arbitrary requests spawn protected work indefinitely.

For real calls, use the client's operation-specific timeout or stop mechanism where available. A threading.Event can implement a cooperative stop flag only if the function checks it at suitable points; it cannot interrupt arbitrary native I/O. Retry and reconciliation policies must still account for external effects that may already have happened.

**Predict a flaw:** a request holds an async concurrency permit while awaiting a worker. On timeout, its finally returns the permit, but the worker keeps running. Does the permit still bound live worker operations?

**Answer:** not by that request-lifetime rule. New requests can reuse the permit while earlier timed-out calls continue, so actual outstanding operations can exceed the intended cap. A capacity design must account for actual worker completion or a verified stop contract. We will build queue/admission mechanisms in 2.3.6; neither a small thread pool nor shielding alone bounds every pending request.

## 2.3.4.5 Construct a worker that exposes the handoff

The controlled worker will signal that it started, wait on a thread-safe gate, and return a title plus its thread identity. The loop can observe startup without blocking itself because the worker schedules a notification using `loop.call_soon_threadsafe`.

There are two kinds of Event in this example. `threading.Event` is used for the gate the worker blocks on; its `wait` belongs in that worker. `asyncio.Event` is used for the notification the loop awaits. The worker does not call the asyncio Event's `set` directly from its own thread; it asks the loop to perform that action safely.

The consequential partial fragment is:

```python
# Partial worker-thread body; self.loop is its owning loop.
self.loop.call_soon_threadsafe(self.started.set)
if not self.release.wait(timeout=5):
    raise TimeoutError("test worker gate was not released")
return f"Document {document_id}", threading.get_ident()
```

If the worker has reached its gate and the loop still executes coordinator code before opening it, we have direct evidence that the loop progressed while the worker was occupied. Thread identities establish a different thread, not extra CPU parallelism. The five-second timeout prevents an accidentally abandoned fixture from waiting forever; slow scheduling can fail the fixture, so this is not a response-time specification.

### 2.3.4.5.1 Complete runnable implementation

Save as `offload_flow.py`, then run `python3 offload_flow.py`. The application owns its explicit pool outside `asyncio.run`. Its synchronous final shutdown therefore occurs after this demonstration's loop has finished, and the demonstrations collect their worker results before that loop closes.

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
import contextvars
import threading

request_id = contextvars.ContextVar("request_id", default="unset")


class ControlledLookup:
    def __init__(self, loop):
        self.loop = loop
        self.started = asyncio.Event()
        self.release = threading.Event()

    def run(self, document_id, *, fail=False):
        self.loop.call_soon_threadsafe(self.started.set)
        if not self.release.wait(timeout=5):
            raise TimeoutError("test worker gate was not released")
        if fail:
            raise LookupError("document unavailable")
        return f"Document {document_id}", threading.get_ident()


async def responsive_demo(pool):
    loop = asyncio.get_running_loop()
    loop_thread = threading.get_ident()
    lookup = ControlledLookup(loop)
    future = loop.run_in_executor(pool, lookup.run, 2)
    try:
        await lookup.started.wait()
        progressed_while_pending = not future.done()
        lookup.release.set()
        title, worker_thread = await asyncio.shield(future)
        return title, worker_thread != loop_thread, progressed_while_pending
    finally:
        lookup.release.set()
        await asyncio.gather(future, return_exceptions=True)


async def cancelled_request_demo(pool):
    loop = asyncio.get_running_loop()
    lookup = ControlledLookup(loop)
    future = loop.run_in_executor(pool, lookup.run, 2)
    waiter_started = asyncio.Event()

    async def request_waiter():
        waiter_started.set()
        return await asyncio.shield(future)

    request = asyncio.create_task(request_waiter())
    try:
        await lookup.started.wait()
        await waiter_started.wait()
        request.cancel()
        try:
            await request
        except asyncio.CancelledError:
            pass
        worker_pending = not future.done()
        lookup.release.set()
        title, _ = await asyncio.shield(future)
        return request.cancelled(), worker_pending, title
    finally:
        lookup.release.set()
        if not request.done():
            request.cancel()
        await asyncio.gather(request, future, return_exceptions=True)


async def context_demo(pool):
    loop = asyncio.get_running_loop()
    token = request_id.set("A")
    try:
        deferred = asyncio.to_thread(request_id.get)
        request_id.set("B")
        via_to_thread = await deferred
        raw_executor = await loop.run_in_executor(pool, request_id.get)
        snapshot = contextvars.copy_context()
        request_id.set("C")
        explicit_context = await loop.run_in_executor(pool, snapshot.run, request_id.get)
        return via_to_thread, raw_executor, explicit_context
    finally:
        request_id.reset(token)


async def main(pool):
    print("title/different thread/loop progressed:", await responsive_demo(pool))
    print("request cancelled/worker pending/result:", await cancelled_request_demo(pool))
    print("deferred/raw/explicit context:", await context_demo(pool))


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="titles") as pool:
        asyncio.run(main(pool), debug=True)
```

The controlled worker accepts trusted fixture arguments; this is not a public request-validation interface. `responsive_demo` submits before its first await. Once the loop receives `started`, it records that the worker result remains pending and opens the gate. The title arrives through the Future, with the worker thread's identity as evidence about where execution happened.

`cancelled_request_demo` ensures both the worker and the request waiter have entered before cancelling the request. The shield preserves the retained Future, so a coordinator still has a usable result path. Opening the gate and awaiting that Future observes completion instead of using loop shutdown as a substitute for ownership. No statement here implies that direct cancellation could forcibly terminate the thread.

In `context_demo`, the deferred call executes after the request ID changes to B. The fresh explicit pool's workers have no request ID binding, so the unpropagated read returns `unset`. The explicit snapshot captured B before the main context changed to C. The snapshot's `run` restores the worker context afterward. `reset(token)` restores the caller's original context, so running the demonstration does not leave its fixture request ID installed.

The cleanup blocks open controlled gates and collect local outcomes under ordinary unwinding. They do not guarantee resilience to repeated cancellation, an uncooperative client, or shutdown after the loop has already closed. Production ownership must settle callbacks and operations before their loop/client resources disappear.

Expected values, displayed with wrapping for readability, are:

```text
title/different thread/loop progressed:
('Document 2', True, True)
request cancelled/worker pending/result:
(True, True, 'Document 2')
deferred/raw/explicit context: ('B', 'unset', 'B')
```

The actual script prints each labeled value on one line. The booleans establish distinct threads and progress while a worker was pending; they are not a benchmark or a claim that every request remains responsive under load.

## 2.3.4.6 Own capacity, failures, and shutdown at the same boundary

A pool's worker limit bounds concurrently executing calls, not all queued submissions. A small pool can still accumulate many pending jobs and their payloads. A timeout that ends an await may leave both running work and queued work needing reconciliation. Bound admission and account for outstanding operations, as distinct from the number of active request Tasks.

Using the default pool is convenient, but it shares capacity with other users of that loop's executor. Python's documented `getaddrinfo` integration also uses the default thread pool, so a saturated default pool can delay name-resolution work. A deliberately owned pool can isolate one workload's worker capacity; it does not by itself cap the submission queue or make the downstream service faster.

Executor shutdown is another blocking operation. `ThreadPoolExecutor`'s context manager waits for outstanding work on exit. Putting that synchronous `with` inside a request coroutine can block its event loop during shutdown, even if the function body correctly offloaded the call. `shutdown(wait=False)` is not a magic thread-stop operation either. Design pool lifetime at application startup/shutdown and define how active jobs settle before dependencies are closed.

A worker failure reaches its asyncio awaiter through the result Future. If the awaiter is cancelled and the result path is discarded, somebody still needs to retrieve/report eventual failure according to the application's lifecycle. Log one deliberate diagnostic with enough operation identity to investigate; avoid silently converting every exception into an empty title. The exception lesson explains why that would hide outages and programming errors.

Thread offloading also preserves sharing. A client's thread-local connection, a thread-affine object that must be used on its creating thread, or an async session tied to the loop cannot simply be passed around because a pool exists. Verify the library's documented usage contract. For a client intended to be single-threaded, use an appropriate owned execution path or obtain a compatible interface rather than assuming arbitrary pool workers are interchangeable.

Finally, avoid nested waits that exhaust a pool. With one worker, function A can submit B to the same pool and block on B's synchronous result. B cannot run until A releases that sole worker:

```text
worker A waits for B
        |
        v
B queued for the only worker
        |
        v
worker still occupied by A
```

That is a deadlock, not a slow event loop. Increasing thread counts can merely postpone a design that consumes every available worker while waiting for dependent jobs. Keep dependency coordination in a layer that can wait without occupying the scarce worker resource.

**Independent exercise:** an async endpoint starts a blocking upload through the default executor, times out, releases a concurrency permit, closes its client, and retries using the same mutable buffer. Identify the remaining owners and a safer design direction.

**Solution:** the worker can still own the client and buffer after the request wait ends. Releasing the permit can admit additional operations while old ones continue; closing/reusing those resources races the live call. Track actual operation completion under an application owner, use the client's supported timeouts/stop policy, and avoid reusing or closing worker-owned state prematurely. Bound admission, consider workload-specific executor capacity, and reconcile unknown external effects before retrying. An async-native interface may simplify waiting but still needs those ownership and failure contracts.

Offloading is reliable when the loop-facing wait and the worker's real lifetime are both accounted for. Move the work to the right execution boundary, then keep its context, resources, capacity, and outcome owned until it has actually settled.

## 2.3.4.7 Appendix: focused offload and ownership checks

Save as `test_offload_flow.py` beside the complete script. Run `python3 -W error::RuntimeWarning -m unittest -v test_offload_flow.py`. Each test owns its explicit pool outside the standalone runner, so synchronous pool shutdown happens outside the loop. The incorrect async-function submission is checked with debug both enabled and disabled because the target implementation validates it differently. No timing ratio or response-time ceiling is asserted.

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import inspect
import unittest

from offload_flow import (
    ControlledLookup, cancelled_request_demo, context_demo, request_id,
    responsive_demo,
)


class OffloadFlowTests(unittest.TestCase):
    def test_loop_progresses_while_worker_is_pending(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = asyncio.run(responsive_demo(pool), debug=True)
        self.assertEqual(result, ("Document 2", True, True))

    def test_cancelled_request_keeps_an_owned_worker_result(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = asyncio.run(cancelled_request_demo(pool), debug=True)
        self.assertEqual(result, (True, True, "Document 2"))

    def test_context_capture_and_explicit_propagation(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = asyncio.run(context_demo(pool), debug=True)
        self.assertEqual(result, ("B", "unset", "B"))
        self.assertEqual(request_id.get(), "unset")

    def test_worker_error_reaches_awaiter(self):
        async def exercise(pool):
            loop = asyncio.get_running_loop()
            lookup = ControlledLookup(loop)
            call = partial(lookup.run, 2, fail=True)
            future = loop.run_in_executor(pool, call)
            try:
                await lookup.started.wait()
                lookup.release.set()
                with self.assertRaisesRegex(LookupError, "unavailable"):
                    await future
            finally:
                lookup.release.set()
                await asyncio.gather(future, return_exceptions=True)

        with ThreadPoolExecutor(max_workers=1) as pool:
            asyncio.run(exercise(pool), debug=True)

    def test_to_thread_is_deferred_until_its_coroutine_runs(self):
        async def exercise():
            called = []
            work = asyncio.to_thread(called.append, "worker")
            try:
                self.assertEqual(called, [])
                await work
            finally:
                work.close()
            self.assertEqual(called, ["worker"])

        asyncio.run(exercise(), debug=True)

    def test_executor_call_submits_before_future_is_awaited(self):
        async def exercise(pool):
            loop = asyncio.get_running_loop()
            lookup = ControlledLookup(loop)
            future = loop.run_in_executor(pool, lookup.run, 2)
            try:
                await lookup.started.wait()
                self.assertFalse(future.done())
                lookup.release.set()
                self.assertEqual((await future)[0], "Document 2")
            finally:
                lookup.release.set()
                await asyncio.gather(future, return_exceptions=True)

        with ThreadPoolExecutor(max_workers=1) as pool:
            asyncio.run(exercise(pool), debug=True)

    def test_cancelled_wrapper_does_not_stop_running_thread(self):
        async def exercise(pool):
            loop = asyncio.get_running_loop()
            lookup = ControlledLookup(loop)
            underlying = pool.submit(lookup.run, 2)
            wrapper = asyncio.wrap_future(underlying)
            try:
                await lookup.started.wait()
                wrapper.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await wrapper
                self.assertTrue(underlying.running())
                self.assertFalse(underlying.cancel())
                lookup.release.set()
                result = await asyncio.wrap_future(underlying)
                self.assertEqual(result[0], "Document 2")
            finally:
                lookup.release.set()
                await asyncio.gather(asyncio.wrap_future(underlying),
                                     return_exceptions=True)

        with ThreadPoolExecutor(max_workers=1) as pool:
            asyncio.run(exercise(pool), debug=True)

    def test_async_function_returns_coroutine_when_debug_is_disabled(self):
        events = []

        async def async_title():
            events.append("body ran")
            return "Document 2"

        async def exercise(pool):
            loop = asyncio.get_running_loop()
            returned = await loop.run_in_executor(pool, async_title)
            try:
                self.assertTrue(inspect.iscoroutine(returned))
                self.assertEqual(events, [])
            finally:
                returned.close()

        with ThreadPoolExecutor(max_workers=1) as pool:
            asyncio.run(exercise(pool), debug=False)

    def test_debug_mode_rejects_async_function_submission(self):
        async def async_title():
            return "Document 2"

        async def exercise(pool):
            loop = asyncio.get_running_loop()
            with self.assertRaisesRegex(TypeError, "coroutines cannot be used"):
                loop.run_in_executor(pool, async_title)

        with ThreadPoolExecutor(max_workers=1) as pool:
            asyncio.run(exercise(pool), debug=True)


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13: Event loop, executing code in thread or process pools](https://docs.python.org/3.13/library/asyncio-eventloop.html#executing-code-in-thread-or-process-pools). Supports executor selection, argument binding, returned Future, default-executor lifecycle, thread-safe scheduling, and the documented default-pool interaction with name resolution.
- Python Software Foundation, [Python 3.13: asyncio.to_thread](https://docs.python.org/3.13/library/asyncio-task.html#asyncio.to_thread) and [implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/threads.py). Support deferred coroutine execution, keyword arguments, context-copy timing, default-thread execution, and GIL-related qualifications.
- Python Software Foundation, [Event-loop implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/base_events.py). Supports immediate executor submission, debug-mode rejection of async callables, and asyncio-Future wrapping on the tested version, distinct from to_thread's deferred coroutine.
- Python Software Foundation, [Python 3.13: Developing with asyncio](https://docs.python.org/3.13/library/asyncio-dev.html#concurrency-and-multithreading). Supports the effects of blocking the loop, cross-thread API rules, and offloading unsuitable work.
- Python Software Foundation, [Python 3.13: concurrent.futures](https://docs.python.org/3.13/library/concurrent.futures.html). Supports worker/result semantics, cancellation limits for running calls, executor shutdown, and documented nested-worker deadlock examples.
- Python Software Foundation, [Python 3.13: contextvars](https://docs.python.org/3.13/library/contextvars.html). Supports context-local values, copied contexts, thread boundaries, restoration, and restrictions on concurrent Context entry. No client-specific thread-safety guarantee is assumed.

- Python Software Foundation, [Python 3.13: asyncio Futures](https://docs.python.org/3.13/library/asyncio-future.html). Supports adapting a retained executor Future with wrap_future and distinguishing loop-facing result state from the worker operation's own state.

Verification: the independent argument-binding example, all three complete-program demonstrations, and all nine focused tests passed on Linux with conventional CPython 3.13.11. RuntimeWarning was configured as an error. The complete program and normal paths used asyncio debug mode; the deliberately incorrect async-callable test checked debug both enabled and disabled and verified the documented-in-source distinction. Recorded values match the displayed loop-progress, worker-lifetime, and context observations. Tests also cover worker errors, deferred/immediate submission, a cancelled wrapper with a still-running retained executor Future, and closing an unexecuted returned coroutine. All eight primary-source URLs returned HTTP 200, with linked fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 58 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the stated examples. Real client thread safety, service load/name-resolution contention, repeated cancellation/shutdown races, and remote effects were not exercised; no production performance or client-specific guarantee is claimed.

Verified on: 2026-12-10
