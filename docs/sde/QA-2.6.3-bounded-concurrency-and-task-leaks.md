<a id="topic-2-6-3"></a>

# 2.6.3 Bounded concurrency and task leaks

The document service now keeps a job's slot until cleanup finishes. A bulk import adds a new requirement: process a large stream of document IDs, waiting for capacity instead of rejecting the entire import. The first implementation creates one task per document and places a semaphore around generation. Only five generations run at once, but thousands of waiting tasks retain their arguments.

The active-operation limit is working. The admission boundary is too late. We will move it before task creation, then follow the tasks through completion, a slow result consumer, failure, and early exit so the importer cannot leave work without an owner.

**Scope:** [2.6.3 Bounded concurrency and task leaks](README.md#topic-2-6-3): operation limits versus task-population limits, bounded admission, a sliding task window, result backpressure, ownership of pending/completed tasks, failure/cancellation settlement, and leak diagnostics. Runtime/build guarantees continue in [2.6.4](README.md#topic-2-6-4).

**Prerequisites:** [2.3.6 Semaphores, queues, and backpressure](QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6), [2.6.2 Cancellation ownership](QA-2.6.2-cancellation-cleanup-and-timeout-propagation.md#topic-2-6-2), and [2.5.4 Resource cleanup](QA-2.5.4-resource-cleanup.md#topic-2-5-4). The earlier queue lesson builds a fixed worker pool. Here we develop a different bounded scheduler and examine the task references and consumption boundary that can still cause leaks.

**Setup:** CPython 3.13.11, Linux, pytest 9.0.2; standard library only, one asyncio loop with its default task factory. Scenarios are hypothetical. Inputs are owned native synchronous generators yielding small document IDs through fast, nonblocking next calls. Worker factories are ordinary async functions, cooperate with cancellation, and do not detach extra work. No provider, network, database, or native worker thread is involved.

## 2.6.3.1 Count what the semaphore does not count

Suppose there are eight document IDs and one permit. Creating eight tasks creates eight independent coroutine lifetimes. One enters the protected operation, and seven wait for the permit. The semaphore bounds the work inside its scope; it has no authority over tasks already created outside that scope.

Run this independent guided script to make the distinction visible:

```python
import asyncio


async def main():
    permit = asyncio.Semaphore(1)
    entered, finish = asyncio.Event(), asyncio.Event()
    active = 0
    peak = 0

    async def process(document_id):
        nonlocal active, peak
        async with permit:
            active += 1
            peak = max(peak, active)
            entered.set()
            try:
                await finish.wait()
                return document_id
            finally:
                active -= 1

    tasks = [asyncio.create_task(process(index)) for index in range(8)]
    try:
        async with asyncio.timeout(2):
            await entered.wait()
        assert active == 1
        assert len(tasks) == 8 and all(not task.done() for task in tasks)
    finally:
        finish.set()
        await asyncio.gather(*tasks, return_exceptions=True)
    assert peak == 1
    print("one active operation; eight tasks were created")


asyncio.run(main(), debug=True)
```

The first task announces entry and waits on finish. No task can finish before that event is opened. At the observation point, the operation count is one and the task count is eight. The experiment uses small integer IDs; it measures no memory usage. If those arguments were large payloads, retaining every pending task could retain much more data, but that byte cost depends on the actual objects.

Putting the same task-creation loop inside a TaskGroup improves ownership and failure propagation, but still creates eight tasks. A task group is not a population limit. Likewise, creating a task for each blocked queue.put moves waiting work outside the bounded queue instead of making it disappear.

**Try it:** would increasing the semaphore from one to two reduce the number of tasks created by the list comprehension?

**Answer:** no. Two operations could enter, but eight tasks would still exist. To bound task population, admission must happen before creating another task.

## 2.6.3.2 Keep only a window of admitted documents

The import does not need every document scheduled immediately. It needs enough work ready to use its allowed concurrency. Start at most N tasks, wait for a completed task, deliver its result, and only then admit a replacement. N is the window limit, not the total import size.

Take document IDs 0 through 5 and a window of two. Initially schedule 0 and 1. If 1 finishes first, return its result while 0 remains owned. When the caller asks for another result, schedule 2 to refill the vacant place. The import can continue this way without scheduling all six at once.

```text
source: 0 1 2 3 4 5
        | |
        v v
window: [0] [1]     at most two scheduled jobs
              |
              v
consumer receives result 1
              |
              v
window: [0] [2]     refill when consumption resumes
```

The output is not input-ordered. Waiting for 0 just to return it first could hold up delivery of 1. If several tasks are already done, choosing one from a set also has no stable tie order. The caller must either accept that ordering or pay for an explicitly bounded reordering policy.

We will use asyncio.wait with FIRST_COMPLETED to learn which owned tasks have ended. It accepts tasks, not raw coroutine objects in this Python version. It returns a done set and a not-done set; “done” includes failure and cancellation, not only success. Cancelling the wait does not automatically cancel those tasks, so the scheduler still owns their cleanup.

The first construction step fills only vacant places:

```python
# Partial fill logic; complete closure and validation follow below.
while len(pending) < limit and not exhausted:
    try:
        document_id = next(source)
    except StopIteration:
        exhausted = True
    else:
        pending.add(asyncio.create_task(work(document_id)))
```

pending is a set of task references, including finished tasks whose outcomes have not yet been delivered. A completed but undelivered task still occupies a window position; otherwise a slow consumer could let completed results accumulate without bound. exhausted remembers that the source ended so we stop asking it for more IDs.

**Small variation:** both initial tasks finish before the consumer resumes. Should the scheduler immediately start two more jobs while keeping both results buffered elsewhere?

**Answer:** not under this window policy. The two undelivered tasks still occupy its two positions. Delivery and subsequent demand create space. This intentionally trades some eagerness for a simple bound on owned work and undelivered outcomes.

## 2.6.3.3 Backpressure also belongs at the result boundary

An async generator is a useful interface: the caller requests the next result, and the scheduler yields one. While suspended at yield, this scheduler does not refill. Existing admitted jobs may finish, but their number remains bounded. This is result-side **backpressure**, making the producer's progress depend on the consumer's demand.

With a window of two, the scheduler owns at most two job tasks. After selecting a completed task, it removes that task, retrieves its result, and drops that task reference before yielding. The one result being yielded is explicit state, not an append to a hidden results list. The consumer may retain results, but then it owns that retention.

A tempting implementation keeps a forever-growing all_tasks list so shutdown can find every job. Even if most tasks are complete, their task objects can retain results or exception tracebacks. Keeping strong references is necessary while work is owned; keeping every completed task forever is a different leak. Our pending set shrinks as outcomes are retrieved, and no completed-task history is stored.

The bound is on scheduler-owned jobs and undelivered outcomes, not bytes. A single ID can refer to a huge document; a worker can allocate a large result; the source generator can retain its own buffers; or the consumer can append every output to a list. Worker-created child tasks and request queues outside this scheduler also need their own ownership and limits.

For this reason, the source here yields small descriptors and has fast synchronous next calls. It must not block the event-loop thread with disk/network work. An asynchronous upstream source with independent fetching latency needs a producer/queue or another carefully owned fetch stage; use the fixed-worker design in 2.3.6 rather than silently adding an unbounded prefetch task list.

## 2.6.3.4 Ending consumption must end ownership

Suppose the caller needs only the first result. Breaking out of async for does not by itself establish that an async generator's finally has completed. The caller must wrap the stream in contextlib.aclosing so early exit explicitly awaits the scheduler's aclose.

The scheduler's finally cancels remaining owned jobs, awaits all of them with return_exceptions=True, clears its references, and closes its owned input generator. A worker failure or parent cancellation follows the same cleanup path. A completed task that failed but was not selected yet remains in pending, so gathering the remainder retrieves that outcome too.

```python
# Partial consumer pattern using the complete scheduler below.
async with aclosing(window(document_ids(), work, limit=2)) as results:
    async for result in results:
        consume(result)
        if enough_results():
            break
```

The close boundary does not make job cancellation uninterruptible. A worker that suppresses cancellation may keep cleanup waiting, and another cancellation can interrupt asynchronous cleanup, as 2.6.2 explained. This example chooses cooperative settlement before its scope ends; it is not a hard-deadline supervisor or a durable external-job reconciler.

If an operation fails after some earlier results were yielded, those results are already visible to the caller. This is not an all-or-nothing batch transaction. The first failure the scheduler observes propagates; a simultaneously completed success may be selected before a simultaneously completed failure. The remaining outcomes are retrieved during cleanup, not returned as a complete failure aggregate.

## 2.6.3.5 Complete bounded task window

Save bounded_window.py in a scratch directory. Ownership of the native source generator begins when iteration starts. Argument validation and cleanup are inside the owned scope once its type is accepted. Closing an unstarted generator does not execute its body; it also has not acquired anything inside that body.

```python file=bounded_window.py
import asyncio
from types import GeneratorType


async def window(source, work, *, limit):
    if not isinstance(source, GeneratorType):
        raise TypeError("source must be an owned native generator")
    pending = set()
    exhausted = False

    def fill():
        nonlocal exhausted
        while len(pending) < limit and not exhausted:
            try:
                document_id = next(source)
            except StopIteration:
                exhausted = True
            else:
                pending.add(asyncio.create_task(work(document_id), name="window-job"))

    try:
        if type(limit) is not int or limit <= 0:
            raise ValueError("limit must be a positive integer")
        fill()
        while pending:
            done, _ = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            task = done.pop()
            del done
            pending.remove(task)
            result = task.result()
            del task
            yield result
            del result
            fill()
    finally:
        for task in pending:
            task.cancel()
        try:
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
            pending.clear()
        finally:
            source.close()
```

The selection removes only one completed task. Every other task, including other completed tasks from the same wait, remains in pending. Deleting the temporary done set avoids retaining an extra batch history while replacements run. task.result returns the value or raises that task's exception; either way, the selected outcome has been observed. If it raises, finally retrieves the remaining jobs' outcomes.

The not-done set returned as underscore is only a temporary observation; pending remains the authority. Once a task finishes, wait does not remove it from that owned set. We deliberately avoid treating “not currently running” as “no longer owns a result.”

The generator closes its source after job settlement on ordinary cleanup. Source.close itself can raise, in which case normal exception chaining and cleanup-failure rules apply; see 2.5.4. Nothing here rolls back completed external work. The supplied source must not be simultaneously iterated by another owner.

Save demo.py to exercise a small complete import without keeping every output:

```python file=demo.py
import asyncio
from contextlib import aclosing
from bounded_window import window


def document_ids():
    yield from range(6)


async def process(document_id):
    await asyncio.sleep(0)
    return document_id * document_id


async def main():
    count = checksum = 0
    async with aclosing(window(document_ids(), process, limit=2)) as results:
        async for value in results:
            count += 1
            checksum += value
    assert (count, checksum) == (6, 55)
    print("processed 6 documents; checksum 55")


asyncio.run(main(), debug=True)
```

The checksum sums the squares 0, 1, 4, 9, 16, and 25. Their delivery order is irrelevant to this particular accumulation. It is a correctness check, not a throughput benchmark, and collecting the same outputs into an unbounded list would change the memory argument even though the task window stayed at two.

## 2.6.3.6 Appendix: prove bounds and closure at the right time

Save test_window.py beside the scheduler. Each async scenario runs under a cooperative two-second diagnostic timeout. The early-exit test first makes both admitted jobs enter, then permits only one to finish; closing the stream must settle its sibling and close the source. Task inspection happens before asyncio.run performs its own shutdown, so that shutdown cannot hide an unfinished window job from the assertion.

```python file=test_window.py
import asyncio
from contextlib import aclosing
import inspect
import pytest
from bounded_window import window


def run(scenario):
    async def guarded():
        async with asyncio.timeout(2):
            await scenario()
    asyncio.run(guarded(), debug=True)


def ids(count):
    yield from range(count)


def assert_no_window_jobs():
    assert not [task for task in asyncio.all_tasks() if task.get_name() == "window-job"]


def test_all_results():
    async def scenario():
        async def work(value):
            await asyncio.sleep(0)
            return value * value
        async with aclosing(window(ids(6), work, limit=2)) as results:
            actual = [value async for value in results]
        assert sorted(actual) == [0, 1, 4, 9, 16, 25]
        assert_no_window_jobs()
    run(scenario)


def test_empty_source():
    async def scenario():
        async def forbidden(value):
            raise AssertionError("empty source must not start a job")
        async with aclosing(window(ids(0), forbidden, limit=2)) as results:
            assert [value async for value in results] == []
        assert_no_window_jobs()
    run(scenario)


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_invalid_limit_closes_accepted_generator(limit):
    async def scenario():
        source = ids(2)
        async def work(value):
            return value
        with pytest.raises(ValueError, match="positive integer"):
            async with aclosing(window(source, work, limit=limit)) as results:
                await anext(results)
        assert inspect.getgeneratorstate(source) == inspect.GEN_CLOSED
        assert_no_window_jobs()
    run(scenario)


def test_non_generator_source_is_rejected():
    async def scenario():
        async def work(value):
            return value
        with pytest.raises(TypeError, match="native generator"):
            async with aclosing(window(iter(range(2)), work, limit=2)) as results:
                await anext(results)
    run(scenario)


def test_source_admission_waits_for_consumer_demand():
    async def scenario():
        pulled = []
        def source():
            for value in range(20):
                pulled.append(value)
                yield value
        async def work(value):
            jobs = [task for task in asyncio.all_tasks() if task.get_name() == "window-job"]
            assert len(jobs) <= 2
            return value
        async with aclosing(window(source(), work, limit=2)) as results:
            first = await anext(results)
            assert first in {0, 1}
            assert pulled == [0, 1]
            await asyncio.sleep(0)
            assert pulled == [0, 1]
            await anext(results)
            assert pulled == [0, 1, 2]
        assert_no_window_jobs()
    run(scenario)


def test_early_exit_closes_source_and_settles_other_job():
    async def scenario():
        closed = []
        entered = [asyncio.Event(), asyncio.Event()]
        release = [asyncio.Event(), asyncio.Event()]
        settled = []
        def source():
            try:
                yield from range(10)
            finally:
                closed.append(True)
        async def work(value):
            entered[value].set()
            try:
                await release[value].wait()
                return value
            finally:
                settled.append(value)
        async with aclosing(window(source(), work, limit=2)) as results:
            next_result = asyncio.create_task(anext(results))
            await entered[0].wait()
            await entered[1].wait()
            release[1].set()
            assert await next_result == 1
        assert closed == [True] and sorted(settled) == [0, 1]
        assert_no_window_jobs()
    run(scenario)


def test_worker_failure_retrieves_and_cancels_remainder():
    async def scenario():
        settled = []
        entered = [asyncio.Event(), asyncio.Event()]
        async def work(value):
            entered[value].set()
            try:
                await entered[1 - value].wait()
                if value == 0:
                    raise ValueError("bad document")
                await asyncio.Event().wait()
            finally:
                settled.append(value)
        with pytest.raises(ValueError, match="bad document"):
            async with aclosing(window(ids(2), work, limit=2)) as results:
                await anext(results)
        assert sorted(settled) == [0, 1]
        assert_no_window_jobs()
    run(scenario)


def test_source_failure_during_fill_leaves_no_jobs():
    async def scenario():
        closed = []
        def source():
            try:
                yield 0
                raise LookupError("source failed")
            finally:
                closed.append(True)
        async def work(value):
            await asyncio.Event().wait()
        with pytest.raises(LookupError, match="source failed"):
            async with aclosing(window(source(), work, limit=2)) as results:
                await anext(results)
        assert closed == [True]
        assert_no_window_jobs()
    run(scenario)


def test_parent_cancellation_closes_source_and_workers():
    async def scenario():
        entered = [asyncio.Event(), asyncio.Event()]
        settled, closed = [], []
        def source():
            try:
                yield from range(5)
            finally:
                closed.append(True)
        async def work(value):
            entered[value].set()
            try:
                await asyncio.Event().wait()
            finally:
                settled.append(value)
        async def consume():
            async with aclosing(window(source(), work, limit=2)) as results:
                await anext(results)
        consumer = asyncio.create_task(consume())
        await entered[0].wait()
        await entered[1].wait()
        consumer.cancel()
        with pytest.raises(asyncio.CancelledError):
            await consumer
        assert closed == [True] and sorted(settled) == [0, 1]
        assert_no_window_jobs()
    run(scenario)


def test_worker_self_cancellation_is_observed():
    async def scenario():
        async def work(value):
            if value == 0:
                raise asyncio.CancelledError()
            await asyncio.Event().wait()
        with pytest.raises(asyncio.CancelledError):
            async with aclosing(window(ids(2), work, limit=2)) as results:
                await anext(results)
        assert_no_window_jobs()
    run(scenario)


def test_multiple_completed_failures_are_retrieved():
    async def scenario():
        tasks = []
        async def work(value):
            tasks.append(asyncio.current_task())
            raise ValueError(f"bad document {value}")
        with pytest.raises(ValueError):
            async with aclosing(window(ids(2), work, limit=2)) as results:
                await anext(results)
        assert len(tasks) == 2 and all(task.done() for task in tasks)
        assert all(isinstance(task.exception(), ValueError) for task in tasks)
        assert_no_window_jobs()
    run(scenario)


def test_source_close_failure_occurs_after_job_settlement():
    async def scenario():
        settled = []
        def source():
            try:
                yield from range(10)
            finally:
                raise OSError("source close failed")
        async def work(value):
            try:
                return value
            finally:
                settled.append(value)
        with pytest.raises(OSError, match="source close failed"):
            async with aclosing(window(source(), work, limit=2)) as results:
                await anext(results)
        assert sorted(settled) == [0, 1]
        assert_no_window_jobs()
    run(scenario)
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
.venv/bin/python demo.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expected results: the demonstration prints `processed 6 documents; checksum 55`, and fifteen cases pass, including four invalid-limit cases. A small test collects six outputs to compare correctness; the larger-import design does not require that collection. The early-exit test establishes out-of-order delivery by allowing job 1 to finish while job 0 is still blocked.

## 2.6.3.7 Diagnose the owner, not just the task count

A **task leak** is work that remains alive beyond its intended ownership interval, or retained task/result state that grows without an intended bound. A legitimate long-lived worker is not a leak merely because it is pending. Ask which scope owns it, what stops it, and who observes its outcome.

asyncio.all_tasks gives a snapshot of unfinished tasks in the relevant loop. Task names and get_stack/print_stack can help locate a suspended operation. Those snapshots cannot find every completed task retained in a list, and an event loop having no pending job tasks does not prove that native threads or remote jobs have stopped. Our tests inspect only the named tasks this scheduler owns, before runner shutdown, and separately exercise source closure and result correctness.

Enable asyncio debug diagnostics when investigating never-awaited coroutines and never-retrieved exceptions. A done callback that only discards a task reference does not retrieve its exception. Conversely, swallowing every exception to silence warnings loses operational evidence. Retain a bounded owner, retrieve outcomes, and report failures according to policy, as in 2.6.2. Avoid dumping frame locals or complete payloads into logs while diagnosing a leak.

For sustained import traffic, decide what happens at every boundary. This window waits for result demand; the previous lesson's admission owner rejects when full; a bounded queue permits a chosen amount of waiting work. None alone enforces requests per second, bounds an upstream HTTP server's request population, or coordinates a provider quota across processes. If arrival rate exceeds useful processing capacity for long enough, the service must slow producers, reject work, or retain it in an explicitly managed durable system.

**Independent exercise:** an engineer wraps a 100,000-item task-creation loop in TaskGroup, adds a semaphore of five, and stores every task in a completed_jobs list for diagnostics. They propose adding a bounded queue but enqueue through newly created tasks. Identify the four separate places where the intended bound is missing.

**Solution:** TaskGroup owns the children but does not cap how many are created; the semaphore limits its protected operation rather than admitted tasks; completed_jobs retains finished results/tracebacks without a retention policy; and task-per-put creates waiting producers outside the queue. Admit through a real bounded window or fixed worker/queue design, await producer admission directly, consume results with bounded retention, and retrieve/report failures without storing an ever-growing task history. Then test early exit and cancellation before claiming the bound survives failure.

A concurrency limit is meaningful only when you can name every place work is waiting and every owner that will finish it. Put admission before task creation, connect output to demand, and verify closure at the scope boundary instead of relying on the event loop to clean up later.

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). Supports create_task ownership, wait/FIRST_COMPLETED semantics, task-result retrieval, cancellation, and task inspection. The scheduler's count bound is derived from its own admission logic.
- Python Software Foundation, [Python 3.13: contextlib.aclosing](https://docs.python.org/3.13/library/contextlib.html#contextlib.aclosing). Supports deterministic async-generator closure on early exit; the source and worker lifetimes are tested separately.
- Python Software Foundation, [Python 3.13: asyncio queues](https://docs.python.org/3.13/library/asyncio-queue.html). Supports the contrast with bounded queue admission and waiting producers. The implementation on this page uses a task window, not a queue.
- Python Software Foundation, [Python 3.13: Developing with asyncio](https://docs.python.org/3.13/library/asyncio-dev.html). Supports debug diagnostics and the distinction between never-awaited coroutines and never-retrieved task exceptions. Diagnostic snapshots are not presented as complete memory or remote-work proofs.

Verification: executed on Linux with CPython 3.13.11 and pytest 9.0.2, with unrelated plugin auto-loading disabled and asyncio debug enabled. The guided semaphore experiment observed 1 active operation among 8 created tasks; the complete demo processed 6 IDs with checksum 55. All 15 focused cases passed, and the two strengthened worker-entry handshakes passed again after revision; collection confirmed 15 cases including 4 invalid-limit inputs. Tests covered result correctness, bounded admission under stalled consumption, early close, out-of-order completion, worker/source failure, parent/child cancellation, multiple completed failures, and source-close failure after settlement. Unfinished named window tasks were checked before runner shutdown. All 4 primary URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. No byte/RSS measurement, blocked/native worker, remote cancellation, repeated shutdown interruption, or exhaustive scheduler exploration was performed.

Verified on: 2026-12-10
