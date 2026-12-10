<a id="topic-2-2-3"></a>

# 2.2.3 Threads vs processes vs asyncio: when to use each

A document service waits for downloads, calculates scores, and sends results to a model provider. One implementation adds threads everywhere. Another puts `async` on every function. Both become slow under load, but for different reasons: the first still runs its Python calculations under one interpreter lock, while the second sometimes blocks the very thread meant to coordinate all its requests.

Choosing an execution model starts with locating the work and its boundaries. What waits? What computes? What must share state? What should happen when the caller gives up? We will follow one small document batch through those questions and construct working thread, process, and asyncio examples.

**Scope:** [2.2.3 Threads vs processes vs asyncio: when to use each](README.md#topic-2-2-3): execution and ownership models, blocking versus async-capable interfaces, process serialization and startup, result/failure propagation, cancellation boundaries, bounded work, and an operational decision framework. This page introduces enough asyncio to make the choice understandable. Detailed event-loop mechanics, task groups, cancellation, and backpressure have their own units in [2.3](README.md#topic-2-3).

**Prerequisites:** functions, lists, exceptions from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17), cleanup from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14), and [2.2.1 GIL](QA-2.2.1-gil.md#topic-2-2-1). That lesson established concurrency versus simultaneous execution and the need for application locks; we reuse those distinctions rather than retest its timing experiment. [2.2.2](QA-2.2.2-memory-management-and-garbage-collection.md#topic-2-2-2) supplies the ownership model behind retained queues and payloads.

**Setup:** CPython 3.13.11 on Linux, GIL enabled; standard library only. Process examples explicitly use the `spawn` start method and must run as saved files in an environment that permits child processes. Do not paste the complete process-pool program into a REPL or notebook. Independently runnable guided blocks and partial fragments are distinguished below. Sleeps simulate waiting; no network, provider, database, or GPU behavior is measured. Examples and capacity scenarios are hypothetical. The complete implementation handles small batches of at most eight items, not an unbounded request stream.

## 2.2.3.1 Classify phases before classifying the service

A **blocking call** occupies its calling thread until the operation returns, even if most of that interval is waiting. A conventional synchronous client might block while a socket waits for a response. An **async-capable interface** instead allows a coroutine to suspend while its operation is pending, so its event-loop thread can run other work.

A workload is **I/O-bound** when waiting for input/output dominates the relevant interval. It is **CPU-bound** when calculation dominates. Those labels belong to the measured phase and conditions, not permanently to an application. Fetching documents can be wait-heavy while parsing and scoring their contents is compute-heavy.

Consider two independent documents, A and B. With one sequential worker, the order might be:

```text
fetch A -> score A -> fetch B -> score B
```

If fetch A is mostly waiting, we could begin fetch B during that wait. If scoring A is a long Python loop in this GIL-enabled interpreter, moving that loop to another thread does not create another lane for parallel Python execution. If we move it to another process, its input and result must cross an ownership boundary.

| Model | How work progresses | Ordinary Python memory | Strong starting use case |
| --- | --- | --- | --- |
| Threads | OS schedules execution paths | Shared within the process | Overlap independent blocking calls |
| Processes | OS schedules separate processes | Separate unless explicitly shared | Parallel independent Python CPU jobs |
| asyncio | Event loop runs tasks cooperatively | Shared within its process | Coordinate many async-capable operations |

The **operating system**, or **OS**, schedules threads and processes. **Cooperative** task execution means a task allows other event-loop work to run when it suspends; it is not preempted into a different asyncio task halfway through arbitrary synchronous Python code. Multiple event loops can exist in different threads, but the examples use one loop in one thread.

These are starting points, not performance guarantees. Native libraries that release the GIL, free-threaded builds, large shared data, and deployment limits can change the preferable design. We will make the costs visible before choosing.

## 2.2.3.2 Choose threads when the interface blocks and the work can overlap

Suppose an existing document client has `fetch(document_id)` and blocks until it returns text. Replacing the client is not necessary merely to overlap two independent requests. A thread pool can call it in worker threads while the coordinator collects results.

This partial fragment assumes an existing blocking function and a finite ID list:

```python
# Partial fragment; blocking_fetch and ids are defined later.
with ThreadPoolExecutor(max_workers=2) as pool:
    documents = list(pool.map(blocking_fetch, ids))
```

The executor permits two active worker threads. Its `map` yields results in input order, so if B finishes before A, the result list can still be `[document_A, document_B]`. Materializing the list waits for results and propagates worker exceptions. The `with` statement waits for executor work during shutdown; it does not abandon running jobs when the block exits because of an exception.

Each call can have its own document argument and local variables, but the threads still share the process. A mutable client, cache, or session is not automatically safe to use concurrently. Verify the specific client's documented concurrency rules and choose a shared instance, per-thread instance, or explicit coordination accordingly. A dictionary that remains structurally valid is not proof that a compound quota or cache policy is correct.

The main costs include worker stacks, context switching, and client-side resource limits. More worker threads can also create more simultaneous connections or requests than the downstream service accepts. Pool size must follow resource and admission limits, not the assumption that sleeping workers are free.

**Try it:** a blocking client is safe only when called by one thread at a time. Would putting one lock around every complete request make a 20-thread pool overlap those requests?

**Answer:** no. If every request holds the same lock throughout its wait, requests remain serialized. Separate safe client instances might help if the library permits that design, but verify the client and connection costs rather than assume them.

## 2.2.3.3 Choose asyncio when the interface cooperates with waiting

A **coroutine function**, declared with `async def`, produces a coroutine object when called. That call alone does not run the body. Awaiting the coroutine runs it within the surrounding async execution. An **event loop** coordinates ready tasks and pending operations; an asyncio **Task** schedules a coroutine so it can progress alongside other scheduled tasks.

`await` waits for an awaitable operation, but it does not guarantee a suspension every time. An operation that is already ready can return without yielding to other tasks. An ordinary synchronous calculation inside an async function remains synchronous work on the loop's thread.

First compare two ways to fetch two values. This guided block is independently runnable:

```python
import asyncio


async def fetch(document_id):
    await asyncio.sleep(0.01)
    return f"doc:{document_id}"


async def demonstrate():
    sequential = []
    for document_id in [0, 2]:
        sequential.append(await fetch(document_id))
    concurrent = await asyncio.gather(fetch(0), fetch(2))
    assert sequential == concurrent == ["doc:0", "doc:2"]

asyncio.run(demonstrate())
```

In the loop, the first fetch must finish before the second fetch is even called. Two awaits do not create overlap by themselves. `gather` schedules the supplied coroutines and returns their results in argument order. Each fetch's `asyncio.sleep` suspends its current task, allowing the other to progress.

A possible concurrent trace is:

```text
loop: start A -> A waits -> start B -> B waits
loop: resume A -> finish A -> resume B -> finish B
```

The trace illustrates one schedule; completion order can differ. The stable result ordering comes from `gather`'s interface, not from all operations finishing in that order.

`asyncio.run` owns the top-level loop lifetime for this standalone program. Do not call it inside an already running event loop; an async application should await its coroutine through that application's existing lifecycle instead.

Now consider the tempting wrapper:

```python
# Partial, deliberately blocking counterexample.
async def bad_fetch(document_id):
    return blocking_client.fetch(document_id)
```

There is no cooperative wait here. While the synchronous client's call blocks, the same event-loop thread cannot run its other tasks. Adding `async` changed the calling convention, not the implementation of the client. A long pure-Python scoring loop has the same event-loop responsiveness problem, even if other threads can make progress elsewhere in the process.

For a blocking I/O function, `await asyncio.to_thread(blocking_fetch, document_id)` can delegate the call to a thread rather than block the loop. It does not turn that function into an async-native implementation or make its client safe for concurrent access. For Python CPU work on the stated GIL-enabled build, a process pool is often the more relevant execution boundary.

**Predict a failure:** an async endpoint uses a truly async client, but runs a large synchronous parsing loop immediately after each response. Why can unrelated requests still become sluggish?

**Answer:** the parsing phase occupies the loop's thread until it returns or reaches a genuine suspension. Async I/O does not make subsequent synchronous processing cooperative. Separate or shorten that phase, and measure whether the proposed offload actually preserves responsiveness.

## 2.2.3.4 Choose processes when independent computation merits the transfer cost

A process pool gives CPU jobs separate interpreters. On this conventional CPython build, they do not all compete for the same interpreter GIL. Parallel execution is possible when available cores and resource limits permit it; speedup is not guaranteed merely because two worker processes exist.

An ordinary list sent to a process worker does not become a shared list. The process-pool interface serializes inputs and reconstructs objects in the worker. **Serialization** represents an object as transferable data; **deserialization** reconstructs it. Python process pools require picklable callables, arguments, and results. Pickle is Python's object-serialization protocol; it is unsafe to load from an untrusted source because deserialization can execute code.

This independently runnable guided block isolates the transfer idea without launching a process:

```python
import pickle

original = ["A"]
received = pickle.loads(pickle.dumps(original))
received.append("B")
assert original == ["A"]
assert received == ["A", "B"]
```

The bytes were created locally from trusted input. The reconstructed list is a separate object. This does not say that every possible object crossing a process boundary is independent: explicitly shared memory, proxies, files, and external database rows have their own sharing contracts. Our complete example sends small strings and receives integers.

A worker function defined at module top level can be imported by the child. A local closure or lambda is not a substitute for an importable process worker. The child's import also explains the need to protect pool creation with `if __name__ == "__main__"`: importing the module must not recursively create another pool.

The **spawn** start method starts a fresh Python interpreter and imports the required program definitions. We select it explicitly rather than depending on platform/version defaults:

```python
# Partial fragment; score_document and documents appear later.
context = multiprocessing.get_context("spawn")
with ProcessPoolExecutor(max_workers=2, mp_context=context) as pool:
    scores = list(pool.map(score_document, documents))
```

This avoids silently relying on a forked copy of the parent. With **fork**, a child begins from an inherited process state; interactions with existing threads, locks, and native runtimes require particular care. Start-method defaults and guidance differ by platform and Python release, so explicit spawn is part of this experiment's reproducibility contract, not a claim that it is always the fastest method.

Processes add interpreter startup, imports, serialization, transfer, and memory costs. Repeatedly sending a large document or model state can outweigh the saved calculation time. A live connection or initialized native runtime is also not an arbitrary portable argument. Define small job messages, establish resources in an appropriate worker lifecycle, and measure on the actual deployment target.

Process separation is useful isolation of ordinary Python state; it is not a security sandbox or a promise that killing a worker rolls back its external effects. Jobs that write to shared services still need idempotency and storage guarantees.

## 2.2.3.5 Build a small batch through explicit boundaries

Our batch contains document IDs zero and two. Both fetch interfaces should return `["doc:0", "doc:2"]`. We implement the same controlled 20-millisecond wait through a synchronous sleep and an asyncio sleep. These simulate equivalent logical results; they are not two measured implementations of a real client.

The scoring function repeatedly adds character values. For text `A`, one pass adds 65, its Unicode character value. Twenty thousand passes add 1,300,000; reducing modulo 1,000,003 leaves 299,997. The modulus keeps the accumulator bounded. This is artificial Python computation that lets us compare results; it is not a document relevance algorithm or a performance benchmark.

The partial scoring fragment makes the state transition visible:

```python
# Partial fragment inside score_document.
score = 0
for _ in range(20_000):
    for character in text:
        score = (score + ord(character)) % 1_000_003
```

For text `AB`, the first inner pass moves from zero to 65 to 131. Subsequent passes repeat the additions before the modulus wraps the value. Each job has its own local accumulator, so the example needs no shared counter or cross-worker result lock.

To keep the example's submission and memory bounds honest, accept only lists or tuples with at most eight items. Document IDs must be integers in the stated illustrative range; document texts must contain one through 64 characters. This is a pedagogical input cap, not a production capacity recommendation. The code still uses only two workers for each pool, so at most two pool jobs execute simultaneously even when the batch contains more items.

### 2.2.3.5.1 Complete runnable implementation

Save as `execution_models.py`. This block replaces the partial fragments. Run `python3 execution_models.py` from a normal shell; the saved module and main guard are essential for spawned workers.

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import multiprocessing
from time import sleep


def checked_batch(values):
    if not isinstance(values, (list, tuple)) or len(values) > 8:
        raise ValueError("provide a list or tuple with at most eight items")
    return tuple(values)


def checked_ids(values):
    ids = checked_batch(values)
    if any(type(value) is not int or not 0 <= value <= 1_000_000 for value in ids):
        raise ValueError("document IDs must be integers from 0 through 1000000")
    return ids


def checked_document(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 64:
        raise ValueError("document text must contain one through 64 characters")
    return text


def blocking_fetch(document_id):
    sleep(0.02)
    return f"doc:{document_id}"


async def async_fetch(document_id):
    await asyncio.sleep(0.02)
    return f"doc:{document_id}"


def fetch_with_threads(ids):
    ids = checked_ids(ids)
    if not ids:
        return []
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(blocking_fetch, ids))


async def fetch_with_asyncio(ids):
    ids = checked_ids(ids)
    return await asyncio.gather(*(async_fetch(value) for value in ids))


def score_document(text):
    text = checked_document(text)
    score = 0
    for _ in range(20_000):
        for character in text:
            score = (score + ord(character)) % 1_000_003
    return score


def score_with_processes(documents):
    documents = checked_batch(documents)
    documents = tuple(checked_document(text) for text in documents)
    if not documents:
        return []
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=2, mp_context=context) as pool:
        return list(pool.map(score_document, documents))


