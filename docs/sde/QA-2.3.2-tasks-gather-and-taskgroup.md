<a id="topic-2-3-2"></a>

# 2.3.2 Tasks, gather, and TaskGroup

A response needs two document titles. Both lookups begin, one fails, and the handler reports the failure. The other lookup keeps running after the handler thinks its work is over. In another version, returning an exception as an ordinary list element lets the handler accidentally send an error object as if it were a title.

Starting concurrent work is only the first decision. Someone must own its lifetime, retrieve its results, and decide what a failure means for its siblings. Tasks, `gather`, and `TaskGroup` give us different pieces of that contract.

**Scope:** [2.3.2 Tasks, gather, and TaskGroup](README.md#topic-2-3-2): creating and retaining Tasks, overlapping execution versus sequential awaits, result ordering, gather's failure policies, structured task ownership, sibling cancellation, exception groups, and resource bounds. Cancellation is introduced only as needed to explain group behavior; detailed deadlines, shielding, and cancellation races belong to [2.3.3](README.md#topic-2-3-3).

**Prerequisites:** [2.3.1 Event loop and coroutines](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), which explained suspension and completion; [2.1.17 Exceptions](QA-2.1.17-exceptions.md#topic-2-1-17), including exception groups and `except*`; and explicit cleanup from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14). All backend scenarios here are hypothetical.

**Setup:** CPython 3.13.11 on Linux, standard library only, default task scheduling with no eager task factory. Run guided Python blocks independently. Save the complete implementation and appendix as the named files. All work runs on one loop thread and uses controlled event signals instead of real network operations or guessed sleep durations. No production latency, provider cancellation, or throughput result is claimed.

## 2.3.2.1 Schedule two invocations before waiting for their results

The previous lesson showed that a coroutine object is an invocation waiting to be driven. An asyncio **Task** drives a coroutine under the running event loop. `asyncio.create_task(coroutine)` creates and schedules that driver and returns a reference to it. On the default scheduling configuration here, execution gets an opportunity when the current task yields; eager task factories can change startup timing, so do not design correctness around an assumed universal delay after creation.

Compare these partial fragments:

```python
# Partial sequential fragment: fetch is an async function.
first = await fetch("A")
second = await fetch("B")
```

```python
# Partial concurrent fragment: retain both created Tasks.
first_task = asyncio.create_task(fetch("A"), name="title:A")
second_task = asyncio.create_task(fetch("B"), name="title:B")
first = await first_task
second = await second_task
```

In the first version, B is not called until A returns. In the second, both Tasks exist before the first await. Waiting for A's result does not prevent B from progressing when the loop has opportunities to run it. Await order is not automatically start order or completion order. This partial example still needs a failure/cleanup policy; creating Tasks does not supply one.

A Task name is a diagnostic label, not a uniqueness constraint or a scheduling priority. Keep references to created Tasks and provide an owner that observes their eventual outcomes. The loop keeps weak references to Tasks; a discarded return value from `create_task` is not a reliable ownership design. Keeping a global set is also insufficient by itself if nobody retrieves failures or drains work during shutdown.

We need a way to prove that both workers started without relying on timing. An `asyncio.Event` is a loop-local flag. `set` marks it ready, and awaiting `wait` suspends until it is set. It is not an operating-system thread synchronization tool. We use Events only as test gates: they say when a worker entered and when it may finish.

This independently runnable block exercises actual overlapping lifetimes:

```python
import asyncio


async def lookup(label, started, release):
    started.set()
    await release.wait()
    return f"Title {label}"


async def main():
    first_started = asyncio.Event()
    second_started = asyncio.Event()
    release = asyncio.Event()
    first = asyncio.create_task(lookup("A", first_started, release))
    second = asyncio.create_task(lookup("B", second_started, release))
    try:
        await first_started.wait()
        await second_started.wait()
        assert not first.done() and not second.done()
        release.set()
        assert await first == "Title A"
        assert await second == "Title B"
    finally:
        for task in (first, second):
            if not task.done():
                task.cancel()
        await asyncio.gather(first, second, return_exceptions=True)

asyncio.run(main())
```

Each worker signals entry and waits at the closed release gate. The coordinator cannot reach its assertion until both entry flags are set. Both workers are therefore active and unfinished at that point. Opening the gate permits completion; no claim depends on which worker runs first.

The finally block gives these manually created Tasks a local cleanup owner. It requests cancellation for unfinished children and waits for both outcomes. `cancel` requests cooperative cancellation: asyncio arranges for CancelledError to be raised in the Task at a cancellation opportunity. It does not synchronously kill a Task. `gather(..., return_exceptions=True)` is used here to retrieve cleanup outcomes, not to declare that cancelled or failed lookups succeeded. We will now examine that distinction directly.

## 2.3.2.2 Use gather to collect results, not to infer a lifetime policy

`asyncio.gather(*awaitables)` coordinates a collection of awaitables. Coroutines supplied directly are automatically scheduled as Tasks; existing Tasks can also be passed. On success, its result list follows argument order, even if completion order differs.

Suppose B finishes while A is still waiting:

```text
Inputs:       [Task A, Task B]
Completion:   B -> A
Result list:  [Title A, Title B]
```

That order is useful for pairing titles with input document IDs. It also means the result list is not an event stream in completion order. Retain identity explicitly if later logic needs to associate partial outcomes with requests.

By default, the first exception propagated by a child is raised to the coroutine awaiting gather. Other children are not automatically cancelled merely because one raised. Gather's caller can therefore receive an error while a sibling remains pending. If the caller owns those Tasks, it still has a lifetime decision to make.

Cancelling an unfinished gather normally propagates cancellation to its unfinished submitted work. But after gather has already completed by reporting a child exception, calling its `cancel` method does not retroactively cancel the remaining siblings. The complete experiment will record that distinction while the same event loop stays alive.

A common misleading experiment lets `asyncio.run` finish immediately after catching the error. Runner shutdown then cleans up remaining tasks, making it look as though gather cancelled them. To isolate gather's own contract, we will catch the exception, inspect the still-pending sibling, release it, and await it before leaving the runner.

### 2.3.2.2.1 Treat exceptions-as-results as a different contract

With `return_exceptions=True`, gather waits for its submitted outcomes and includes exceptions in the result list instead of propagating ordinary child exceptions immediately. That is useful when independent operations should be reported separately. It is not a way to erase failure.

For example, `["Title A", LookupError("B")]` is not a list of two titles. The caller must distinguish successes from failures and map each position back to its input. A domain result type can make that distinction clearer than passing arbitrary exception objects through the rest of an application.

Child cancellation is also a distinct outcome: a cancelled child is treated as raising CancelledError and does not by itself cancel gather's other children. Cancelling gather itself is a separate action, including when `return_exceptions=True`. Do not treat cancellation as interchangeable with a successful partial result. CancelledError derives directly from BaseException, so a result classifier that checks only `isinstance(item, Exception)` does not cover cancellation outcomes.

**Try it:** two independently useful metadata sources run through gather with `return_exceptions=True`. One fails. Is the successful source now invalid, and may the caller present the failed position as an empty title?

**Answer:** the successful result can remain useful if the product contract permits partial responses. The failed position still needs an explicit representation and policy. An empty title would hide the distinction unless the interface deliberately defines it as that failure outcome.

## 2.3.2.3 Give related work a shared scope with TaskGroup

Suppose a response is meaningful only if all required lookups succeed. We want the function's scope to own all those children: on success, they finish before it returns; on failure, remaining children receive cancellation and the scope waits for them to settle before reporting the failures.

`asyncio.TaskGroup`, available since Python 3.11, provides an asynchronous context manager for that lifetime. This pattern is called **structured concurrency**: child task lifetimes are tied to an enclosing scope instead of being left behind as untracked work.

The partial success path is:

```python
# Partial fragment inside an async function.
async with asyncio.TaskGroup() as group:
    first = group.create_task(fetch("A"), name="title:A")
    second = group.create_task(fetch("B"), name="title:B")
results = [first.result(), second.result()]
```

The statements after the context run normally only after the group has waited for its children. TaskGroup does not automatically produce an ordered result list; we keep the Task references and select their results in the intended order. Calling `Task.result()` on a pending Task raises InvalidStateError. After ordinary success it returns the value; after failure it raises the stored exception; after cancellation it raises CancelledError.

When a child fails with an exception other than CancelledError, TaskGroup requests cancellation of its remaining children and waits for them. Ordinary non-cancellation failures are then reported in an ExceptionGroup. A group can contain more than one failure if multiple children fail or cleanup raises. Even one ordinary failure is grouped at this boundary; do not write a bare `except LookupError` expecting it to unwrap that child automatically.

```text
child A fails
     |
     v
request cancellation of remaining children
     |
     v
wait for children and cleanup to finish
     |
     v
raise grouped ordinary failures to caller
```

This is not a hard-stop deadline. A child that blocks the loop or suppresses cancellation can prevent the group from finishing promptly. Use finally for cleanup and let cancellation propagate after cleanup unless there is a deliberate, compatible policy. Broadly swallowing CancelledError can break the assumptions of structured concurrency.

TaskGroup also handles exceptions from its own body as failures requiring child cleanup. If a child fails while the body is still awaiting, the implementation uses cancellation to wake that owning scope. That internal coordination is not an invitation to catch and discard cancellation in the body. KeyboardInterrupt and SystemExit receive special propagation behavior rather than being treated as ordinary grouped application errors. Detailed simultaneous external-cancellation behavior is version-sensitive and belongs to the next unit.

### 2.3.2.3.1 Handle grouped failures at the policy boundary

The exception lesson introduced `except*`. It selects matching exceptions within a group, preserving relevant grouping structure. Put a policy outside the TaskGroup, after it has performed its child-lifetime cleanup:

```python
# Partial fragment: handle only the intended failure category.
try:
    async with asyncio.TaskGroup() as group:
        group.create_task(fetch("A"))
        group.create_task(fetch("B"))
except* LookupError as failures:
    report_lookup_failures(failures)
```

Handling the LookupErrors leaves unmatched failures to propagate. A real reporting function must decide whether it is recovering, translating, or logging and re-raising. Swallowing a group and returning an ordinary success shape silently changes the function's contract.

Nor does grouped cancellation undo an already completed upload, database write, or model request. TaskGroup owns local child lifetimes, not a distributed transaction. Two response components may be coupled for presentation while their external effects still need idempotency, recovery, and provider-specific cancellation rules.

**Predict a flaw:** a child starts another Task with bare `asyncio.create_task` and drops its reference. Is that descendant automatically owned by the surrounding TaskGroup?

**Answer:** no. The group owns tasks created through its own task-creation API, including additional work deliberately registered with it. A detached descendant bypasses that scope. Pass ownership explicitly or use an appropriate nested group instead of assuming lexical proximity is enough.

## 2.3.2.4 Construct controlled success and failure experiments

We will model a lookup with a name, two Event flags, a trace list, and an optional failure. `started` announces that its coroutine entered. `release` permits it to produce a result. Keeping these controls together in one small object prevents confusing A's gate with B's gate.

The consequential partial worker is:

```python
# Partial fragment inside Lookup.run.
self.events.append(f"{self.name}:start")
self.started.set()
try:
    await self.release.wait()
    if self.fail:
        raise LookupError(self.name)
    self.events.append(f"{self.name}:done")
    return f"Title {self.name}"
finally:
    self.events.append(f"{self.name}:cleanup")
```

For A configured to fail, entry records `A:start`, then it waits. Releasing A raises LookupError rather than recording `A:done`. Its finally records cleanup on either failure or cancellation. B can remain behind its own gate, allowing us to distinguish gather's continued sibling lifetime from TaskGroup's cancellation request.

The complete program contains three experiments. The ordering case lets B finish before releasing A, then obtains gather's input-ordered results. The gather-failure case catches A's failure while B is pending and deliberately lets B finish. The group-failure case never opens B's gate; group cancellation releases B from its wait by raising CancelledError, and its cleanup runs before the group reports failure.

### 2.3.2.4.1 Complete runnable implementation

Save as `task_ownership.py`, then run `python3 task_ownership.py`. The trace is a local teaching instrument with trusted short names and exactly two children per experiment. It is not an unbounded logging or request-submission API.

```python
import asyncio


class Lookup:
    def __init__(self, name, events, *, fail=False):
        self.name = name
        self.events = events
        self.fail = fail
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def run(self):
        self.events.append(f"{self.name}:start")
        self.started.set()
        try:
            await self.release.wait()
            if self.fail:
                raise LookupError(self.name)
            self.events.append(f"{self.name}:done")
            return f"Title {self.name}"
        finally:
            self.events.append(f"{self.name}:cleanup")


async def settle_owned(tasks):
    for task in tasks:
        if not task.done():
            task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def ordered_results():
    events = []
    first = Lookup("A", events)
    second = Lookup("B", events)
    tasks = [asyncio.create_task(first.run()), asyncio.create_task(second.run())]
    try:
        await first.started.wait()
        await second.started.wait()
        combined = asyncio.gather(*tasks)
        second.release.set()
        await tasks[1]
        assert not tasks[0].done()
        first.release.set()
        results = await combined
        return results, events
    finally:
        await settle_owned(tasks)


async def gather_failure():
    events = []
    first = Lookup("A", events, fail=True)
    second = Lookup("B", events)
    tasks = [asyncio.create_task(first.run()), asyncio.create_task(second.run())]
    try:
        await first.started.wait()
        await second.started.wait()
        combined = asyncio.gather(*tasks)
        first.release.set()
        try:
            await combined
        except LookupError:
            events.append("caller:caught lookup failure")
        sibling_pending = not tasks[1].done()
        cancel_accepted = combined.cancel()
        second.release.set()
        sibling_result = await tasks[1]
        return sibling_pending, cancel_accepted, sibling_result, events
    finally:
        await settle_owned(tasks)


async def group_failure():
    events = []
    first = Lookup("A", events, fail=True)
    second = Lookup("B", events)
    failures = []
    async_tasks = []
    try:
        async with asyncio.TaskGroup() as group:
            async_tasks.append(group.create_task(first.run(), name="title:A"))
            async_tasks.append(group.create_task(second.run(), name="title:B"))
            await first.started.wait()
            await second.started.wait()
            first.release.set()
    except* LookupError as matched:
        failures.extend(type(error).__name__ for error in matched.exceptions)
        events.append("caller:caught group")
    return failures, async_tasks[1].cancelled(), events


async def main():
    results, events = await ordered_results()
    print("gather results:", results)
    print("B completed before A:", events.index("B:done") < events.index("A:done"))
    pending, cancelled, result, _ = await gather_failure()
    print("sibling pending after gather error:", pending)
    print("late gather cancel accepted:", cancelled)
    print("sibling later returned:", result)
    failures, sibling_cancelled, events = await group_failure()
    print("group failures:", failures)
    print("group sibling cancelled:", sibling_cancelled)
    print("B cleanup before caller caught group:",
          events.index("B:cleanup") < events.index("caller:caught group"))


if __name__ == "__main__":
    asyncio.run(main(), debug=True)
```

`settle_owned` is deliberately restricted to Tasks the current experiment owns. It requests cancellation of unfinished ones and retrieves all their outcomes during cleanup. It is not a substitute for observing failures during the main operation; those failures were already inspected by the corresponding experiment. It does not cancel unrelated application Tasks or provide a hard deadline if a child refuses to settle.

In `ordered_results`, awaiting B before opening A's gate proves B finished first. The returned result order still follows the gather arguments. In `gather_failure`, the sibling remains blocked until the owner chooses to release it; the failed gather is already done, so its late cancellation request is rejected. None of this observation is delegated to runner shutdown.

`group_failure` keeps B's release flag unset. After A fails, TaskGroup cancels B and waits for its cleanup. The function handles the resulting LookupError subgroup outside the scope and returns observations solely for this controlled demonstration. A production endpoint must translate that failure according to its public response contract, not return these debugging tuples as success.

The matching group here is flat and contains exactly one LookupError. The small list comprehension inspecting `matched.exceptions` is appropriate for this controlled shape; arbitrary nested groups need structure-aware traversal or handling. Do not infer that every child error is always found at the top level.

Expected output is:

```text
gather results: ['Title A', 'Title B']
B completed before A: True
sibling pending after gather error: True
late gather cancel accepted: False
sibling later returned: Title B
group failures: ['LookupError']
group sibling cancelled: True
B cleanup before caller caught group: True
```

We deliberately assert partial relationships rather than a complete global trace order. For example, both children must have started before A is released, and B's cleanup must precede the group handler. There is no requirement that independent child-start or cleanup events always alternate in one universal order.

## 2.3.2.5 Choose the contract before choosing the API

| Requirement | Useful starting point | Responsibility that remains |
| --- | --- | --- |
| Own a single separately scheduled operation | Retained Task | Observe completion/error and arrange shutdown |
| Collect independent outcomes in input order | gather | Define failure, partial-result, and sibling lifetime policy |
| Report every independent outcome as data | gather with `return_exceptions=True` | Distinguish results from failures/cancellation |
| Scope related children that should settle together | TaskGroup | Cooperating cleanup and explicit external-effect policy |

TaskGroup often fits request-scoped required suboperations because its lifetime boundary is visible in the function. Gather remains useful for collecting independently useful results, but its default exception propagation must not be mistaken for “cancel everything and wait.” A retained Task is the right primitive only when its owner is equally clear.

Expected domain absence can also be represented as an ordinary value or a typed domain outcome. If “optional metadata missing” is not a failure of the whole request, converting that specific expected outcome inside its child can keep TaskGroup from cancelling required siblings. Do not catch every Exception to manufacture partial success; programming errors and infrastructure failures may require different policies.

None of these APIs impose a useful application concurrency limit just because they own Tasks. Creating a million children inside one group still creates a million children. Bound input size or use explicit worker/admission designs; [2.3.6](README.md#topic-2-3-6) will construct those controls. Pending tasks can retain payloads, request state, and connections even while they consume little CPU time.

Names and trace events improve diagnosis, but avoid putting secrets or complete request bodies into them. A leaked Task reference can extend object lifetimes; a missing reference can lose ownership. Structured scope, deliberate retention, and error retrieval solve different parts of the same lifecycle problem.

**Independent exercise:** a required title and optional recommendation are fetched together. A missing recommendation should be displayed as “none available,” but a required-title failure should stop the response work. Propose an ownership and error policy, then explain what it cannot guarantee about an already sent external request.

**Solution:** use a TaskGroup for the request's children. Inside the recommendation operation, translate only its specifically defined expected-absence condition into a domain value. Let unexpected errors and required-title failures propagate under the group's failure policy. The scope then requests sibling cancellation and waits for cooperating children, but cannot retract a request already accepted by an external service or guarantee remote work stopped.

Concurrency is easier to reason about when every child has an owner and every failure has a defined effect on its siblings. Choose that lifetime contract first; result collection then becomes one part of the design rather than a guess about what stopped running.

## 2.3.2.6 Appendix: focused ownership and failure checks

Save as `test_task_ownership.py` beside the complete script. Run `python3 -W error::RuntimeWarning -m unittest -v test_task_ownership.py`. Each async test uses the standard-library isolated runner. The cleanup-failure test deliberately raises during cancellation to show that the second failure is retained in the group. No correctness check depends on an elapsed-time threshold.

```python
import asyncio
import unittest

from task_ownership import (
    Lookup, gather_failure, group_failure, ordered_results, settle_owned,
)


class TaskOwnershipTests(unittest.IsolatedAsyncioTestCase):
    async def test_gather_result_order_differs_from_completion(self):
        results, events = await ordered_results()
        self.assertEqual(results, ["Title A", "Title B"])
        self.assertLess(events.index("B:done"), events.index("A:done"))

    async def test_gather_failure_does_not_cancel_sibling(self):
        pending, cancel_accepted, result, events = await gather_failure()
        self.assertTrue(pending)
        self.assertFalse(cancel_accepted)
        self.assertEqual(result, "Title B")
        self.assertLess(events.index("caller:caught lookup failure"),
                        events.index("B:done"))

    async def test_group_waits_for_cancelled_sibling_cleanup(self):
        failures, cancelled, events = await group_failure()
        self.assertEqual(failures, ["LookupError"])
        self.assertTrue(cancelled)
        self.assertNotIn("B:done", events)
        self.assertLess(events.index("B:cleanup"),
                        events.index("caller:caught group"))

    async def test_successful_group_results_after_scope(self):
        events = []
        first = Lookup("A", events)
        second = Lookup("B", events)
        first.release.set()
        second.release.set()
        async with asyncio.TaskGroup() as group:
            first_task = group.create_task(first.run())
            second_task = group.create_task(second.run())
        self.assertEqual([first_task.result(), second_task.result()],
                         ["Title A", "Title B"])
        self.assertIn("A:cleanup", events)
        self.assertIn("B:cleanup", events)

    async def test_return_exceptions_requires_inspecting_results(self):
        events = []
        first = Lookup("A", events)
        second = Lookup("B", events, fail=True)
        first.release.set()
        second.release.set()
        outcomes = await asyncio.gather(first.run(), second.run(), return_exceptions=True)
        self.assertEqual(outcomes[0], "Title A")
        self.assertIsInstance(outcomes[1], LookupError)
        self.assertIn("B:cleanup", events)

    async def test_pending_result_is_not_available(self):
        events = []
        lookup = Lookup("A", events)
        task = asyncio.create_task(lookup.run())
        try:
            await lookup.started.wait()
            with self.assertRaises(asyncio.InvalidStateError):
                task.result()
        finally:
            await settle_owned([task])
        self.assertTrue(task.cancelled())
        self.assertIn("A:cleanup", events)

    async def test_cancelled_child_does_not_cancel_gather_sibling(self):
        events = []
        first = Lookup("A", events)
        second = Lookup("B", events)
        tasks = [asyncio.create_task(first.run()), asyncio.create_task(second.run())]
        try:
            await first.started.wait()
            await second.started.wait()
            combined = asyncio.gather(*tasks)
            tasks[0].cancel()
            with self.assertRaises(asyncio.CancelledError):
                await combined
            self.assertFalse(tasks[1].done())
            second.release.set()
            self.assertEqual(await tasks[1], "Title B")
        finally:
            await settle_owned(tasks)

    async def test_group_preserves_failure_from_cancelled_child_cleanup(self):
        first = Lookup("A", [], fail=True)
        sibling_started = asyncio.Event()
        never_release = asyncio.Event()

        async def sibling_with_broken_cleanup():
            sibling_started.set()
            try:
                await never_release.wait()
            finally:
                raise RuntimeError("cleanup failed")

        with self.assertRaises(ExceptionGroup) as caught:
            async with asyncio.TaskGroup() as group:
                group.create_task(first.run())
                group.create_task(sibling_with_broken_cleanup())
                await first.started.wait()
                await sibling_started.wait()
                first.release.set()
        self.assertEqual({type(error) for error in caught.exception.exceptions},
                         {LookupError, RuntimeError})

    async def test_cleanup_helper_handles_empty_collection(self):
        await settle_owned([])


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). Supports Task creation/retention, result inspection, gather ordering and exception/cancellation policies, TaskGroup scope/failure behavior, eager-start qualifications, and cooperative cancellation. The controlled lookup and failure gates are original teaching examples.
- Python Software Foundation, [TaskGroup implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/taskgroups.py). Supports the tested patch version's child ownership, cancellation, waiting, and grouped-error propagation. It is implementation evidence, not an invitation to rely on private attributes.
- Python Software Foundation, [Python 3.13: Synchronization Primitives, Event](https://docs.python.org/3.13/library/asyncio-sync.html#event). Supports the event flags used to prove entry/release ordering and their loop-task rather than OS-thread synchronization boundary.
- Irit Katriel, Yury Selivanov, and Guido van Rossum, [PEP 654: Exception Groups and except*](https://peps.python.org/pep-0654/), Python 3.11. Supports grouped failures, recursive matching, and propagation of unmatched exceptions; connects the task-lifetime example to the exception lesson.
- Python Software Foundation, [Python 3.13: Runners](https://docs.python.org/3.13/library/asyncio-runner.html). Supports the distinction between an operation's behavior and cleanup performed when the standalone runner shuts down.

Verification: the independent guided example, all three complete-program experiments with asyncio debug enabled, and all nine focused tests passed on Linux with CPython 3.13.11. RuntimeWarning was configured as an error. Output matches the recorded ordering, sibling-lifetime, late-gather-cancellation, grouped-error, and cleanup observations. Additional tests cover success, exceptions-as-results, pending-result rejection, child cancellation, and a cleanup failure aggregated with the original failure. All five primary-source URLs returned HTTP 200, with source fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 56 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the stated examples. Execution not covered includes real I/O/provider effects, eager/custom runtimes, noncooperating children, and simultaneous external-cancellation races; those are qualified limits rather than claimed local results.

Verified on: 2026-12-10
