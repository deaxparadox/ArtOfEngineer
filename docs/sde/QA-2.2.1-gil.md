<a id="topic-2-2-1"></a>

# 2.2.1 GIL

A document worker spends most of its time calculating scores in Python. Giving it two worker threads does not halve the calculation time. Yet two threads waiting for external responses can finish their combined work sooner than one. Meanwhile, a shared counter can lose an update in either design. Those observations concern three different questions: what can execute simultaneously, what can overlap while waiting, and what preserves application correctness.

The **Global Interpreter Lock**, or **GIL**, helps explain the first two. It does not answer the third for us. We will trace that distinction, construct a repeatable lost update, repair it with an application lock, and measure waiting and calculation separately.

**Scope:** [2.2.1 GIL](README.md#topic-2-2-1): the conventional CPython execution constraint, release around waiting and selected native operations, synchronization boundaries, controlled measurements, and version-dependent free-threaded builds. The broader choice among execution models belongs to [2.2.3](README.md#topic-2-2-3); memory-management details belong to [2.2.2](README.md#topic-2-2-2). We introduce only the prerequisites needed here.

**Prerequisites:** ordinary function calls, loops, mutable state from [2.1.1](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), cleanup through `with` from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14), and failure propagation from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17). No threading background is assumed.

**Setup:** CPython 3.13, standard library only. Local execution uses CPython 3.13.11 on Linux with the GIL enabled. Independently runnable guided blocks are labeled as such; partial fragments are not standalone programs. The complete experiment and appendix form one script. Timed sleeps represent controlled waiting, not measured network behavior. Free-threaded behavior is documented separately from what was executed locally. All backend scenarios are hypothetical.

## 2.2.1.1 Identify which execution boundary is constrained

A **process** is a running program with its own execution resources and address space. A **thread** is an execution path within a process. Threads in that process can refer to the same Python list or dictionary, so moving work to another thread does not automatically copy its inputs or isolate its mutations.

A processor **core** can execute work independently of other cores. **Parallel execution** means work actually runs at the same time. **Concurrency** means multiple tasks can make progress over an overlapping period, including by taking turns. Two threads can be concurrent on one core; having two threads does not establish that two cores are executing their Python calculations simultaneously.

For the conventional GIL-enabled CPython interpreter used here, only one thread at a time executes Python bytecode within that interpreter. **Bytecode** is the interpreter's lower-level instruction representation of Python code. The GIL is an internal lock involved in coordinating access to interpreter-managed objects. It is a CPython runtime mechanism, not a requirement that every implementation of the Python language have the same execution restriction.

Why coordinate that access? CPython maintains internal state while handling objects. One example is a **reference count**, a count used to track references to an object. If two native execution paths updated an unprotected count simultaneously, one update could be lost. The conventional interpreter's locking design protects internal operations like these. How objects are reclaimed deserves its own lesson; the important distinction here is between protecting runtime bookkeeping and protecting your business rule.

For two Python loops in one conventional interpreter, the conceptual schedule looks like this:

```text
Time ->
Thread A: Python work | waiting     | Python work
Thread B: waiting     | Python work| waiting
GIL:      held by A   | held by B  | held by A
```

The columns show possible turns, not fixed-duration time slices. They do not promise alternation, fairness, or a particular instruction at which another thread runs. The operating system schedules threads, while the interpreter's switching machinery affects when another thread can obtain the GIL. Changing `sys.setswitchinterval` changes an ideal switching interval; it does not create a real-time scheduling guarantee or allow two GIL-protected Python loops to execute in parallel.

An ordinary Python function is not one indivisible GIL-protected transaction. It may perform many operations, call other functions, or enter a wait that allows another thread to run. We will exploit an explicit waiting point to make that visible rather than hope a particular loop happens to lose updates.

## 2.2.1.2 See why waiting can overlap

Suppose worker A asks an external service for a result. During much of the request it is waiting for bytes, rather than executing Python instructions. CPython releases the GIL around supported blocking input/output operations, allowing another thread to execute Python while A waits. **Input/output**, abbreviated **I/O**, means interactions such as reading a socket or a file. The exact release behavior belongs to the called implementation; a function's name or its use of C alone is not sufficient evidence.

A simplified trace is:

```text
Thread A: Python -> release GIL -> wait -> reacquire -> Python
Thread B:          acquire -> Python -> release
```

