<a id="topic-2-2-2"></a>

# 2.2.2 Memory management and garbage collection

A document worker finishes a batch and runs `del documents`. Its memory graph still climbs. Adding `gc.collect()` after every batch makes it slower without fixing the growth. Another worker releases its documents correctly, yet the operating system's memory display does not immediately fall. These can be different problems, and neither is explained by saying that Python “has garbage collection.”

We need to ask three questions in order: who can still reach the objects, what prevents unreachable objects from being reclaimed, and what happens to their storage afterward? Following one document through those boundaries gives us a practical way to investigate memory growth.

**Scope:** [2.2.2 Memory management and garbage collection](README.md#topic-2-2-2): ownership and reachability, conventional CPython reference counting, reference cycles, the cyclic collector, weak references, finalization, allocator retention, shallow size measurements, and a reproducible `tracemalloc` investigation. This page does not implement a collector or diagnose a particular production incident. Backend and GenAI scenarios are hypothetical.

**Prerequisites:** names and aliases from [2.1.1](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), explicit resource ownership from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14), and the CPython runtime boundary from [2.2.1](QA-2.2.1-gil.md#topic-2-2-1). Weak-reference support for slotted classes was introduced in [2.1.13](QA-2.1.13-dataclasses-and-slots.md#topic-2-1-13); the ordinary classes here support weak references without extra slot configuration.

**Setup:** a fresh, ordinary GIL-enabled CPython 3.13 process; local verification uses CPython 3.13.11 on Linux. Standard library only. Run guided Python blocks independently. Save the complete experiment and appendix tests as the named files. Do not run these process-wide collector/tracing experiments inside a live service, concurrent test suite, or debugger that retains inspected objects. Assume no custom garbage-collector callbacks, no `DEBUG_SAVEALL`, and no tracing session already in progress. Immediate disposal observations concern ordinary instances on this stated interpreter, not all Python implementations or free-threaded builds.

## 2.2.2.1 Delete an owner, not an object by decree

A **strong reference** keeps an object alive through a name, container entry, attribute, or another owning relationship. A **reachable** object can be followed from a live part of the program, such as an executing frame or module state. The reader's object graph from 2.1.1 now becomes a lifetime graph: retaining one owner can retain everything it reaches.

Start with a single document and two names:

```text
request_document --+
                   +--> Document --> payload
cache_entry -------+
```

Removing `request_document` leaves the cache path intact. `del` applied to a name removes that binding; it does not search the process and destroy an object that other owners still need. Removing a container entry similarly removes that entry's reference, not every alias elsewhere.

We can observe lifetime without introducing another owner. A **weak reference** can point to an object without keeping it alive by itself. Calling the weak-reference object returns the referent while it remains available through that reference, or None after that weak reference has been cleared. A weak reference is an observation mechanism, not a request to collect the referent.

This guided example is independently runnable:

```python
import gc
import weakref


class Document:
    def __init__(self):
        self.payload = bytearray(256)

request_document = Document()
cache_entry = request_document
observed = weakref.ref(request_document)
del request_document
gc.collect()
assert observed() is cache_entry

del cache_entry
assert observed() is None
```

`bytearray(256)` creates a mutable buffer of 256 zero-valued bytes. The Document owns it through its payload attribute. After the first deletion, `cache_entry` still owns the Document; collection cannot discard a live object just because we would prefer a smaller footprint. After the second deletion, this ordinary acyclic instance is disposed of promptly on the specified CPython build. Its weak observer becomes empty.

That last immediate assertion is an intentional implementation-specific observation. The Python language does not guarantee that all unreachable objects are finalized immediately, or that every implementation uses reference counting. For external resources, a portable correctness argument must use an explicit lifetime contract rather than that prompt disposal behavior.

**Try it:** put the Document in a list before deleting both names. What must happen before the observer can become empty?

**Answer:** the list must release its entry or itself become unreachable. An owner can be a container, not just a variable with a recognizable document name.

## 2.2.2.2 Understand what reference counting does and misses

Conventional CPython tracks references to ordinary objects. Adding an owning reference contributes to the object's reference count; removing one reduces it. When an ordinary object's count reaches zero, disposal can release the objects it owns, causing further reference-count reductions. This makes many acyclic lifetimes end promptly without waiting for a cyclic-collection pass.

Do not turn that explanation into a promise that `sys.getrefcount(x)` equals the number of variable names you can see. Passing an object to the inspection function itself adds a temporary reference, containers and frames can own it, and some objects are **immortal**: retained by the runtime with special reference-count behavior. Exact reference counts are a poor interface for application ownership decisions.

Now let a document refer to itself:

```text
live name --> Node -- next --+
                ^           |
                +-----------+

After deleting the live name:

              Node -- next --+
                ^            |
                +------------+
```

The second graph has no application owner, yet its internal edge keeps its reference count above zero. This is a **reference cycle**. A cycle is not automatically a leak: it requires an additional reclamation mechanism when the cycle becomes unreachable. A reachable cycle must remain alive, just like any other reachable object.

The following guided experiment disables automatic cyclic collection only long enough to make the intermediate state visible. `gc.disable()` does not disable reference counting or prohibit an explicit `gc.collect()` call.

```python
import gc
import weakref


class Node:
    pass

was_enabled = gc.isenabled()
gc.disable()
try:
    node = Node()
    node.next = node
    observed = weakref.ref(node)
    del node
    assert observed() is not None
    gc.collect()
    assert observed() is None
finally:
    if was_enabled:
        gc.enable()
```

The self-reference keeps this ordinary Node alive before collection. A full explicit collection then finds that its cycle has no outside owner, allowing disposal. The test does not assert that `gc.collect()` returns exactly one: a collection can encounter unrelated objects too. Its return value counts collected and uncollectable objects, not bytes returned to the operating system.

We preserve the incoming automatic-collection state. If collection was disabled before entry, the experiment leaves it disabled. That restoration discipline matters whenever a diagnostic changes process-wide behavior, even though the setup deliberately asks for a fresh process.

## 2.2.2.3 Reason about a cyclic collection without pretending it collects everything

The **cyclic garbage collector** supplements reference counting. It tracks objects that can participate in reference cycles and uses information about their references to distinguish still-needed objects from unreachable groups. Not every object is tracked; checking `gc.is_tracked` is a collector-inspection operation, not an application test for whether something uses memory or can be leaked.

Here is the underlying reachability argument, rather than a line-by-line implementation of CPython's collector. Suppose A refers to B and B refers to A. Each has one internal incoming reference. If all owning references to that group come from within the group, no live outside owner needs either object. If an active request still refers to A, then A and everything reachable from it must survive. Identifying the whole isolated group avoids the reference-counting impasse where neither object's count reaches zero first.

The tested conventional CPython 3.13 collector organizes tracked objects into generations numbered zero, one, and two. Newly tracked objects enter the youngest generation; survivors can move to older generations. The design favors examining younger objects more frequently because many objects die young, while older objects can remain between less frequent examinations. These are collector generations, not a statement that an old object cannot be modified.

Collection scheduling uses allocation/deallocation activity and thresholds rather than a promise to collect every fixed number of seconds. Inspect `gc.get_threshold`, `gc.get_count`, and `gc.get_stats` for the current process instead of assuming remembered defaults. Their meanings and scheduling details are version-dependent; do not transfer this 3.13 explanation unchanged to later releases or another build. The complete experiment reports the actual thresholds it observes without changing them.

A full `gc.collect()` can be useful in a controlled experiment after removing known owners. It is a poor first response to every rising memory graph. If a global history still holds every request, no collection policy should reclaim those requests. More frequent collection adds work without changing that ownership graph.

Debugging can itself change the result. `gc.get_referrers` returns objects that refer to a target and can expose partially constructed objects; retain or mutate those results carelessly and the investigation affects lifetimes. A REPL, debugger, exception traceback, or diagnostic list can also keep objects reachable. Prefer a small reproducer in a fresh process before interpreting a complicated service heap.

In particular, `gc.DEBUG_LEAK` includes `DEBUG_SAVEALL`, which saves unreachable objects in `gc.garbage` for inspection instead of freeing them. That mode intentionally retains objects. Also, an empty `gc.garbage` list does not prove that the process has no memory problem: a reachable unbounded cache is not uncollectable garbage.

## 2.2.2.4 Use weak ownership only when disappearance is acceptable

Suppose a worker keeps a registry that lets another component find a document if some active owner still has it. The registry should not extend the document's lifetime. `WeakValueDictionary` fits that contract: it stores values weakly, so a registry entry disappears when its value is reclaimed.

This guided example is independently runnable:

```python
import gc
from weakref import WeakValueDictionary


class Document:
    pass

registry = WeakValueDictionary()
active = Document()
registry["A"] = active
assert registry["A"] is active

del active
gc.collect()
assert "A" not in registry
```

The live `active` binding initially supplies the strong owner. The registry alone cannot keep the Document alive after that owner is removed. Not all object types support weak references; the ordinary custom class here does, while slotted classes need the support described in 2.1.13.

A weak mapping is not a bounded cache with a predictable retention policy. A bounded strong cache deliberately retains some values until eviction. A weak registry retains none by itself and can lose an entry as soon as other owners disappear. Choose based on who is supposed to own the value, not merely the desire to lower memory usage.

When using a weak observer, resolve it once into a local variable before using the result. That local binding provides a strong reference for the ensuing operation. Repeatedly testing a weak reference and resolving it again later is a different access pattern, especially under concurrent lifetime changes. This lesson's experiments are sequential; weak references do not supply thread safety for a larger application protocol.

**Predict the outcome:** insert a newly created Document directly into the weak registry without keeping another strong owner. Is the registry obliged to retain it until the next lookup?

**Answer:** no. A weak entry supplies no such lifetime guarantee. If later use requires the object to remain available, assign a real owner rather than relying on a weak cache hit.

## 2.2.2.5 Separate finalization, resource cleanup, and storage reuse

**Finalization** is a last-stage action associated with an object's disposal. A user-defined `__del__` method participates in finalization; deleting a variable does not directly mean “call this object's finalizer now.” Other owners, cycles, shutdown behavior, and resurrection complicate that reasoning. **Resurrection** means a finalizer stores a new reachable reference to the object being finalized.

The old claim that any cycle containing `__del__` is permanently uncollectable is not a valid rule for modern Python: PEP 442 introduced safe cyclic finalization in Python 3.4. That does not make finalizers a dependable deadline for releasing a socket or committing work. Finalizer exceptions cannot be handled like an ordinary failure returned to the code that originally acquired the resource.

`weakref.finalize` can register a cleanup callback without defining `__del__`, but its callback and arguments must not themselves keep the watched object alive. For example, passing that same object's bound method can retain it through the method's owner. This is a subtle ownership cycle in a cleanup design, not a collector setting to tune away. Weak-reference clearing also has an ordering relative to cyclic finalization; a cleared observer is not a universal proof against later resurrection. Our example classes have no finalizers and never resurrect themselves.

Use `with`, explicit close operations, and a stated owner for file handles, connections, and similar resources, as developed in 2.1.14. Memory reclamation and external-resource correctness have different obligations. Neither normal finalization nor a context manager promises recovery after abrupt process or machine failure.

Once an object is disposed of, its storage may become reusable inside the process without immediately being returned to the operating system. An **allocator** manages storage blocks for allocations. Conventional CPython's small-object allocator groups storage into larger regions called **arenas**. Partly occupied regions, reusable blocks, and underlying system allocator policies can keep memory mapped after particular objects have gone away. The allocator/build configuration matters; do not assume every allocation follows the same small-object path.

**Resident set size**, or **RSS**, measures memory pages currently resident in physical memory for a process. It is not identical to the sum of live Python object payloads, and it includes other parts of the process. Operating-system interfaces can report approximate resident-memory values; record the metric and platform used rather than treating every memory display as interchangeable. A document's empty weak reference can establish its lifetime ended without establishing that RSS must immediately drop by that document's former size.

| Observation | Question it helps answer | What it does not establish |
| --- | --- | --- |
| Weak observer becomes empty | Is this referent still available through the observer? | Were its old pages returned to the OS? |
| Traced allocation totals fall | Did participating traced allocations shrink? | Did all native/GPU memory shrink? |
| RSS remains high | What pages remain resident? | Which Python owner, if any, retained them? |
| `gc.collect()` returns a number | What did this collection report? | How many bytes were released to the OS? |

Those distinctions prevent a correct ownership fix from being rejected solely because a process memory display stays near its earlier high-water level. They also prevent allocator retention from becoming an excuse for ignoring a genuinely growing live-object graph.

## 2.2.2.6 Measure retention one phase at a time

Our next worker stores Documents in a history list. Each Document owns a byte buffer. We will take allocation snapshots before building the history, while it retains the Documents, after collection with the history still intact, and after clearing it.

First distinguish two measurement tools. `sys.getsizeof(document)` reports memory directly attributed to that object; it does not recursively count its payload or every object reachable through it. Adding shallow sizes naively can also double-count shared objects. `tracemalloc` instead records participating memory allocations and their Python allocation locations, enabling comparisons between snapshots taken during an experiment.

`tracemalloc` must be running before the relevant allocations occur. A snapshot reports allocations still traced at that point; allocations created and freed entirely between snapshots are not the same as retained growth. `compare_to` can group differences by source line, showing where retained blocks were allocated. Allocation location does not by itself identify the owner keeping those blocks alive.

Here is a partial fragment, not yet an independent program:

```python
# Partial fragment from profile_retention.
baseline = tracemalloc.take_snapshot()
history = [Document(payload_bytes) for _ in range(count)]
held = tracemalloc.take_snapshot()
gc.collect()
still_held = tracemalloc.take_snapshot()
history.clear()
gc.collect()
released = tracemalloc.take_snapshot()
```

For two Documents with four-byte buffers, history owns two Documents, each owning its own buffer. A collection while history remains reachable cannot discard them. Clearing the list removes those two ownership edges. The snapshots store allocation trace records; they do not copy and own the Document payloads. We also keep a weak observer to the first Document so the experiment checks its lifetime independently of byte totals.

The total traced bytes include overhead from the experiment, snapshots, and other participating allocations. We will report them without expecting an exact payload-only total or requiring the final total to equal the baseline. A byte difference is evidence about the measured interval, not a universal per-object size formula.

### 2.2.2.6.1 Complete runnable experiment

Save as `memory_lifetimes.py` and run `python3 memory_lifetimes.py`. This block supplies the complete experiment; it replaces the partial snapshot fragment. The appendix imports it for focused checks.

```python
import gc
import sys
import tracemalloc
import weakref


class Document:
    def __init__(self, payload_bytes):
        self.payload = bytearray(payload_bytes)


def cycle_lifetime():
    class Node:
        pass

    was_enabled = gc.isenabled()
    gc.disable()
    try:
        node = Node()
        node.next = node
        observed = weakref.ref(node)
        del node
        before = observed() is not None
        gc.collect()
        after = observed() is not None
        return before, after
    finally:
        if was_enabled:
            gc.enable()


def snapshot_bytes(snapshot):
    return sum(stat.size for stat in snapshot.statistics("filename"))


def profile_retention(count=32, payload_bytes=16384):
    if type(count) is not int or count < 1:
        raise ValueError("count must be a positive integer")
    if type(payload_bytes) is not int or payload_bytes < 0:
        raise ValueError("payload_bytes must be a nonnegative integer")
    if tracemalloc.is_tracing():
        raise RuntimeError("run with no existing tracemalloc session")

    tracemalloc.start(5)
    try:
        baseline = tracemalloc.take_snapshot()
        history = [Document(payload_bytes) for _ in range(count)]
        observed = weakref.ref(history[0])
        held = tracemalloc.take_snapshot()
        gc.collect()
        still_held = tracemalloc.take_snapshot()
        alive_after_collection = observed() is not None
        history.clear()
        gc.collect()
        released = tracemalloc.take_snapshot()
        reclaimed_after_clear = observed() is None
        growth = held.compare_to(baseline, "lineno")
        return {
            "baseline": snapshot_bytes(baseline),
            "held": snapshot_bytes(held),
            "held_after_collection": snapshot_bytes(still_held),
            "released": snapshot_bytes(released),
            "alive_after_collection": alive_after_collection,
            "reclaimed_after_clear": reclaimed_after_clear,
            "top_growth": [str(stat) for stat in growth[:3]],
        }
    finally:
        tracemalloc.stop()


def main():
    print("implementation:", sys.implementation.name, sys.version.split()[0])
    print("gc thresholds:", gc.get_threshold())
    print("cycle before/after explicit collection:", cycle_lifetime())
    report = profile_retention()
    assert report["alive_after_collection"]
    assert report["reclaimed_after_clear"]
    for key, value in report.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
```

`Document` stores a bytearray, making the payload allocation real and separately owned. The test settings are intentionally modest; the integer validation does not impose a production memory budget. Asking for a huge count or payload can still exhaust the process, so do not expose this diagnostic as an unrestricted request endpoint.

The tracing check refuses to take over an existing session. Once it starts its own session, the finally block stops it on success or failure. Likewise, `cycle_lifetime` restores the incoming automatic-collection state. Neither function is safe to race against another component changing those process-wide settings; the setup requires a dedicated process.

`observed` never supplies a strong owner between phases. A statement like `inspected = observed()` would retain the Document until that new binding was released, corrupting our intended ownership experiment. The boolean checks discard their temporary referent after the expression.

The expected cycle result is `(True, False)`: present before explicit cyclic collection, absent afterward. For the history experiment, expect `alive_after_collection: True` and `reclaimed_after_clear: True`. Byte totals and allocation locations vary with the interpreter and environment. The measured sample below is recorded only after executing this script.

One execution with the default 32 Documents, each owning a 16,384-byte payload, produced the following traced totals on the stated interpreter. These are observed bytes across the traced allocation domain, not RSS and not an exact formula for Document size.

| Phase | Traced bytes in snapshot |
| --- | ---: |
| Baseline | 56 |
| History retains Documents | 533,568 |
| Explicit collection, history still intact | 534,168 |
| History cleared, followed by collection | 2,336 |

The small increase during the first collection interval includes diagnostic allocations; it is not evidence that the payloads grew. The weak observer remained live while history owned its Document, then became empty after history was cleared. The final total need not return to 56 because the diagnostic machinery itself has live allocations. The largest positive allocation difference pointed to the bytearray construction, which identifies the origin of the retained buffers rather than their retaining owner.

### 2.2.2.6.2 Follow an allocation report back to its owner

If the largest positive difference points to the bytearray creation, we have found where the retained payload storage originated. We still need to explain why it survived. Here the answer is the history list. A production investigation must follow ownership paths through caches, queues, request state, closures, or saved diagnostics instead of rewriting whichever allocation line appears first in the report.

A **closure** can retain values through captured state after the creating function returns; decorators in [2.1.8](QA-2.1.8-decorators-and-closures.md#topic-2-1-8) provided that mechanism. Saved exceptions can retain traceback frames and their local values, as discussed in [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17). These are ordinary reachable-object relationships even if a memory graph makes them look mysterious.

Traced allocations are not the process's entire footprint. Native extensions must participate in tracing for their allocations to appear; device memory on a graphics processing unit, or GPU, is another measurement domain. A process can grow in RSS or GPU usage while this Python snapshot comparison stays nearly flat. Choose evidence that covers the suspected component, rather than interpreting a quiet tracer as proof of no growth anywhere.

**Try it:** leave the history intact, but call `gc.collect()` ten times. Should the documents disappear? What would change if you clear history but also save `history[0]` in a diagnostic variable first?

**Answer:** repeated collection cannot remove the reachable history's Documents. If a diagnostic variable saves the first Document, clearing history releases the other owners but leaves that Document and its payload alive. The collector is not failing; our ownership changed.

## 2.2.2.7 Investigate a worker that grows over time

Begin with an explicit workload boundary: start the worker, warm it up, process a controlled batch, and let in-flight work finish before comparing observations. **Warm-up** means initial activity such as imports or one-time initialization that may legitimately establish long-lived state. Repeating comparable batches helps distinguish startup growth from retention that increases with each batch. A single high value does not establish an unbounded trend.

If retained Python allocation totals grow, compare snapshots and inspect who owns the growing objects. A completed-request history, unbounded cache, or queue whose producers outpace consumers can retain entirely valid reachable objects indefinitely. A cache needs an explicit capacity/eviction policy; a queue needs limits and a policy for slowing or rejecting producers when consumers cannot keep up. A collector cannot infer those product-level retention requirements.

If the object graph appears to shrink but RSS remains high, examine allocator reuse and native components before concluding that Python still owns all former payloads. If only cyclic garbage accumulates, verify collection state and inspect the graph before changing thresholds. Threshold tuning is a performance decision requiring representative measurements of collection cost, memory use, and workload behavior. This lesson provides no service-wide tuning recommendation.

Ownership also has a security consequence: saved request bodies, exception diagnostics, and caches can extend the lifetime of sensitive data. Removing an owner is not a secure memory-erasure guarantee; buffers can be copied and freed storage can be reused. Limit retention deliberately rather than relying on garbage collection as a data-deletion protocol.

Free-threaded builds and other Python implementations need their own verification. Reference-count behavior, immortalization, collection scheduling, and allocator choices can differ. The experiments here establish behavior only for the stated conventional build; the version-qualified discussion in 2.2.1 explains why runtime configuration is part of the evidence.

**Independent exercise:** after every batch, a service appends each failed request's exception to a global list. Each request processed a large document. Explicit collection does not stop the growth. Explain a likely ownership path and propose a bounded diagnostic design without discarding information needed to investigate failures.

**Solution:** the global list owns exception objects, which can own tracebacks, whose frames can retain document locals. Keep a deliberately bounded diagnostic representation containing the needed error category, operation identifier, and approved summary, with controlled retention of full tracebacks when required. Inspect actual owners to confirm the hypothesis. Reducing collector thresholds cannot reclaim objects still owned by that global list.

Memory investigation becomes clearer when every measurement is tied to a lifetime question. Find the owner first, distinguish unreachable cycles from reachable data, and then ask what the allocator did with the storage that became reusable.

## 2.2.2.8 Appendix: focused lifetime and diagnostic checks

Save as `test_memory_lifetimes.py` beside the complete script, then run `python3 -m unittest -v test_memory_lifetimes.py`. The tests check lifecycle boundaries and restoration of diagnostic state. They do not assert exact byte totals, RSS reductions, or collector return counts.

```python
import gc
import tracemalloc
import unittest

from memory_lifetimes import cycle_lifetime, profile_retention


class MemoryLifetimeTests(unittest.TestCase):
    def test_unreachable_cycle_is_reclaimed(self):
        self.assertEqual(cycle_lifetime(), (True, False))

    def test_enabled_collector_state_is_restored(self):
        original = gc.isenabled()
        gc.enable()
        try:
            cycle_lifetime()
            self.assertTrue(gc.isenabled())
        finally:
            if not original:
                gc.disable()

    def test_disabled_collector_state_is_preserved(self):
        original = gc.isenabled()
        gc.disable()
        try:
            cycle_lifetime()
            self.assertFalse(gc.isenabled())
        finally:
            if original:
                gc.enable()

    def test_live_history_survives_collection(self):
        report = profile_retention(8, 4096)
        self.assertTrue(report["alive_after_collection"])
        self.assertTrue(report["reclaimed_after_clear"])
        self.assertIsInstance(report["top_growth"], list)
        self.assertFalse(tracemalloc.is_tracing())

    def test_zero_length_payload_still_has_an_owner(self):
        report = profile_retention(1, 0)
        self.assertTrue(report["alive_after_collection"])
        self.assertTrue(report["reclaimed_after_clear"])

    def test_invalid_settings_leave_tracing_off(self):
        for count, size in [(0, 1), (-1, 1), (True, 1), (1, -1), (1, True), (1, 1.5)]:
            with self.subTest(count=count, size=size):
                with self.assertRaises(ValueError):
                    profile_retention(count, size)
        self.assertFalse(tracemalloc.is_tracing())

    def test_existing_tracing_session_is_not_taken_over(self):
        tracemalloc.start()
        try:
            with self.assertRaisesRegex(RuntimeError, "existing tracemalloc"):
                profile_retention(1, 1)
            self.assertTrue(tracemalloc.is_tracing())
        finally:
            tracemalloc.stop()


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Software Foundation, [Python 3.13 Data model: Objects, values and types](https://docs.python.org/3.13/reference/datamodel.html#objects-values-and-types) and [object.__del__](https://docs.python.org/3.13/reference/datamodel.html#object.__del__). Support reachability, implementation-specific reclamation, deletion versus finalization, resurrection, and finalizer limitations.
- Python Software Foundation, [Garbage Collector interface at CPython v3.13.11](https://raw.githubusercontent.com/python/cpython/v3.13.11/Doc/library/gc.rst). Supports the tested version's generational behavior, explicit/automatic collection, return values, inspection tools, and debug retention modes. Collector policies must be checked again for a different version or build.
- Python Software Foundation, [Python 3.13: weakref](https://docs.python.org/3.13/library/weakref.html). Supports weak observation, weak mappings, type support, safe referent access, and finalizer callback ownership constraints.
- Python Software Foundation, [Python 3.13: tracemalloc](https://docs.python.org/3.13/library/tracemalloc.html). Supports allocation snapshots, comparisons, tracing lifecycle, overhead, and tracing-domain limits. The history and payload sizes are illustrative experiment settings.
- Python Software Foundation, [Python 3.13 C API: Memory Management](https://docs.python.org/3.13/c-api/memory.html). Supports allocator layers, storage reuse, and conventional small-object arenas; allocator configuration affects the applicable implementation details.
- Python Software Foundation, [Python 3.13: sys.getrefcount](https://docs.python.org/3.13/library/sys.html#sys.getrefcount) and [sys.getsizeof](https://docs.python.org/3.13/library/sys.html#sys.getsizeof). Support temporary-reference and immortal-object caveats, shallow size accounting, and implementation-specific extension reporting.
- Antoine Pitrou, [PEP 442: Safe object finalization](https://peps.python.org/pep-0442/), Python 3.4. Supports modern cyclic finalization and the correction to the historical blanket claim about cycles containing finalizers.
- Python Software Foundation, [Python 3.13 experimental free-threading HOWTO: Immortalization](https://docs.python.org/3.13/howto/free-threading-python.html#immortalization). Supports the need to distinguish conventional and free-threaded object-lifetime behavior; no free-threaded execution result is claimed here.

- Linux kernel documentation, [The /proc Filesystem](https://docs.kernel.org/filesystems/proc.html). Supports Linux resident-memory accounting and its approximation caveats; the experiment does not measure RSS.

Verification: all three independent guided examples, the complete allocation/lifetime experiment, and all seven focused tests passed on Linux with conventional GIL-enabled CPython 3.13.11. The single-run traced byte totals above and runtime thresholds were recorded from that execution. Tests cover reachable retention, cycle reclamation, zero-length payload ownership, invalid settings, collector-state restoration, and refusing to take over an existing tracing session. All 11 primary-source URLs returned HTTP 200; linked fragments, local links, numbering, ASCII diagram widths, whitespace, and README linkage for all 53 QA files were checked. Study checkboxes and earlier lessons are unchanged. Remaining execution gaps: free-threaded builds, other Python implementations, native/GPU allocation behavior, and RSS changes were not measured. Those boundaries are described from documentation rather than claimed as local experimental results.

Verified on: 2026-12-10
