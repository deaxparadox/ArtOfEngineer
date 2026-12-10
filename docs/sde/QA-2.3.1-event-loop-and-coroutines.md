<a id="topic-2-3-1"></a>

# 2.3.1 Event loop and coroutines

A handler calls an async document lookup, then tries to uppercase its result. Instead of a title, it has a coroutine object. Adding `await` fixes that error, but another surprise follows: two lookups still happen one after the other. Finally, a slow synchronous helper makes unrelated async work stop progressing. These are not three unrelated quirks. They come from confusing a description of work, its execution, and the points at which execution can suspend.

We will follow one title lookup from creation to completion. A controlled callback will supply its result, making the handoff between coroutine and event loop visible without a network service or a timing-dependent demonstration.

**Scope:** [2.3.1 Event loop and coroutines](README.md#topic-2-3-1): coroutine functions and objects, awaitables, execution and suspension, loop callbacks, a minimal Future bridge, return/error propagation, coroutine lifetime, and top-level runner ownership. Tasks are named only as the execution driver needed to explain the mechanism. Scheduling multiple tasks, `gather`, and `TaskGroup` belong to [2.3.2](README.md#topic-2-3-2); timeout/cancellation policy belongs to [2.3.3](README.md#topic-2-3-3).

**Prerequisites:** functions, return values, and exceptions from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17); cleanup with `finally` from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14); and the execution-model distinction in [2.2.3](QA-2.2.3-threads-processes-and-asyncio.md#topic-2-2-3). That lesson introduced async-capable waiting as a design choice. This one develops the underlying execution path instead of repeating its thread/process comparison.

**Setup:** CPython 3.13.11 on Linux; standard library only, default asyncio behavior. Run guided Python blocks independently as standalone scripts. The complete implementation and appendix are saved as the named files. Callbacks run on the same loop thread, and there are no external threads, real I/O operations, custom event loops, or eager task factories. The examples are hypothetical teaching adapters, not a production document client. No latency or throughput benchmark is claimed.

## 2.3.1.1 Calling creates a coroutine; driving it executes the body

An ordinary function call usually begins executing the function immediately. An **async function**, declared with `async def`, is a **coroutine function**. Calling it creates a **coroutine object** that represents that particular invocation and retains the information needed to execute it. Creating the object does not execute its body.

This guided example makes that separation observable:

```python
import inspect


async def read_title(events):
    events.append("lookup entered")
    return "Document 2"

events = []
work = read_title(events)
assert inspect.iscoroutine(work)
assert inspect.getcoroutinestate(work) == inspect.CORO_CREATED
assert events == []
work.close()
assert inspect.getcoroutinestate(work) == inspect.CORO_CLOSED
assert events == []
```

`events` records what actually ran. Calling `read_title(events)` created work, but the empty list proves the first body statement did not run. `inspect.getcoroutinestate` exposes a coroutine's lifecycle state on the target runtime. Here we deliberately close the unused object so the teaching example does not leave abandoned work or produce a never-awaited warning.

Closing an unstarted coroutine is not a way to retrieve its result or run its body. In real application code, arrange for the coroutine to be awaited or scheduled under an explicit owner. Silencing a warning by discarding the object does not perform the intended lookup.

The function, its invocation object, and the eventual result are three different things:

```text
read_title          coroutine function
read_title(events)  coroutine object for one invocation
await that object   execution leading to a result or error
```

The last line is a conceptual relationship, not standalone Python syntax. A coroutine must be driven by an appropriate execution context. For a standalone asyncio script, `asyncio.run` supplies that context. Inside an async function already executing under the application, `await` can drive a child coroutine.

**Try it:** call `read_title(events)` twice without awaiting either object. Have you done two lookups, and may you ignore both returned objects?

**Answer:** you have created two invocation objects, but neither body has run. You must give each an intended execution/lifetime or close deliberately unused objects; merely counting calls does not prove work occurred.

## 2.3.1.2 Awaiting a child is an execution relationship, not a new thread

An **awaitable** is an object that can participate in an `await` expression. Native coroutine objects, asyncio Tasks, and asyncio Futures are important examples. A Task drives a coroutine's execution; a Future represents a result that may become available later. We will give the Future a concrete job shortly.

An ordinary string is not awaitable just because it came from an async-looking API. Once `await lookup()` produces a string, use that string normally. Writing `await title` afterward is a type error, not a second asynchronous step.

Calling a child coroutine through `await` does not automatically create another Task or operating-system thread. The current Task can drive the caller and its directly awaited child as one chain of execution. If the child returns without suspending, execution continues straight back into its caller.

This independently runnable block puts another callback in the loop's ready work, then awaits a child that has nothing to wait for:

```python
import asyncio


async def ready_title(events):
    events.append("child entered")
    return "Document 2"


async def demonstrate():
    events = []
    loop = asyncio.get_running_loop()
    loop.call_soon(events.append, "other callback")
    events.append("before await")
    title = await ready_title(events)
    events.append("after await")
    assert title == "Document 2"
    assert events == ["before await", "child entered", "after await"]
    await asyncio.sleep(0)
    assert events[-1] == "other callback"

asyncio.run(demonstrate())
```

A **callback** is a callable registered to run later. `loop.call_soon` registers it rather than calling it inline. Here its first argument is the callable `events.append`; the following argument supplies the value that will be passed to that callable. `get_running_loop` retrieves the loop executing this coroutine; outside an appropriate running-loop context it raises RuntimeError.

Despite having ready callback work, the loop does not interrupt the child in this example. The child immediately returns, so the caller appends `after await` before suspending. `asyncio.sleep(0)` then deliberately suspends the current task and allows other work to run. It is a demonstration of yielding, not a scheduling or rate-control strategy for a production worker.

This is why “every await yields” is an unreliable rule. Awaiting an already available result can complete inline. A long loop awaiting an immediately returning coroutine may still monopolize the loop's thread. Fix the work's actual execution boundary rather than sprinkling await expressions into otherwise synchronous computation.

## 2.3.1.3 Expose a real suspension with a pending result

An event loop coordinates work that is ready to run and operations whose completion is still pending. When nothing relevant is ready, a real loop can wait for events from its supported I/O mechanisms or timers. It does not need to repeatedly run every waiting coroutine to ask whether a socket has received bytes.

The exact implementation depends on the loop and platform. Our simplified model is:

```text
ready callback/task step -> execute until return or suspension
pending operation       -> wait for completion notification
completion              -> make continuation ready
ready continuation      -> resume coroutine chain
```

A **continuation** is the remaining execution to perform after a suspension point. It includes where execution should resume and the local state needed there. Suspending a coroutine preserves that state; it does not restart the function at its first line.

To see the handoff, use an asyncio Future. A Future is initially pending; completing it supplies a result or an exception. Awaiting a pending Future lets the current Task suspend until the result is available. The Future does not itself perform a network operation or calculate a title. Something else must complete it.

This guided block is independently runnable:

```python
import asyncio


async def title_from_callback(events):
    loop = asyncio.get_running_loop()
    completion = loop.create_future()

    def deliver():
        events.append("callback entered")
        completion.set_result("Document 2")
        events.append("callback returned")

    loop.call_soon(deliver)
    events.append("before pending await")
    title = await completion
    events.append("resumed with title")
    return title


events = []
assert asyncio.run(title_from_callback(events)) == "Document 2"
assert events == [
    "before pending await", "callback entered",
    "callback returned", "resumed with title",
]
```

Follow the state on this exact input. The coroutine creates a pending Future and schedules `deliver`, then records `before pending await`. Awaiting that unfinished Future suspends its execution. The loop can now call `deliver`. Setting the result makes the awaiting continuation ready; it does not run that continuation inside the middle of this callback. The callback finishes recording `callback returned` before the coroutine records `resumed with title`.

This is event-driven progress without another worker thread. All list appends in this example happen on the loop's thread. No assertion depends on a particular number of milliseconds passing or on a guessed order of independent network responses.

The Future is deliberately created with `loop.create_future`, keeping its association with the current loop explicit. Application code normally awaits operations supplied by a library rather than exposes low-level Future objects in its public interface. We construct one here because it makes the mechanism inspectable.

**Predict the failure:** delete the `set_result` call but keep awaiting the Future. Does the loop infer the title from the callback's return value?

**Answer:** no. The callback's return is not the Future's result. Unless something else completes or cancels the pending operation, the await has no successful completion path. That is a broken adapter contract, not evidence that `await` will eventually discover an answer.

## 2.3.1.4 Preserve return values, errors, and cleanup across the await

A completed await expression either produces the result or raises the awaited operation's failure. The ordinary `try`/`except`/`finally` reasoning from 2.1.17 still applies across that boundary. The suspension changes when progress happens, not whether cleanup has an owner.

Suppose a title provider reports an unknown document. Raising LookupError inside an unrelated loop callback is not equivalent to completing the Future with that error. An unhandled callback exception is reported through the loop's exception-handling mechanism; it does not automatically supply an exception to every coroutine waiting for some other object. Our adapter must use `completion.set_exception(error)` so awaiting that completion observes the failure.

The partial completion decision will be:

```python
# Partial fragment inside the delivery callback.
if fail:
    completion.set_exception(LookupError("document title unavailable"))
else:
    completion.set_result(f"Document {document_id}")
```

There is one delivery callback for one invocation. Completing an already finished Future is an invalid state transition. The complete example checks `completion.done()` before attempting delivery. It also cancels its scheduled callback handle during cleanup if that callback has not already run. These are local lifecycle protections, not an implementation of provider timeouts, retries, or cancellation policy.

The callback executes entirely on this loop thread. A real adapter receiving completion from another thread must use the loop's thread-safe submission mechanism and verify its own shutdown/race rules; asyncio Futures are not generally thread-safe. Do not copy this adapter into an arbitrary threaded client without extending that contract.

### 2.3.1.4.1 Complete runnable implementation

Save as `coroutine_flow.py` and run `python3 coroutine_flow.py`. The callback simulates completion on the loop, not an external service's response. This implementation replaces the earlier fragments and supplies the functions imported by the appendix.

```python
import asyncio
import inspect


async def title_later(document_id, events, *, fail=False):
    if type(document_id) is not int or not 0 <= document_id <= 1_000_000:
        raise ValueError("document_id must be an integer from 0 through 1000000")
    loop = asyncio.get_running_loop()
    completion = loop.create_future()

    def deliver():
        if completion.done():
            return
        events.append("delivery entered")
        if fail:
            completion.set_exception(LookupError("document title unavailable"))
        else:
            completion.set_result(f"Document {document_id}")
        events.append("delivery returned")

    handle = loop.call_soon(deliver)
    events.append("title waiting")
    try:
        title = await completion
        events.append("title resumed")
        return title
    finally:
        handle.cancel()
        events.append("title cleanup")


async def prepare_title(document_id, events, *, fail=False):
    events.append("prepare entered")
    try:
        title = await title_later(document_id, events, fail=fail)
        return title.upper()
    finally:
        events.append("prepare cleanup")


def main():
    events = []
    work = prepare_title(2, events)
    print("before:", inspect.getcoroutinestate(work))
    result = asyncio.run(work, debug=True)
    print("after:", inspect.getcoroutinestate(work))
    print("result:", result)
    print("events:")
    for event in events:
        print(event)


if __name__ == "__main__":
    main()
```

`document_id` is restricted to an illustrative integer domain, with booleans rejected explicitly. Because this validation is inside an async function, it happens when that coroutine executes, not merely when the object is created. `events` is the caller-owned sequential trace list. `fail` is a trusted test switch used to demonstrate failure delivery; it is not a real provider option.

`call_soon` returns a **Handle**, an object controlling that scheduled callback. Cancelling its handle can prevent a callback that has not run; it cannot undo a callback that already completed. On the normal path, our cleanup cancellation is therefore harmless. If the await exits early, the cleanup still relinquishes the local pending callback. Full task cancellation and external operation lifetime are separate questions deferred to 2.3.3.

When title delivery succeeds, the child coroutine resumes with `Document 2`, records its resumed state, and leaves through its finally block. `prepare_title` then uppercases the returned string, leaves through its own finally, and returns `DOCUMENT 2`. There is one directly awaited chain, not an independently scheduled task for each function call.

Expected output is:

```text
before: CORO_CREATED
after: CORO_CLOSED
result: DOCUMENT 2
events:
prepare entered
title waiting
delivery entered
delivery returned
title resumed
title cleanup
prepare cleanup
```

A failure completed with LookupError skips `title resumed`, runs both cleanup blocks, and reaches the awaiter as LookupError. A validation failure happens even earlier, before a Future or callback is created. Its caller's cleanup still runs. The appendix checks both paths rather than treating a successful trace as evidence about all failures.

## 2.3.1.5 Give each coroutine invocation a deliberate lifetime

The useful lifecycle states are created, running, suspended, and closed. A coroutine waiting on the pending Future is suspended with its execution state retained. Its Task can be waiting while the loop handles other ready work. Once the invocation returns or finishes by an uncaught exception, its coroutine object is closed.

A native coroutine object represents one execution. After it has completed, awaiting that same object again raises RuntimeError. Calling the async function again creates a fresh invocation. A completed asyncio Future is different: multiple awaits can observe its stored result. That difference is why a cache of completed values or suitable shared-result objects is not interchangeable with a cache of already-awaited coroutine objects.

| Object | What it represents | Important boundary |
| --- | --- | --- |
| Coroutine function | Definition of async behavior | Call creates an invocation object |
| Coroutine object | One invocation's execution state | Not reusable after completion |
| Task | Execution driver for a scheduled coroutine | Ownership and orchestration need policy |
| Future | A result/error completion state | Must be completed by its producer |
| Result string | Ordinary completed data | Not awaitable merely because delivery was async |

Do not manually call coroutine `send` methods or implement a busy loop around coroutine state inspection to replace asyncio scheduling. Those low-level mechanisms are useful in specialized tooling, but the loop, Task, and awaitable must agree on the suspension protocol. A hand-written driver that happens to finish one immediate coroutine is not a general async runtime.

Retained suspended work can also retain local objects, as the ownership lesson in 2.2.2 explained. An abandoned pending operation may keep payloads and resources alive, even while it uses little processor time. Low CPU usage does not establish that waiting work is harmless or bounded. Task ownership and limits must be designed explicitly when the application begins scheduling many operations.

**Try it:** you save `work = prepare_title(2, events)`, await it once successfully, then await `work` again to avoid a second lookup. Why is that an invalid cache design, and what could you store instead?

**Answer:** `work` is a completed one-use invocation, not the title. Store the returned immutable title if the application's freshness and ownership policy allows caching. Sharing a scheduled in-progress result introduces different failure/cancellation questions; it needs the task-lifetime design taught next.

## 2.3.1.6 Let the application own the loop boundary

`asyncio.run` is a convenient standalone entry point: it creates and manages the loop, runs the supplied coroutine, performs its shutdown responsibilities, and closes the loop. An asyncio application already has that owner. A library async function should normally participate by awaiting other operations rather than start and close nested loops.

Calling `asyncio.run` while another asyncio loop is running in the same thread raises RuntimeError. Synchronous command-line code can use it as shown; async handlers should await `prepare_title(...)` through their existing application. Notebooks may supply their own running-loop environment, so use the environment's documented top-level-await support instead of transplanting the standalone entry point unchanged.

Create loop-associated objects such as Futures within the intended running-loop context. Repeated independent `asyncio.run` calls create separate loop lifetimes; a pending object owned by an earlier loop is not a portable bridge between them. The tests below use fresh per-test loops and create their Futures inside those loops.

The loop also supplies scheduling opportunities, not a hard real-time deadline. A callback scheduled for soon cannot run while the same loop thread is trapped in a synchronous helper. A timer becoming due means its callback can become eligible; it does not guarantee immediate execution under arbitrary workload. A long CPU loop or `time.sleep` on the loop's thread blocks that progress even when the GIL allows some other thread to execute elsewhere.

For diagnostics, asyncio debug mode can reveal never-awaited work, wrong-thread API use, and slow callbacks. The complete script enables it to support investigation; debug mode is not proof that every operation is safe, nonblocking, or correctly owned. The execution-model lesson explains offloading, and [2.3.4](README.md#topic-2-3-4) will develop that implementation boundary in detail.

**Independent exercise:** a callback receives a title but merely returns it. Its awaiting coroutine remains pending. The team adds `await asyncio.sleep(0)` in several places and increases a thread pool. Identify the missing contract and explain why those changes do not supply it.

**Solution:** the producer must complete the exact awaited result object, here with `set_result` or `set_exception`. Yielding creates scheduling opportunities but supplies no missing completion. Extra worker threads are irrelevant unless they implement a defined producer path and hand completion safely back to the loop. Trace who owns and completes the awaited operation before tuning concurrency.

A coroutine preserves a computation that can pause; the loop arranges opportunities for that computation to continue. Reliable async code makes both the suspension point and the owner of its eventual completion explicit.

## 2.3.1.7 Appendix: focused execution and lifetime checks

Save as `test_coroutine_flow.py` beside the complete script. Run `python3 -W error::RuntimeWarning -m unittest -v test_coroutine_flow.py`. `IsolatedAsyncioTestCase` is the standard-library test class that runs async test methods under an isolated asyncio runner. The synchronous runner test separately checks the standalone loop boundary.

```python
import asyncio
import inspect
import unittest

from coroutine_flow import prepare_title, title_later


class CreationAndRunnerTests(unittest.TestCase):
    def test_creation_does_not_execute(self):
        events = []
        work = prepare_title(2, events)
        try:
            self.assertEqual(inspect.getcoroutinestate(work), inspect.CORO_CREATED)
            self.assertEqual(events, [])
        finally:
            work.close()
        self.assertEqual(inspect.getcoroutinestate(work), inspect.CORO_CLOSED)

    def test_standalone_runner_closes_its_loop(self):
        loops = []

        async def capture_loop():
            loops.append(asyncio.get_running_loop())
            return await prepare_title(2, [])

        self.assertEqual(asyncio.run(capture_loop()), "DOCUMENT 2")
        self.assertTrue(loops[0].is_closed())


class CoroutineFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_trace(self):
        events = []
        self.assertEqual(await prepare_title(2, events), "DOCUMENT 2")
        self.assertEqual(events, [
            "prepare entered", "title waiting", "delivery entered",
            "delivery returned", "title resumed", "title cleanup",
            "prepare cleanup",
        ])

    async def test_ready_child_does_not_yield(self):
        events = []
        loop = asyncio.get_running_loop()
        loop.call_soon(events.append, "callback")

        async def immediate():
            events.append("child")
            return "ready"

        self.assertEqual(await immediate(), "ready")
        self.assertEqual(events, ["child"])
        await asyncio.sleep(0)
        self.assertEqual(events, ["child", "callback"])

    async def test_delivered_error_runs_cleanup(self):
        events = []
        with self.assertRaisesRegex(LookupError, "unavailable"):
            await prepare_title(2, events, fail=True)
        self.assertEqual(events, [
            "prepare entered", "title waiting", "delivery entered",
            "delivery returned", "title cleanup", "prepare cleanup",
        ])

    async def test_invalid_ids_fail_before_callback_setup(self):
        for value in [True, -1, 1_000_001, "2"]:
            with self.subTest(value=value):
                events = []
                with self.assertRaises(ValueError):
                    await prepare_title(value, events)
                self.assertEqual(events, ["prepare entered", "prepare cleanup"])

    async def test_completed_coroutine_cannot_be_reawaited(self):
        work = title_later(2, [])
        self.assertEqual(await work, "Document 2")
        self.assertEqual(inspect.getcoroutinestate(work), inspect.CORO_CLOSED)
        with self.assertRaises(RuntimeError):
            await work
        self.assertEqual(await title_later(2, []), "Document 2")

    async def test_plain_result_is_not_awaitable(self):
        title = await title_later(2, [])
        with self.assertRaises(TypeError):
            await title

    async def test_future_result_can_be_awaited_again(self):
        loop = asyncio.get_running_loop()
        completion = loop.create_future()
        loop.call_soon(completion.set_result, "Document 2")
        self.assertEqual(await completion, "Document 2")
        self.assertEqual(await completion, "Document 2")


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html#coroutines). Supports coroutine creation versus execution, awaitables, Task-driven execution, cooperative scheduling, and the documented yielding behavior of sleep.
- Python Software Foundation, [Python 3.13: Event loop, scheduling callbacks](https://docs.python.org/3.13/library/asyncio-eventloop.html#scheduling-callbacks). Supports running-loop access, callback scheduling, Handle cancellation, thread-safe submission boundaries, and timer/scheduling qualifications.
- Python Software Foundation, [Python 3.13: Futures](https://docs.python.org/3.13/library/asyncio-future.html). Supports pending/completed result state, result/exception delivery, scheduled completion callbacks, repeated awaits, invalid completion, and thread-safety limitations. This lesson uses the lower-level interface to expose the mechanism, not as a public-client design recommendation.
- Python Software Foundation, [Python 3.13: Runners](https://docs.python.org/3.13/library/asyncio-runner.html). Supports standalone loop ownership, shutdown, closing, and restrictions on nested running loops.
- Python Software Foundation, [Python 3.13 Language Reference: Await expression](https://docs.python.org/3.13/reference/expressions.html#await-expression) and [inspect coroutine state](https://docs.python.org/3.13/library/inspect.html#current-state-of-generators-coroutines-and-asynchronous-generators). Support awaitable execution semantics and the inspected lifecycle states.
- Python Software Foundation, [Python 3.13: Developing with asyncio](https://docs.python.org/3.13/library/asyncio-dev.html) and [unittest.IsolatedAsyncioTestCase](https://docs.python.org/3.13/library/unittest.html#unittest.IsolatedAsyncioTestCase). Support debug-mode diagnostics, event-loop blocking/thread rules, and the test runner used here.

Verification: all three independent guided examples, the complete script with asyncio debug enabled, and all nine focused tests passed on Linux with CPython 3.13.11. RuntimeWarning was configured as an error during these runs. The printed creation/completion states, result, and event trace match the output shown. Tests cover inline versus pending awaits, callback/result ordering, error propagation and cleanup, validation, one-use coroutine behavior, repeated Future awaits, plain-value rejection, and standalone loop closing. All eight primary-source URLs returned HTTP 200; source fragments, local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 55 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain in the stated example. Execution boundaries not tested here include real I/O, cross-thread adapters, custom/eager runtimes, and production cancellation or shutdown races; their behavior is not claimed as a local experimental result.

Verified on: 2026-12-10