A's wait can overlap B's work. When A's external operation completes, it still needs the necessary interpreter access before resuming its Python execution. Completion of I/O is not a promise that its Python callback runs immediately.

We can study waiting without an external service. `time.sleep` suspends the calling thread for a requested duration, subject to scheduling delays. It is useful here as a controlled waiting operation, but it does not reproduce connection setup, server queues, data transfer, or service failures.

First learn the small thread-pool interface used by the experiments. A **thread pool** maintains workers that execute submitted functions. `ThreadPoolExecutor(max_workers=2)` permits up to two worker threads. Its `map` calls a function for each input and yields results in input order; that output order is not evidence about execution order. Materializing the results with `list` waits for them and exposes worker failures to the caller. The `with` block shuts down the executor and waits for its work on exit.

This guided block is independently runnable:

```python
from concurrent.futures import ThreadPoolExecutor
from time import sleep


def wait_for_value(value):
    sleep(0.02)
    return value * 10

with ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(wait_for_value, [1, 2]))
assert results == [10, 20]
```

Each worker waits and then returns its own result. There is no shared counter to synchronize. The check establishes result correctness, not a particular speedup; a later experiment records elapsed time without asserting that one timing must beat another.

Some **native extensions**, compiled modules invoked from Python, also release the GIL during CPU-intensive work that does not require ordinary Python-object access. Python 3.13's `hashlib` documentation gives a concrete boundary: hashing more than 2,047 bytes supplied at once to a constructor or update call releases the GIL during that computation. That is documentation for a specific operation, not a general promise that all hashing workloads or all native libraries scale across cores.

In a GenAI service, a Python loop preparing text, a network wait for a model provider, and computation inside a native numerical library can therefore have different constraints even within one request. Identify which phase dominates before treating “Python is single-threaded” as an explanation for everything.

## 2.2.1.3 Force a lost update without relying on scheduler luck

Consider a completed-document count initially equal to zero. Two workers each read it, add one, and write the result. We want the final count to be two. A **lost update** occurs if both calculate from the same old value and one write replaces the effect of the other.

Trace a valid interleaving before writing code:

```text
Step                         Shared count
A reads 0 into local value         0
B reads 0 into local value         0
A writes local value + 1           1
B writes local value + 1           1
```

Only one Python operation needs to run at any moment for this failure. The defect lies in treating the entire read-compute-write sequence as if no other worker could intervene.

A **barrier** is a synchronization object where a fixed number of participants wait until all have arrived. We will deliberately put a two-participant barrier after the read. Neither worker can write until both have captured the original zero. This creates a controlled counterexample; it is not a suggested implementation of a real counter.

The following guided block is independently runnable:

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

state = {"count": 0}
read_done = Barrier(2, timeout=5)


def increment_after_shared_read(_):
    old = state["count"]
    read_done.wait()
    state["count"] = old + 1

with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(increment_after_shared_read, range(2)))
assert state["count"] == 1
```

`state` is the shared dictionary; `old` is local to one function call. At the barrier, each call already holds its own zero. Once both pass, each stores one. It does not matter which write happens first. The underscore argument accepts the input supplied by `map`; its value is deliberately unused.

The barrier's five-second timeout turns a missing participant into a visible failure, `BrokenBarrierError`, rather than an indefinite barrier wait. It is not a latency guarantee under arbitrary host failures. If the barrier breaks, collecting `map` results propagates that failure instead of pretending the experiment completed.

The GIL is not absent from this experiment. Waiting permits the other worker to execute, and the read and write are separate application operations. We did not prove that a particular `count += 1` loop loses updates on every CPython version or that each source expression maps to a fixed number of bytecodes. Stress loops that appear to work are weaker evidence than a clearly constructed allowed interleaving.

**Try it:** replace the dictionary with a one-element list. Does that remove the lost update?

**Answer:** no. If both calls read the same old element before either writes, both still calculate one. The required guarantee concerns the compound operation, not whether the container is a list or dictionary.

## 2.2.1.4 Protect the invariant with the right application lock

An **invariant** is a condition that must remain true across the program's allowed operations. Here, after workers finish, the count should equal the number of completed increments. A **critical section** is the group of operations that must exclude competing access to preserve that condition.

An application `Lock` provides mutual exclusion: only one participating thread holds that lock at a time. For this counter, acquire the same lock before reading and keep it until after writing. Acquiring separate locks in different workers would not exclude anything relevant.

This is the consequential partial fragment, not yet a standalone program:

```python
# Partial fragment inside an increment function.
with counter_lock:
    old = state["count"]
    state["count"] = old + 1
