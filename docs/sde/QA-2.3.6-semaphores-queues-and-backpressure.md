<a id="topic-2-3-6"></a>

# 2.3.6 Semaphores, queues, and backpressure

A document service limits uploads to five at a time, yet memory keeps growing. Thousands of tasks are waiting for their turn, each retaining a payload. Replacing those tasks with a queue helps until the producer begins creating a new task for every blocked queue insertion. The waiting work has moved, but it has not disappeared.

A capacity design must say what it bounds: operations currently using a resource, items buffered for later work, or work admitted from outside. We will separate those quantities, then construct a pipeline whose producer really slows down when its consumers cannot keep up.

**Scope:** [2.3.6 Semaphores, queues, and backpressure](README.md#topic-2-3-6): semaphore permits, bounded queues, task accounting, producer backpressure, fixed worker pools, graceful queue shutdown, failure/cancellation ownership, overload policy, and the limits of item-count bounds. Python 3.13's queue shutdown API is part of the implementation, not assumed available on older interpreters.

**Prerequisites:** [2.3.2 Task ownership](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2), [2.3.3 Cancellation and deadlines](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), [2.3.4 Worker lifetime after an await ends](QA-2.3.4-blocking-calls-and-run-in-executor.md#topic-2-3-4), and [2.3.5 Database connection capacity](QA-2.3.5-async-database-sessions.md#topic-2-3-5). Async generators, used as an incremental source here, build on [2.1.5 Iterators and generators](QA-2.1.5-iterators-and-generators.md#topic-2-1-5).

**Setup:** CPython 3.13.11, standard library only, one asyncio loop thread and ordinary task scheduling. Guided Python blocks run independently. Save the complete pipeline and appendix tests as named below. Sources are owned native async generators yielding bounded integer document IDs; handlers are cooperative async functions that do not suppress cancellation or independently cancel their worker. Only the pipeline owner/group cancels workers. No real provider, database, network throughput, or distributed admission system is measured. All service examples and capacity numbers are hypothetical.

## 2.3.6.1 A semaphore counts permits, not all waiting work

A **semaphore** maintains a count of available permits. Acquiring a permit reduces that count; when none are available, a task waits. Releasing a permit makes capacity available again. A permit should represent a specific resource interval, such as an active provider request or checked-out device slot.

The basic partial usage is:

```python
# Partial fragment; permits and upload are already defined.
async with permits:
    await upload(document)
```

`async with` acquires before entering and releases after the body exits, including by an exception. It avoids leaking permits when ordinary failures interrupt the body. It does not roll back an upload, enforce a request-per-second quota, or ensure that external work actually stopped when the await ended.

For two permits and three operations, follow the count:

```text
available = 2
A acquires -> available = 1; A active
B acquires -> available = 0; A and B active
C waits   -> available = 0; C has no permit
A releases -> one waiting operation may acquire
```

The diagram does not promise a particular task-selection order. Do not derive a general fairness or priority guarantee from a test where one waiter happened to resume first.

`asyncio.Semaphore` permits extra releases, so accidental over-release can inflate its count. `BoundedSemaphore` additionally raises ValueError when release would increase its counter above its initial value. That check helps expose mismatched accounting; it does not attach a permit to a particular task or prove every release was made by the right owner.

This guided example checks release across a failed operation:

```python
import asyncio


async def main():
    permits = asyncio.BoundedSemaphore(1)
    try:
        async with permits:
            raise LookupError("upload failed")
    except LookupError:
        pass
    async with permits:
        assert permits.locked()
    try:
        permits.release()
    except ValueError:
        pass
    else:
        raise AssertionError("extra release was accepted")

asyncio.run(main())
```

The second acquisition succeeds because the first async context released its permit while unwinding. With the sole permit held, `locked()` reports that another immediate acquisition would have to wait. We use over-release only as an intentional negative check, not as normal control flow.

Creating a separate semaphore inside every request would give each request its own independent capacity. Share a limiter at the scope of the resource being limited. Even a correctly shared limiter inside one service process does not coordinate other processes or machines: four processes each permitting five calls can admit twenty calls in total.

Most importantly, this limiter does not bound the number of waiting tasks. Creating a million Tasks that each acquire one semaphore still creates a million task objects and can retain a million inputs. Bound admission or move to fixed workers and an incrementally fed queue.

## 2.3.6.2 Give waiting jobs a bounded buffer

An `asyncio.Queue` stores items for consumers on the same event loop. Its ordinary form is **FIFO**, first in, first out: gets remove queued items in their insertion order. Multiple consumers can complete those items in a different order, so FIFO buffering does not establish FIFO completion.

A positive `maxsize` limits items still inside the queue. `await queue.put(item)` suspends when the buffer is full, then proceeds when space is available. `await queue.get()` suspends when it is empty. These waits let the loop run other tasks; they do not block the operating-system thread like a synchronous queue wait would.

The default `maxsize=0` means unbounded, not “no buffering.” Validate a configured bounded capacity as positive instead of letting zero quietly remove the limit.

A small controlled example is independently runnable:

```python
import asyncio


async def main():
    queue = asyncio.Queue(maxsize=1)
    await queue.put("A")
    attempting = asyncio.Event()
    inserted = asyncio.Event()

    async def producer():
        attempting.set()
        await queue.put("B")
        inserted.set()

    task = asyncio.create_task(producer())
    try:
        await attempting.wait()
        assert not inserted.is_set()
        assert await queue.get() == "A"
        queue.task_done()
        await task
        assert await queue.get() == "B"
        queue.task_done()
        await queue.join()
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)

asyncio.run(main())
```

The queue initially holds A. The producer signals it is attempting B, then cannot finish insertion until A is removed. The coordinator observes that B has not yet been inserted. After removing A, it allows the producer to complete, retrieves B, and balances both dequeues with task accounting. No timing assumption is needed.

`put_nowait` instead raises QueueFull immediately when no room remains. That is useful when the policy is to reject or defer admission rather than wait. Do not first check `full()`, await something else, and then assume the earlier observation reserves a slot. Use the queue operation to establish whether insertion actually happened.

### 2.3.6.2.1 get removes an item; task_done completes its accounting

A successful put increments the queue's unfinished-work count. Getting the item removes it from the buffer, but does not decrement that count. The consumer calls `task_done()` once for each successfully retrieved item after accounting for its processing attempt. `join()` waits until that unfinished-work count reaches zero.

For a worker, place get before the try/finally that balances task_done:

```python
# Partial worker fragment; get must succeed before task_done.
item = await queue.get()
try:
    await handle(item)
finally:
    queue.task_done()
```

If cancellation happens while awaiting get, no item was obtained and no acknowledgement is due. If processing fails after get, the finally balances that retrieved item. Extra task_done calls raise ValueError; missing calls can make join wait forever.

This accounting is not a durable business acknowledgement. A failed handler can still call task_done during cleanup. A correct pipeline must propagate that handler failure rather than interpret join alone as proof that every job succeeded. TaskGroup will supply that separate failure/lifetime boundary in our implementation.

**Try it:** one worker has retrieved A, and the buffer is empty. Is join allowed to finish solely because `queue.empty()` is true?

**Answer:** no. A is no longer buffered but remains unfinished until its matching task_done. Buffer occupancy and work completion are different quantities.

## 2.3.6.3 Make backpressure reach the producer

**Backpressure** is a mechanism that makes a faster producer slow down when its consumer lacks capacity. A bounded buffer is one part of it. The producer must actually await the capacity boundary instead of hiding the wait inside unlimited new tasks.

```python
# Partial correct producer: wait before requesting more input.
async for document_id in source:
    await queue.put(document_id)
```

```python
# Partial incorrect producer: blocked puts can accumulate as Tasks.
async for document_id in source:
    asyncio.create_task(queue.put(document_id))
```

In the first loop, a full queue suspends the producer before it asks the source for the next item. In the second, the source can keep yielding while Tasks and their item references accumulate outside the queue. The queue's internal size remains bounded, but the surrounding system may not be.

Now let the worker count be W and queue capacity be Q. A fixed worker pool can own at most W items after get, and the queue can hold at most Q more. With one producer awaiting put directly, it can also hold one already-pulled item that has not yet entered the queue:

```text
source -> producer-held item -> queue [at most Q]
                                  |
                                  v
                           workers [at most W]
                                  |
                                  v
                           awaited handler/sink
```

The letters W and Q are counts, not byte budgets. This graph bounds pending/worker-owned job slots in this stage by W + Q + 1, excluding the source's own buffers, handler-internal allocations, retained outputs, and other stages. Large variable-sized payloads need size limits or byte-weighted admission as well. Our queue carries small bounded document IDs; a worker can obtain heavier payloads only under a separately understood handler contract.

An **async generator** yields one item at a time while allowing its producer logic to await when needed. It does not guarantee that the underlying source has no prefetch buffer. Backpressure reaches only as far upstream as each adapter cooperates with waiting. Reading an entire file or materializing all IDs into a list before yielding still retains that input elsewhere.

A worker pool already bounds its active handler calls. A separate semaphore is useful when several pools share a resource or when a narrower phase needs its own limit; it is not mandatory decoration on every worker. If there are eight workers but only two provider permits, other workers can wait for the permits while still owning their dequeued jobs. Include those held jobs in the capacity model.

**Predict a flaw:** a handler sends results to a second stage by creating a new Task for each output and returning immediately. Does the first queue's bound control that downstream work?

**Answer:** no. The handler has detached another growing task population. Await a bounded downstream admission operation or transfer ownership to a separately bounded subsystem. Backpressure is an end-to-end chain, not a property inherited from one queue constructor.

## 2.3.6.4 Stop admission, drain accounting, and settle the workers

Python 3.13 added Queue.shutdown and QueueShutDown. A graceful `queue.shutdown()` prevents future puts, while already queued items can still be retrieved. Once the buffer has drained, gets raise QueueShutDown and workers can exit. Normal join accounting still requires one task_done for each retrieved item.

Our success path will stop queue admission after the finite source is exhausted, await join, then leave TaskGroup after its workers finish. No sentinel object is needed. A **sentinel** is a special item used to signal end-of-input; it is a common alternative for older versions, but it needs its own correct count/ownership rules.

`shutdown(immediate=True)` has a different contract. It discards buffered work and changes join behavior, so join can be released without normal processing of every queued item. It also does not forcibly terminate a handler already running. Do not use immediate shutdown and then claim that join proves the batch was successfully handled.

For failure, TaskGroup cancels cooperating siblings and interrupts the producer's scope. We do not keep waiting on queue.join after a failed group as if every buffered item must still succeed. Retrieved items get balanced in worker finally blocks; items never retrieved may be abandoned when the failed local pipeline unwinds. They are not automatically retried, persisted, or reported as successful.

This distinction is essential for an in-memory queue: it does not survive a process crash and does not provide exactly-once effects. A retry may repeat effects completed before failure. Use operation identity, idempotency, and a durable queue/recording design if those are required by the application.

### 2.3.6.4.1 Complete runnable pipeline

Save as `bounded_pipeline.py`, then run `python3 bounded_pipeline.py`. The pipeline owns the supplied native async generator and closes it when its scope ends. Its handler must finish its owned work before returning, propagate failures, and cooperate with owner/group cancellation. A handler must not independently cancel its worker; TaskGroup does not treat a child-only cancellation as an ordinary child failure, so independent worker revocation would need additional supervision policy.

```python
import asyncio
from contextlib import aclosing
from dataclasses import dataclass


@dataclass
class PipelineStats:
    submitted: int = 0
    completed: int = 0
    active: int = 0
    peak_active: int = 0
    peak_queued: int = 0


async def consume_documents(source, handle, *, workers=2, capacity=2):
    async with aclosing(source):
        if type(workers) is not int or not 1 <= workers <= 32:
            raise ValueError("workers must be an integer from 1 through 32")
        if type(capacity) is not int or not 1 <= capacity <= 1024:
            raise ValueError("capacity must be an integer from 1 through 1024")
        queue = asyncio.Queue(maxsize=capacity)
        stats = PipelineStats()

        async def worker():
            while True:
                try:
                    document_id = await queue.get()
                except asyncio.QueueShutDown:
                    return
                stats.active += 1
                stats.peak_active = max(stats.peak_active, stats.active)
                try:
                    await handle(document_id)
                    stats.completed += 1
                finally:
                    stats.active -= 1
                    queue.task_done()

        async with asyncio.TaskGroup() as group:
            for index in range(workers):
                group.create_task(worker(), name=f"document-worker:{index}")
            async for document_id in source:
                if type(document_id) is not int or not 0 <= document_id <= 1_000_000:
                    raise ValueError("source must yield bounded integer document IDs")
                await queue.put(document_id)
                stats.submitted += 1
                stats.peak_queued = max(stats.peak_queued, queue.qsize())
            queue.shutdown()
            await queue.join()
        return stats


async def document_ids(count):
    for document_id in range(count):
        yield document_id


async def main():
    total = 0

    async def handle(document_id):
        nonlocal total
        await asyncio.sleep(0)
        total += document_id

    stats = await consume_documents(document_ids(6), handle, workers=2, capacity=2)
    print("submitted/completed:", stats.submitted, stats.completed)
    print("handler total:", total)
    print("active bound respected:", stats.peak_active <= 2)
    print("queue bound respected:", stats.peak_queued <= 2)
    print("active after return:", stats.active)


if __name__ == "__main__":
    asyncio.run(main(), debug=True)
```

`aclosing` awaits the async generator's close operation on exit. It makes source ownership explicit on success, validation failure, worker failure, and ordinary cancellation unwinding. Custom source cleanup that raises or refuses to settle needs its own failure policy; the example assumes a cooperative native async generator.

Configuration bounds are illustrative safeguards, not universal worker/queue recommendations. Exact-int checks reject booleans. Invalid configuration raises before TaskGroup begins. An invalid yielded ID is detected inside that group body, so it escapes through the group's grouped-error boundary rather than as an unwrapped input error. This difference is tested.

The fixed number of worker Tasks is independent of the number of source items. One producer, the current coordinator, awaits each put directly. The pipeline does not retain all outputs: it returns counters, and an awaited handler owns any output policy. The demonstration's handler stores only a running total; a real handler could write to an appropriately bounded sink.

`active` counts handlers entered but not yet exited; it decreases even when a handler raises. `completed` counts only successful handler returns. `peak_queued` records occupancy observed after successful puts, not a latency statistic. No awaits occur in these short counter updates, and all updates happen on one loop thread; this is not a thread-safe metrics object for arbitrary external writers.

Expected output is:

```text
submitted/completed: 6 6
handler total: 15
active bound respected: True
queue bound respected: True
active after return: 0
```

IDs zero through five sum to fifteen. The bounds follow from the fixed worker population and positive queue capacity, while the complete result additionally depends on successful handler completion and TaskGroup exit. Output ordering is not promised; handlers can finish out of input order.

## 2.3.6.5 Trace what happens when the consumers stop

Take one worker, a one-item queue, and IDs zero through three. Hold the handler behind an Event. Once the worker owns zero, the queue can buffer one, and the producer can pull two before blocking on its put. It cannot yet ask the source for three:

```text
worker owns: 0
queue holds: 1
producer holds, waiting to put: 2
source has not yielded: 3
```

The integration test signals when the third item is pulled, checks that the source has not progressed to the fourth, then opens the handler gate and verifies all four complete. This tests real producer backpressure rather than merely inspecting Queue.maxsize.

On a handler error, a different guarantee matters. The failing worker balances task_done for its current item, then its exception escapes. TaskGroup cancels the other workers and the producer's active scope, waits for their cleanup, and reports an ExceptionGroup. The source closes through aclosing. Already completed effects remain completed, and queued items may remain unprocessed; there is no normal stats return claiming otherwise.

A cancellation of the pipeline owner similarly unwinds cooperating workers and the source. If a handler delegates blocking work to a thread and cancellation ends the await before that thread stops, the pipeline's active count now measures handler lifetime, not that thread's true operation lifetime. The permit/worker bound only matches reality when the handler contract is honored. Reuse the actual-worker-ownership design from 2.3.4 rather than release capacity based solely on an abandoned await.

**Try it:** one worker processes an item successfully but forgets task_done. Would increasing queue capacity repair normal shutdown?

**Answer:** no. The unfinished-work count still includes that item, so join can wait indefinitely even when every buffer is empty. Repair the acknowledgement invariant rather than change buffer sizing.

## 2.3.6.6 Choose an overload policy, not an arbitrarily large queue

Suppose arrivals average ten jobs per second while consumers can complete six under the current workload. In a simplified sustained-overload model, backlog grows by about four jobs per second. A twelve-item buffer buys roughly three seconds before it fills; it does not increase the six-per-second service capacity. These are illustrative averages that ignore variability and startup effects, not a measured sizing formula.

Once the buffer fills, a service must slow admission, reject work, shed selected work, or transfer it to a separately bounded/durable system. An in-process producer can await put. A request-facing API can use an explicit admission deadline or immediate rejection policy. A queue of producer Tasks outside that policy can still grow without bound, so request-server and upstream limits matter too.

Long buffers also retain stale work. A document job whose caller's deadline expired while queued may no longer be useful. Include queue waiting in the intended deadline and define cancellation/removal/skip policy rather than resetting the budget only when a worker starts. Queue APIs do not supply arbitrary-item cancellation and durable ownership by themselves.

Concurrency and rate limits remain distinct. Five active-operation permits allow only five overlapping intervals; quickly completed calls can still produce a high request rate. A token or time-based limiter from [1.3.4](QA-1.3.4-rate-limiter.md#topic-1-3-4) addresses a different constraint. Providers may impose several limits at once, and local controls must cover the actual scope of those limits.

Fairness is another policy. One tenant can occupy every queue slot unless admission separates or schedules competing tenants. FIFO order alone is not a resource-allocation contract between tenants with different job costs. Avoid claiming fairness, global quotas, or bounded bytes from a single local queue and semaphore.

**Independent exercise:** a service runs four processes. Each creates five workers and a queue of ten document IDs. Each handler calls a provider, then creates an untracked Task to write a large result. The team claims the design bounds all work at fifteen jobs and all memory by queue capacity. Identify the missing boundaries.

**Solution:** the fifteen-job worker-plus-buffer count is per process and excludes a producer-held item, upstream buffers, and retained outputs. Across processes the worker/queue counts multiply. Detached result-writer Tasks bypass downstream backpressure and can retain arbitrarily many large results. Await bounded downstream admission, define ownership through output completion, account for byte sizes, and coordinate any provider-wide quota at its actual scope.

Capacity becomes a dependable property when every place that can retain work has an owner and a limit. A semaphore limits an active interval, a queue limits a buffer, and backpressure connects those local limits to the producer that would otherwise outrun them.

## 2.3.6.7 Appendix: focused capacity, accounting, and cleanup checks

Save as `test_bounded_pipeline.py` beside the complete script. Run `python3 -W error::RuntimeWarning -m unittest -v test_bounded_pipeline.py`. Events establish causal order; no test asserts a particular elapsed duration. Small collected lists below belong only to finite verification inputs, not the pipeline's output-retention design.

```python
import asyncio
import unittest

from bounded_pipeline import consume_documents, document_ids


class BoundedPipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_normal_and_empty_sources(self):
        seen = []

        async def handle(item):
            await asyncio.sleep(0)
            seen.append(item)

        stats = await consume_documents(document_ids(6), handle, workers=2, capacity=2)
        self.assertEqual(sorted(seen), list(range(6)))
        self.assertEqual((stats.submitted, stats.completed, stats.active), (6, 6, 0))
        self.assertLessEqual(stats.peak_active, 2)
        self.assertLessEqual(stats.peak_queued, 2)
        empty = await consume_documents(document_ids(0), handle)
        self.assertEqual((empty.submitted, empty.completed), (0, 0))

    async def test_full_buffer_stops_incremental_source(self):
        pulled = []
        third_pulled = asyncio.Event()
        release = asyncio.Event()
        seen = []

        async def source():
            for item in range(4):
                pulled.append(item)
                if item == 2:
                    third_pulled.set()
                yield item

        async def handle(item):
            await release.wait()
            seen.append(item)

        task = asyncio.create_task(consume_documents(source(), handle, workers=1, capacity=1))
        try:
            await third_pulled.wait()
            self.assertEqual(pulled, [0, 1, 2])
            self.assertFalse(task.done())
            release.set()
            stats = await task
            self.assertEqual(seen, [0, 1, 2, 3])
            self.assertEqual((stats.peak_active, stats.peak_queued), (1, 1))
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_worker_failure_closes_source_and_settles_handlers(self):
        closed = asyncio.Event()
        active = set()

        async def source():
            try:
                for item in range(100):
                    yield item
            finally:
                closed.set()

        async def handle(item):
            active.add(item)
            try:
                if item == 0:
                    raise LookupError("handler failed")
                await asyncio.Event().wait()
            finally:
                active.remove(item)

        with self.assertRaises(ExceptionGroup) as caught:
            await consume_documents(source(), handle, workers=2, capacity=1)
        self.assertTrue(any(isinstance(error, LookupError) for error in caught.exception.exceptions))
        self.assertTrue(closed.is_set())
        self.assertEqual(active, set())

    async def test_source_failure_cancels_an_active_handler(self):
        entered = asyncio.Event()
        handler_closed = asyncio.Event()

        async def source():
            yield 0
            await entered.wait()
            raise ValueError("source failed")

        async def handle(item):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                handler_closed.set()

        with self.assertRaises(ExceptionGroup) as caught:
            await consume_documents(source(), handle, workers=1, capacity=1)
        self.assertTrue(any(isinstance(error, ValueError) for error in caught.exception.exceptions))
        self.assertTrue(handler_closed.is_set())

    async def test_owner_cancellation_closes_source_and_handler(self):
        entered = asyncio.Event()
        source_closed = asyncio.Event()
        handler_closed = asyncio.Event()

        async def source():
            try:
                for item in range(100):
                    yield item
            finally:
                source_closed.set()

        async def handle(item):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                handler_closed.set()

        task = asyncio.create_task(consume_documents(source(), handle, workers=1, capacity=1))
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(source_closed.is_set())
        self.assertTrue(handler_closed.is_set())

    async def test_cancelled_holder_releases_semaphore_permit(self):
        permits = asyncio.BoundedSemaphore(1)
        entered = asyncio.Event()

        async def holder():
            async with permits:
                entered.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(holder())
        await entered.wait()
        self.assertTrue(permits.locked())
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        async with permits:
            self.assertTrue(permits.locked())
        self.assertFalse(permits.locked())

    async def test_invalid_configuration_is_rejected(self):
        async def handle(item):
            pass

        for workers, capacity in [(0, 1), (True, 1), (33, 1), (1, 0), (1, True), (1, 1025)]:
            with self.subTest(workers=workers, capacity=capacity):
                with self.assertRaises(ValueError):
                    await consume_documents(document_ids(0), handle,
                                            workers=workers, capacity=capacity)

    async def test_invalid_source_item_is_grouped(self):
        async def source():
            yield True

        async def handle(item):
            pass

        with self.assertRaises(ExceptionGroup) as caught:
            await consume_documents(source(), handle)
        self.assertTrue(any(isinstance(error, ValueError) for error in caught.exception.exceptions))

    async def test_get_does_not_complete_unfinished_accounting(self):
        queue = asyncio.Queue(maxsize=1)
        await queue.put("A")
        self.assertEqual(await queue.get(), "A")
        entered = asyncio.Event()

        async def joiner():
            entered.set()
            await queue.join()

        task = asyncio.create_task(joiner())
        try:
            await entered.wait()
            self.assertFalse(task.done())
            queue.task_done()
            await task
            with self.assertRaises(ValueError):
                queue.task_done()
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_graceful_shutdown_drains_buffer(self):
        queue = asyncio.Queue(maxsize=1)
        await queue.put("A")
        queue.shutdown()
        with self.assertRaises(asyncio.QueueShutDown):
            await queue.put("B")
        self.assertEqual(await queue.get(), "A")
        queue.task_done()
        await queue.join()
        with self.assertRaises(asyncio.QueueShutDown):
            await queue.get()

    async def test_immediate_shutdown_discards_buffered_item(self):
        queue = asyncio.Queue(maxsize=1)
        await queue.put("A")
        queue.shutdown(immediate=True)
        await queue.join()
        with self.assertRaises(asyncio.QueueShutDown):
            await queue.get()


if __name__ == "__main__":
    unittest.main()
```

The immediate-shutdown test deliberately shows join returning without a consumer processing A. The worker-failure test checks a flat controlled error group; production nested groups need the structure-aware handling discussed in 2.3.2. The cancellation test covers one cooperative cancellation, not a handler that suppresses it or a thread that keeps running after its await ends.

## Sources

- Python Software Foundation, [Python 3.13: Synchronization Primitives, Semaphore](https://docs.python.org/3.13/library/asyncio-sync.html#semaphore). Supports permit accounting, async context management, BoundedSemaphore over-release detection, and the asyncio rather than OS-thread synchronization boundary.
- Python Software Foundation, [Python 3.13: Queues](https://docs.python.org/3.13/library/asyncio-queue.html). Supports positive versus unbounded capacities, put/get behavior, unfinished-work accounting, join, QueueFull, and graceful/immediate shutdown semantics introduced in 3.13.
- Python Software Foundation, [Queue implementation at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/queues.py) and [synchronization implementation at v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Lib/asyncio/locks.py). Support the tested patch version's capacity, waiter, shutdown, and permit/accounting behavior. Private counters are not used by the implementation or tests.
- Python Software Foundation, [Python 3.13: Task groups](https://docs.python.org/3.13/library/asyncio-task.html#task-groups) and [contextlib.aclosing](https://docs.python.org/3.13/library/contextlib.html#contextlib.aclosing). Support child-lifetime/failure propagation and explicit closure of the owned async generator. Capacity arithmetic and overload numbers are explained illustrative models, not measured service results.

Verification: both independent guided examples, the complete pipeline with asyncio debug enabled, and all 11 focused tests passed on Linux with CPython 3.13.11. RuntimeWarning was configured as an error. Recorded output matches the success totals and capacity observations. Tests cover full-buffer producer backpressure, task_done/join accounting, graceful versus immediate shutdown, semaphore release on cancellation, empty input, validation/grouped errors, worker and source failure, source closure, and owner cancellation. No latency threshold or throughput estimate was asserted as a measured service result. All six primary-source URLs returned HTTP 200, with source fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 60 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the stated cooperative pipeline. Noncooperating/self-cancelling handlers, repeated cancellation, real provider effects, distributed quotas, durable recovery, and byte-weighted admission were not implemented or exercised; the text states those boundaries explicitly.

Verified on: 2026-12-10