def main():
    ids = [0, 2]
    threaded_documents = fetch_with_threads(ids)
    async_documents = asyncio.run(fetch_with_asyncio(ids))
    assert threaded_documents == async_documents == ["doc:0", "doc:2"]
    expected = [score_document(text) for text in async_documents]
    actual = score_with_processes(async_documents)
    assert actual == expected
    print("documents:", async_documents)
    print("scores:", actual)
    print("execution models agree")


if __name__ == "__main__":
    main()
```

`checked_batch` creates a tuple snapshot of the small input sequence; it is not a deep copy or a synchronization protocol for concurrently mutating callers. The setup uses ordinary sequential caller ownership. `checked_ids` rejects booleans explicitly because they otherwise behave as integers. All public batch paths validate before scheduling their items.

`fetch_with_threads` uses the existing blocking interface; `fetch_with_asyncio` schedules the async-capable one. In the latter, the star before the generator unpacks its produced coroutine objects into `gather` arguments. The empty case produces no fetch operations and returns an empty result list.

`score_with_processes` checks document shape before transfer, then launches the top-level `score_document` function under explicit spawn. The worker also validates its own function input, which lets a direct call or a directly submitted job fail consistently. On successful result collection, scores align with document order even if workers complete out of order.

The coordinator deliberately fetches the whole small batch before scoring it. It does not stream results between stages or overlap those two phases. This keeps ownership and correctness easy to inspect before introducing a more sophisticated pipeline.

The locally verified output is:

```text
documents: ['doc:0', 'doc:2']
scores: [319976, 359976]
execution models agree
```

For `doc:0`, the character values sum to 416 per pass. Twenty thousand passes produce 8,320,000 before reduction, leaving 319,976 modulo 1,000,003. Replacing the final zero with two adds two per pass, so `doc:2` finishes 40,000 higher. The process result agrees with that calculation; it does not establish a speedup or demonstrate two cores running simultaneously.


### 2.2.3.5.2 Combine models at an existing async service boundary

A real async service can coordinate waiting in the event loop and delegate selected calculations to a process pool. It should normally manage a persistent pool through its application lifecycle rather than start one for every request. The partial operation looks like this:

```python
# Partial async-service fragment; pool is application-owned.
loop = asyncio.get_running_loop()
score = await loop.run_in_executor(pool, score_document, document)
```

The loop submits the function to the supplied executor and awaits the result. Supplying a process executor puts the calculation in a process; a thread executor puts it in a thread. Awaiting the result does not itself choose the execution model. The service must still bound submissions and arrange pool startup, shutdown, and error handling.

Creating a pool with a synchronous `with` inside a request coroutine can also block the event loop during shutdown while outstanding jobs finish. Offloading the calculation is only part of the lifecycle problem. The batch script avoids this issue by running process coordination outside a running event loop; it is not a ready-made async server implementation.

## 2.2.3.6 Budget queueing, cancellation, and failure separately

A limit of two workers bounds active pool jobs, not every source of pending work. In Python 3.13, executor `map` collects input iterables immediately; an enormous producer can therefore accumulate queued inputs even with a small pool. Likewise, `gather` over a huge collection creates pending async work without making the remote service faster. The example's eight-item cap bounds this submission burst; a long-lived service needs explicit admission and queue limits.

**Admission control** means deciding whether new work may enter when capacity is limited. **Backpressure** means slowing or otherwise signaling producers when consumers cannot keep up. These decisions should account for connections, memory, downstream quotas, and worker availability. A worker limit and a request-per-second quota are different controls: quickly completed jobs can still exceed a rate quota.

Cancellation also has several meanings:

| Caller action | What it establishes | What it does not establish |
| --- | --- | --- |
| Times out waiting for a future | Wait ended with a timeout | Running worker function stopped |
| Cancels an asyncio task | Cancellation requested at cooperative boundaries | Remote operation was rolled back |
| Cancels a not-yet-running executor future | Accepted cancellation can prevent its execution | Every queued or running job was cancelled |
| Loses a worker process | Process failure can be detected by its supervisor/pool | Its earlier external writes never happened |

A thread cannot be safely treated as a forcibly cancellable arbitrary function. An awaited thread delegation can continue after its awaiting task is cancelled. A running process-pool future likewise is not individually killed merely because the caller no longer wants its result. Python 3.13's process-pool interface here is not a per-job hard-deadline mechanism.

A timeout must therefore connect to an operation's actual timeout or cooperative stop policy. Retries require a separate decision about duplicate effects, as taught in [2.1.10](QA-2.1.10-timing-retry-and-caching-decorators.md#topic-2-1-10). Cancelling a model request locally does not prove that a provider stopped computing or charging for it; that depends on its documented contract.

Our executor examples expose worker errors while collecting results. For asyncio, `gather` normally propagates the first exception to its awaiter without automatically cancelling all other submitted operations. That differs from structured task-group semantics, which are taught in [2.3.2](README.md#topic-2-3-2). Do not assume an exception means sibling work or external effects have stopped. The standalone runner may perform cleanup at its own shutdown; that is a different boundary from `gather` itself.

**Try it:** an async request times out while awaiting a thread performing a blocking upload. May the handler immediately reuse the same mutable upload buffer for a retry?

**Answer:** not merely because the await ended. The worker may still be using that buffer. Establish completion, independent ownership, or an operation-specific stop contract before reusing it. Cancellation and object ownership are connected correctness concerns.

## 2.2.3.7 Defend a choice using the whole workload

For an existing blocking client with modest concurrency, a bounded thread pool is often a practical starting point. For many waits through async-capable libraries in an async application, asyncio avoids needing one blocked OS thread per pending operation. For substantial independent Python CPU jobs on this GIL-enabled build, processes can provide parallel interpreter execution if computation outweighs startup and transfer.

Now qualify those starting choices. A native calculation that releases the GIL may work well in threads. A verified free-threaded CPython configuration can change the Python CPU trade-off, while still requiring application synchronization and package compatibility checks. Large read-mostly data or expensive model initialization can make per-process memory and startup dominant. A graphics processing unit, or GPU, and its runtime have additional sharing and worker-initialization constraints that must come from that runtime's documentation; this page makes no GPU configuration recommendation.

Measure the boundary you intend to improve. **Latency** is elapsed time for one operation; **throughput** is completed operations per interval. Offloading can keep the event loop responsive while leaving a job's own latency unchanged or worse. Extra worker capacity can increase throughput until another limit dominates. Neither outcome follows from the word “async” or the number of cores alone.

For example, a deployment with four service processes, each starting four CPU workers, can create sixteen CPU worker processes before counting the service coordinators. Those are illustrative counts. Available CPU resources may be much smaller because of container limits or other workloads, so the resulting contention can erase the intended gain. Budget worker multiplication across deployment layers, not one pool at a time.

A reviewable decision should name the dominant phases, required library interfaces, ownership boundaries, concurrency/admission bounds, failure behavior, and the measurement that would disprove the choice. That gives the reviewer a design they can challenge rather than a slogan such as “async is faster.”

**Independent exercise:** a service must call an async model client, call an older blocking storage client, and run a long pure-Python scoring step. It already has an event loop and serves multiple requests. Propose boundaries and state three constraints to verify before deployment.

**Solution:** keep the async model call on the loop; delegate the blocking storage operation to a bounded thread execution path if the client's concurrency contract permits it; consider an application-owned process pool for scoring, using small transfer messages and importable workers. Verify client/thread safety and connection limits, process initialization/serialization and memory cost, and admission/cancellation behavior across all three phases. Also measure responsiveness and actual scoring throughput under the deployment's CPU limits. If the scoring work is tiny or its transfer huge, a process pool may lose despite being the initial candidate.

Choose where work waits, where it executes, and who owns its state before choosing a concurrency API. Threads, processes, and asyncio become useful tools when their boundaries match the workload and its failure contracts.

## 2.2.3.8 Appendix: focused cross-model checks

Save as `test_execution_models.py` beside the complete implementation. Run `python3 -m unittest -v test_execution_models.py` in a shell that permits spawned processes. The tests verify ordering, equal results, input bounds, a real child-process boundary, and a worker exception. They deliberately make no speedup or cancellation-timing assertions.

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os
import unittest

from execution_models import (
    fetch_with_asyncio, fetch_with_threads, score_document,
    score_with_processes,
)


class ExecutionModelTests(unittest.TestCase):
    def test_thread_fetch_results(self):
        self.assertEqual(fetch_with_threads([0, 2]), ["doc:0", "doc:2"])

    def test_async_fetch_results(self):
        result = asyncio.run(fetch_with_asyncio([0, 2]))
        self.assertEqual(result, ["doc:0", "doc:2"])

    def test_empty_batches(self):
        self.assertEqual(fetch_with_threads([]), [])
        self.assertEqual(asyncio.run(fetch_with_asyncio([])), [])
        self.assertEqual(score_with_processes([]), [])

    def test_known_score(self):
        self.assertEqual(score_document("A"), 299997)

    def test_process_results_match_local_results(self):
        documents = ["doc:0", "doc:2", "A"]
        expected = [score_document(text) for text in documents]
        self.assertEqual(score_with_processes(documents), expected)

    def test_batch_and_id_limits(self):
        for ids in [[True], [-1], [1_000_001], list(range(9)), iter([0])]:
            with self.subTest(ids=repr(ids)):
                with self.assertRaises(ValueError):
                    fetch_with_threads(ids)
                with self.assertRaises(ValueError):
                    asyncio.run(fetch_with_asyncio(ids))

    def test_document_limits(self):
        for documents in [[""], ["A" * 65], [None], ["A"] * 9]:
            with self.subTest(documents=documents):
                with self.assertRaises(ValueError):
                    score_with_processes(documents)

    def test_real_child_process(self):
        context = multiprocessing.get_context("spawn")
        with ProcessPoolExecutor(max_workers=1, mp_context=context) as pool:
            child_pid = pool.submit(os.getpid).result(timeout=10)
        self.assertNotEqual(child_pid, os.getpid())

    def test_worker_error_reaches_caller(self):
        context = multiprocessing.get_context("spawn")
        with ProcessPoolExecutor(max_workers=1, mp_context=context) as pool:
            with self.assertRaisesRegex(ValueError, "one through 64"):
                pool.submit(score_document, "").result(timeout=10)


if __name__ == "__main__":
    unittest.main()
```