```

The first worker enters with count zero and leaves with count one. Only then can the next worker enter, read one, and leave with two. The lock's acquire/release boundary makes our intended transaction explicit to participating threads. The `with` statement releases the lock when its body exits, including by an exception; it does not roll back writes already performed inside it.

Do not put the two-party read barrier inside this locked section. The first worker would hold the lock while waiting for a second worker that cannot acquire it. Such a dependency cycle is a **deadlock**; the experiment's barrier timeout might eventually expose it, but the design would still be wrong. The repaired implementation has no need for the barrier at all.

The guarantee also has a boundary. Every operation that needs this counter's consistency must follow the same locking discipline. A thread that ignores the lock can still interfere. This `threading.Lock` does not coordinate separate worker processes, other machines, or a database transaction. A permission check and a subsequent database write need the storage system's appropriate concurrency contract, not an assumption that the interpreter lock makes the pair atomic.

**Atomic** means indivisible with respect to the relevant competing operations. Runtime protection of a built-in container's internal state does not establish atomicity for “check quota, then increment usage.” Even in a free-threaded build with internal container locks, compound business rules need explicit coordination.

Keep the critical section focused on the state transition it protects. Holding a shared application lock across a long remote request can serialize otherwise overlap-capable waiting. The GIL can be released while that application lock remains held; they are different locks with different owners and purposes.

## 2.2.1.5 Construct a measurement that answers a narrow question

Now compare the same amount of work executed sequentially and through two threads. We need two workload functions: one waits, while the other runs a Python arithmetic loop. Give every invocation its own local variables so counter contention does not obscure the execution question.

A partial calculation function starts like this:

```python
# Partial fragment from calculate; not a standalone program.
value = 0
for number in range(iterations):
    value = (value + number) % 1_000_003
```

For four iterations, the values after each step are zero, one, three, and six. The modulus keeps values bounded, and the final value is a correctness marker. The work is intentionally artificial; it represents repeated Python-level arithmetic, not a document-ranking benchmark.

Measure **wall time**, elapsed real time including waits, with `perf_counter`. Also measure **process CPU time**, accumulated user and system CPU time used by this process, with `process_time`. CPU time excludes ordinary sleeping and includes CPU consumption across the process's threads. Native parallel work can accumulate CPU time faster than wall time, but a ratio from one short run is not a reliable core-utilization profiler.

The comparison includes thread-pool creation and shutdown. That is a valid boundary for this small end-to-end experiment, but it differs from a persistent worker pool's steady-state cost. We will assert equal results and report timings. We will not make tests depend on a speedup threshold.

### 2.2.1.5.1 Complete runnable experiment

Save this block as `gil_experiment.py`. It replaces the guided fragments and supplies everything needed by the appendix tests. Run `python3 gil_experiment.py` to print runtime state, counter outcomes, and measurements.

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from time import perf_counter, process_time, sleep
import sys
import sysconfig


def runtime_info():
    return {
        "implementation": sys.implementation.name,
        "version": sys.version.split()[0],
        "free_threaded_build": sysconfig.get_config_var("Py_GIL_DISABLED") == 1,
        "gil_enabled": sys._is_gil_enabled(),
    }


def forced_lost_update():
    state = {"count": 0}
    read_done = Barrier(2, timeout=5)

    def increment(_):
        old = state["count"]
        read_done.wait()
        state["count"] = old + 1

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(increment, range(2)))
    return state["count"]


def locked_count(workers, increments):
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be a positive integer")
    if type(increments) is not int or increments < 0:
        raise ValueError("increments must be a nonnegative integer")
    state = {"count": 0}
    counter_lock = Lock()

    def increment_many(_):
        for _ in range(increments):
            with counter_lock:
                old = state["count"]
                state["count"] = old + 1

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(increment_many, range(workers)))
    return state["count"]


def wait_for_value(value):
    sleep(0.05)
    return value


def calculate(iterations):
    value = 0
    for number in range(iterations):
        value = (value + number) % 1_000_003
    return value


def measure(function, inputs, threaded):
    wall_start = perf_counter()
    cpu_start = process_time()
    if threaded:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(function, inputs))
    else:
        results = [function(item) for item in inputs]
    cpu_elapsed = process_time() - cpu_start
    wall_elapsed = perf_counter() - wall_start
    return results, wall_elapsed, cpu_elapsed


def run_experiment():
    print(runtime_info())
    lost = forced_lost_update()
    protected = locked_count(2, 1000)
    assert lost == 1
    assert protected == 2000
    print("counter:", lost, "locked:", protected)
    workloads = [
        ("waiting", wait_for_value, [1, 2]),
        ("python-loop", calculate, [1_000_000, 1_000_000]),
    ]
    for label, function, inputs in workloads:
        sequential = measure(function, inputs, False)
        threaded = measure(function, inputs, True)
        assert sequential[0] == threaded[0]
        for mode, result in [("sequential", sequential), ("two-threads", threaded)]:
            print(f"{label} {mode}: wall={result[1]:.6f}s cpu={result[2]:.6f}s")


if __name__ == "__main__":
    run_experiment()
```

