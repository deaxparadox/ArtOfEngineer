<a id="topic-6-3-8"></a>
# 6.3.8 Worker memory growth

A Guide import worker starts near 300 MiB and grows after every manual it processes. Small imports eventually begin killing the worker too. MiB means 1,048,576 bytes. First decide whether memory grows with simultaneous work or with completed work that the worker should already have released.

## 6.3.8.1 Use the shape of the growth to select a measurement

Measure process **resident set size** (RSS), the process's pages currently resident in physical memory, separately from the container's total usage and limit. RSS can include shared pages, so summing worker RSS can count the same memory more than once. On one isolated worker, repeat a representative document and record memory before work, during the peak, and after it becomes idle. Watch queued payloads and concurrent work as well. A peak that tracks pages being rendered together suggests a problem with peak allocation. Growth after similar completed jobs suggests retained objects, a cache, or a native resource whose lifetime needs inspection.

Start Python's `tracemalloc` before the experiment and compare snapshots at equivalent idle points. It measures traced allocation blocks. In this fixture the growing lines allocate complete extracted page lists, which a diagnostic history retains indefinitely. Follow the reference from those lists to their owner. Memory that grows in RSS while traced allocations stay flat can instead come from native buffers, mapped files, or memory that an allocator is retaining. [2.2.2](QA-2.2.2-memory-management-and-garbage-collection.md#topic-2-2-2) provides a runnable retention experiment.

## 6.3.8.2 Reduce memory exposure while preserving the import

Temporarily lower concurrency and recover or retry incomplete work only through its durable import state. Replace the unbounded diagnostic history with a bounded summary and release page resources when each page finishes. Re-run repeated documents and a single large document. Verify that idle retained memory stabilizes and peak container use stays under the configured budget, with comparable outputs and durations. An automatic restart may contain impact while the worker is repaired. Record whether the growth recurs after restarting.

## 6.3.8.3 Try it with a flat idle baseline

The worker returns to approximately 300 MiB after every run, but dies on a single large scanned manual. Where would you look first?

**Worked answer.** Measure the peak at each rendering and extraction stage and check whether the worker holds multiple page images simultaneously. A bounded page pipeline or lower per-document parallelism addresses that risk more directly than changing the garbage-collection schedule.

## Sources

- Python 3.13. Starting allocation tracing and comparing snapshots. [tracemalloc](https://docs.python.org/3.13/library/tracemalloc.html)
- Linux kernel documentation. RSS and anonymous, file-backed, and shared resident memory. [The /proc Filesystem](https://www.kernel.org/doc/html/latest/filesystems/proc.html)

Verified on: 2026-12-28