The two ten-second future timeouts make unexpected waits visible during test execution; they are not process-kill deadlines. Executor context exit still manages worker shutdown. The child-process test establishes a separate process ID, not that every configured worker was active or that calculations ran simultaneously on different cores.

## Sources

- Python Software Foundation, [Python 3.13: concurrent.futures](https://docs.python.org/3.13/library/concurrent.futures.html). Supports executor interfaces, ordered map results, eager input collection, picklability/importability requirements, worker errors, timeout/cancellation limits, and shutdown behavior.
- Python Software Foundation, [Python 3.13: multiprocessing, contexts and start methods](https://docs.python.org/3.13/library/multiprocessing.html#contexts-and-start-methods). Supports separate-process execution, spawn/import requirements, start-method distinctions, transfer/shared-state boundaries, and startup/resource implications. This example explicitly chooses spawn rather than relying on a default.
- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). Supports coroutine/task distinctions, scheduling, sleep, gather ordering/failure behavior, cooperative cancellation, and delegation through to_thread. Detailed task-group and timeout treatment is deferred to the numbered async units.
- Python Software Foundation, [Python 3.13: Developing with asyncio](https://docs.python.org/3.13/library/asyncio-dev.html). Supports event-loop execution and the effects of blocking work, thread-safety boundaries, and the need to offload unsuitable operations.
- Python Software Foundation, [Python 3.13: Event loop, executing code in thread or process pools](https://docs.python.org/3.13/library/asyncio-eventloop.html#executing-code-in-thread-or-process-pools). Supports explicit executor selection and the async/service offload boundary.
- Python Software Foundation, [Python 3.13: pickle](https://docs.python.org/3.13/library/pickle.html). Supports serialization, importable function representation, and the prohibition on treating untrusted pickle data as safe input.
- Python Software Foundation, [Python 3.13: threading, GIL and performance considerations](https://docs.python.org/3.13/library/threading.html#gil-and-performance-considerations) and [free-threading HOWTO](https://docs.python.org/3.13/howto/free-threading-python.html). Support conventional GIL-related limits and the need to qualify execution-model choices by interpreter configuration and package support.

Verification: both independently runnable guided examples, the complete saved-file program, and all nine focused tests passed on Linux with GIL-enabled CPython 3.13.11 using explicit spawn for process pools. Verified results include ordered thread/async fetches, equal local/process scores, empty inputs, invalid/bounded inputs, a distinct child process ID, and worker-error propagation. All eight primary-source URLs returned HTTP 200, with linked fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 54 QA files were checked. Study checkboxes and earlier lessons are unchanged. Remaining execution gaps: free-threaded builds, other operating systems, real client libraries, GPU/native runtimes, sustained-load performance, and production cancellation/failure recovery were not exercised. Their discussion is qualified guidance or documented API behavior, not a claim of local production verification.

Verified on: 2026-12-10