`locked_count` rejects invalid worker and increment counts explicitly. The exact-int checks intentionally reject booleans, which otherwise behave as integers in Python. The function supports zero increments but still requires at least one worker. Inputs here are trusted experiment settings; this is not a production API that accepts arbitrarily large worker counts.

The executor receives one job per worker for the counter test. Those jobs need not start simultaneously, because the same lock protects each increment regardless of the schedule. Waiting for `map` results means the final count is read only after the submitted work has completed.

`measure` takes the function, its finite input list, and a boolean choosing the execution mode. Its tuple contains the results, elapsed wall seconds, and elapsed process CPU seconds. Each mode invokes the same function twice with the same inputs. A single two-thread run doing twice as much work as a sequential run would answer a different question; that mistake is easy to hide in a benchmark.

Expected deterministic output includes a GIL-enabled runtime report on the stated interpreter and `counter: 1 locked: 2000`. The waiting and calculation lines contain measurements from the current host. Local observations appear in the verification note rather than being presented as universal timing constants.

### 2.2.1.5.2 Read the result without overclaiming

On a GIL-enabled interpreter, two pure-Python calculation workers contend for interpreter execution instead of obtaining two independent Python execution lanes. More threads do not remove that restriction. Timing can still vary because of processor frequency, system load, allocation behavior, caches, and thread-management overhead. The structural constraint is stronger evidence than whether one short run happens to be a few percent faster.

Waiting can overlap because a suspended thread is not using its turn to run Python. Two controlled waits commonly take less wall time through two workers than sequentially, while consuming little process CPU time. This observation does not predict the speedup of a real endpoint with rate limits, retries, database locks, or a saturated remote service.

One observed run on the stated Linux/CPython 3.13.11 interpreter produced the following values. Each row covers the same two jobs, and the threaded rows include creating and shutting down the pool. This is a reproducible teaching experiment, not a representative service benchmark or a statistical estimate.

| Workload | Execution | Wall seconds | Process CPU seconds |
| --- | --- | --- | --- |
| Two waits | Sequential | 0.100190 | 0.000079 |
| Two waits | Two threads | 0.050797 | 0.001073 |
| Two Python loops | Sequential | 0.166217 | 0.166186 |
| Two Python loops | Two threads | 0.171495 | 0.172277 |

The waits overlapped in this run; the arithmetic did not gain wall-time throughput from two Python threads. The code establishes equal results, while the measurements describe this run only. A rigorous performance study would record hardware and resource limits, repeat trials, control background load, and use a workload representative of the actual service.

**Try it:** suppose a request has 80 milliseconds of Python calculation followed by 20 milliseconds waiting. Could perfectly overlapping only the waiting phase halve one request's latency?

**Answer:** no. These are illustrative numbers, not measurements. Even eliminating the entire 20-millisecond wait leaves 80 milliseconds of calculation; it cannot reach 50 milliseconds. Concurrency can change throughput across requests while leaving much of each request's own critical path intact. Measure both quantities rather than substituting one for the other.

A timeout on retrieving a worker result would also not forcibly terminate arbitrary running thread code. This experiment's barrier timeout handles its specific coordination wait; it is not a general cancellation mechanism. Production time budgets require cooperation from the actual operation and its surrounding design.

## 2.2.1.6 Treat free-threading as a different tested configuration

“CPython has a GIL” is incomplete without a build and version qualifier. CPython 3.13 introduced an experimental optional free-threaded build. PEP 779 established officially supported, still optional free-threaded status for Python 3.14. Neither statement means that every Python 3.13 or 3.14 executable runs without a GIL.

The complete script reports two distinct facts. `Py_GIL_DISABLED == 1` identifies a build supporting free-threading. `sys._is_gil_enabled()` reports whether the GIL is currently enabled in the running process. The latter is a CPython-specific, underscored API available in the target version; this experiment is not a portable runtime probe for every Python implementation.

A free-threaded build can run with the GIL enabled. Importing an extension that does not declare free-threading support may also enable it. Inspect runtime state after representative application imports, and verify package support against the exact interpreter and extension builds being deployed. A successful installation is not proof of GIL-free execution or safe concurrent use.

Free-threaded CPython changes internal coordination, including reference-count handling and protection inside built-in containers. It does not remove the need to synchronize compound application operations. The forced lost-update experiment is designed around two stale snapshots; removing the GIL does not make either snapshot fresh. The repaired counter's contract comes from its shared application lock.

| Question | GIL-enabled interpreter | Free-threaded interpreter with GIL disabled |
| --- | --- | --- |
| Can separate threads run Python work on separate cores? | Constrained by one interpreter's GIL | Possible, subject to workload and resources |
| Is read-check-write application logic automatically safe? | No | No |
| Do all native packages necessarily support the configuration? | Verify the package and target | Verify explicit free-threaded support too |
| Is a speedup guaranteed by adding workers? | No | No |

There are still serial sections, shared-data contention, memory costs, and library-specific execution limits. Some native libraries manage their own worker pools; adding Python workers can multiply runnable native workers and worsen contention. Inspect the particular library's controls before using thread count as a performance knob. No numerical-library behavior is benchmarked by this page.

If a free-threaded executable is available, run the script and focused tests with that executable, record its state after imports, and compare repeated runs under equivalent conditions. The local verification below covers only the available GIL-enabled build; the free-threaded discussion is supported by documentation, not a fabricated second measurement.

## 2.2.1.7 Apply the mechanism to a backend failure report

A useful investigation begins by separating time spent executing Python, waiting, and computing in native code. If the dominant phase is a Python loop in this GIL-enabled interpreter, increasing a thread pool may increase queued work without increasing that phase's parallel execution. Separate processes can provide independent interpreters, at the cost of separate state and communication; the detailed choice belongs to 2.2.3.

If waiting dominates, a bounded number of threads may overlap independent blocking operations. Bounded means there is an explicit limit on active workers or outstanding work. The right limit depends on memory, connections, and downstream capacity, not merely the availability of additional threads. Nothing about releasing the GIL grants permission to exceed a provider's request limit.

If a shared-state defect appears, inspect the invariant and every accessor before changing the execution model. A cache's “missing, compute, then insert” sequence or a tenant's “under quota, then charge” sequence can require coordination even when individual dictionary operations do not corrupt the dictionary. This is a correctness question first; more cores do not repair stale decisions.

**Independent exercise:** two request threads check that one local slot remains, both begin expensive remote work, and both decrement the slot afterward. A teammate says the GIL makes the check safe. What should change, and what remains outside a local lock's guarantee?

**Solution:** reserve the slot under a shared lock before starting the remote work, so the check and reservation form one critical section. Release the application lock before the long wait; restore capacity through an explicit completion/failure policy. A local lock still cannot coordinate separate service processes or undo an external effect after a timeout. The storage or distributed coordination design must supply any wider guarantee.

The GIL constrains one kind of execution; your locks and external systems preserve the invariants your application needs. Once those responsibilities are separated, concurrency choices become questions you can investigate rather than slogans you must memorize.

## 2.2.1.8 Appendix: focused correctness checks

Save this as `test_gil_experiment.py` beside the complete script and run `python3 -m unittest -v test_gil_experiment.py`. These tests check results and explicit boundaries, not performance ratios. The lost-update test is an intentionally forced schedule; the locked test validates its stated invariant under several workloads without claiming exhaustive schedule exploration.

```python
import unittest

from gil_experiment import (
    calculate, forced_lost_update, locked_count, measure,
    runtime_info, wait_for_value,
)


class GILExperimentTests(unittest.TestCase):
    def test_runtime_probe_has_boolean_state(self):
        info = runtime_info()
        self.assertEqual(info["implementation"], "cpython")
        self.assertIs(type(info["free_threaded_build"]), bool)
        self.assertIs(type(info["gil_enabled"]), bool)

    def test_forced_schedule_loses_one_update(self):
        self.assertEqual(forced_lost_update(), 1)

    def test_lock_preserves_total(self):
        for workers, increments in [(1, 0), (1, 1), (2, 1000), (4, 250)]:
            with self.subTest(workers=workers, increments=increments):
                self.assertEqual(locked_count(workers, increments), workers * increments)

    def test_invalid_counter_settings(self):
        for workers, increments in [(0, 1), (-1, 1), (True, 1), (1, -1), (1, True), (1, 1.5)]:
            with self.subTest(workers=workers, increments=increments):
                with self.assertRaises(ValueError):
                    locked_count(workers, increments)

    def test_calculation_known_values(self):
        self.assertEqual(calculate(0), 0)
        self.assertEqual(calculate(4), 6)

    def test_execution_modes_preserve_results(self):
        sequential = measure(calculate, [0, 4, 10], False)
        threaded = measure(calculate, [0, 4, 10], True)
        self.assertEqual(sequential[0], [0, 6, 45])
        self.assertEqual(threaded[0], sequential[0])
        for result in [sequential, threaded]:
            self.assertGreaterEqual(result[1], 0)
            self.assertGreaterEqual(result[2], 0)

    def test_waiting_results(self):
        result, _, _ = measure(wait_for_value, [1, 2], True)
        self.assertEqual(result, [1, 2])


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13 C API: Thread State and the Global Interpreter Lock](https://docs.python.org/3.13/c-api/init.html#thread-state-and-the-global-interpreter-lock). Supports conventional interpreter coordination, reference-count motivation, thread switching, and release around blocking I/O. These are CPython mechanisms, not universal Python-language guarantees.
- Python Software Foundation, [Python 3.13: threading](https://docs.python.org/3.13/library/threading.html). Supports GIL-related execution limits, shared-memory threads, Lock, Barrier, broken-barrier failures, and context-manager synchronization.
- Python Software Foundation, [Python 3.13: concurrent.futures](https://docs.python.org/3.13/library/concurrent.futures.html). Supports thread-pool result ordering, exception propagation, shutdown behavior, and the distinction between a wait timeout and cancellation of running work.
- Python Software Foundation, [Python 3.13: time](https://docs.python.org/3.13/library/time.html) and [sys runtime state](https://docs.python.org/3.13/library/sys.html#sys._is_gil_enabled). Support sleeping, wall/process CPU clocks, GIL state inspection, and the documented limits of switch-interval tuning.
- Python Software Foundation, [Python 3.13: hashlib](https://docs.python.org/3.13/library/hashlib.html). Supports the specific release threshold of more than 2,047 bytes supplied at once. No hash scaling measurement is claimed.
- Python Software Foundation, [Python 3.13 experimental free-threading HOWTO](https://docs.python.org/3.13/howto/free-threading-python.html) and [Python 3.14 free-threading HOWTO](https://docs.python.org/3.14/howto/free-threading-python.html). Support build/runtime distinctions, extension-triggered GIL enabling, container-lock limitations, and synchronization guidance for those versions.
- Sam Gross, [PEP 703: Making the Global Interpreter Lock Optional in CPython](https://peps.python.org/pep-0703/), Python 3.13 design; Thomas Wouters, Matt Page, and Sam Gross, [PEP 779: Criteria for supported status for free-threaded Python](https://peps.python.org/pep-0779/), Python 3.14. Support the internal-design changes and the distinction between experimental, supported optional, and default status.

Verification: both independent guided examples, the complete experiment, and all seven focused tests passed on Linux with GIL-enabled CPython 3.13.11. The runtime probe reported a conventional build and an enabled GIL. The single-run measurements above were recorded from that execution; no timing threshold was used as a correctness test. All ten primary-source URLs returned HTTP 200, and linked fragments exist. Numbering, relative links and anchors, ASCII diagram widths, whitespace, README linkage, unchanged study checkboxes, and preservation of earlier lessons were checked. Remaining execution gap: no free-threaded interpreter was tested. Free-threaded, native-extension release, and later-version claims were checked against the cited primary documentation, not measured locally; no production scaling or latency result is claimed.

Verified on: 2026-12-10
