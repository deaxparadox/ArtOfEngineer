# 1.2 No Garbage Collector, and What That Buys and Costs

The ingest service from [section 1.1](QA-1.1-the-three-goals-safety-speed-concurrency.md) survived its 3 a.m. crash, and the team has moved on to a new problem. Routing a batch means looking up where its host currently lives, and that lookup is slow enough that someone adds a cache: the two million most recently used hosts, kept in memory in a map from host name to backend.

The dashboard looks wonderful at first. Average response time is 3 milliseconds. Then a customer complains that some uploads hang for most of a second, and a closer look at the graph shows why the average hid it. Once every few minutes, response time jumps for a moment and comes back down. Nothing is wrong with the database. Nothing is wrong with the network. The service is simply busy, for a short while, doing something that is not serving requests.

This section asks what that something is, why it grows with the size of the cache, and what it would mean to build a service where it does not exist. The answer is the second pillar of Rust's design, the absence of a garbage collector. As in section 1.1, the service is a hypothetical engineering scenario, and the measurements are real, taken with the programs shown.

## 1.2.1 Why an average can hide a stall

Start with the word that made the dashboard misleading. **Latency** is how long one request takes from arrival to answer. An average of 3 milliseconds sounds fine, but a handful of 800-millisecond requests barely move an average over thousands of fast ones. Engineers therefore look at percentiles. The **p99** latency is the value that 99% of requests beat; put differently, it is the speed of the slowest one request in a hundred. When the p99 is far worse than the average, the system has a **tail**, a small fraction of requests that wait for something the others do not. A customer uploads many batches, so a one-in-a-hundred stall is something they hit every day.

Tails have many causes: a lock held too long, a slow disk, a retry. One of them is built into languages with a garbage collector, and it is worth understanding mechanically, because the mechanism explains both the stall and Rust's alternative.

## 1.2.2 What a garbage collector actually does

A running program creates objects: the strings, dictionaries and cache entries of our service. Some of them are still needed, and some have been abandoned, with no variable anywhere able to reach them. The abandoned ones are **garbage**, and their memory should be given back. A **garbage collector** is the part of the runtime that finds garbage automatically, so the programmer never has to say "free this."

How does it tell the difference? The classic method, called **tracing**, starts from the **roots**, the places a running program can always reach directly, such as local variables and global variables. It follows every reference from the roots to the objects they point at, then every reference from those objects, and so on, marking everything it visits as live. Anything left unmarked is garbage and can be reclaimed.

```text
 roots          live objects (marked)       garbage
 -----          ---------------------       -------
 [cache] ----> [entry 1] ----> [host "a"]    [old entry]
          \                                       |
           \--> [entry 2] ----> [host "b"]        v
                                              [old host]

 trace: start at roots, follow arrows, mark what you reach.
 sweep: free everything that was not marked.
```

Look at what the cost depends on. The tracer must walk every live object, whether or not anything has changed, because an unmarked object might be the one thing that is garbage. The work therefore grows with the amount of **live** data, not with the amount of garbage. A service with a cache of two million entries has two million entries' worth of marking to do on every collection, even if only a few hundred entries have been abandoned since the last one.

There is a second consequence, which explains the word "stall." While the collector is walking the object graph, the program must not rearrange it, or the collector could miss an object that moved or follow a pointer that no longer exists. The simple solution is to stop the program during collection, a **stop-the-world** pause. Modern collectors work hard to avoid long pauses by doing most of the walking concurrently with the program, and the Go team's collector guide says the Go collector is not fully stop-the-world and does most of its work concurrently, mainly to reduce latency. That reduces pauses, and it does not remove the underlying dependence: the collector still spends CPU time proportional to the live heap, and the program has to coordinate with it.

CPython, the standard Python implementation, is a hybrid, and it is useful to separate its two mechanisms. Most objects are freed the moment their reference count reaches zero, at a predictable point, which is close in spirit to what Rust does. But a count cannot free two objects that point at each other, so CPython adds a separate cycle collector that periodically examines container objects. [The memory management page](../sde/QA-2.2.2-memory-management-and-garbage-collection.md) develops both; for our purposes, the cycle collector is the part with a cost that grows with the live heap.

## 1.2.3 Measuring the cost that grows with the live heap

Claims about cost deserve a measurement, and Python makes one easy. The `gc` module can force a full collection, and `time.perf_counter()` measures how long it takes. The program below builds a live heap of N small dictionaries, standing in for cache entries, then times one full collection while all of them are still alive:

```python
import gc, time

def build(n):
    return [{"id": i, "host": f"host-{i}"} for i in range(n)]

for n in (250_000, 500_000, 1_000_000, 2_000_000):
    live = build(n)
    t = time.perf_counter()
    gc.collect()
    ms = (time.perf_counter() - t) * 1000
    print(f"{n:>9,} live dicts: full collection took {ms:7.1f} ms")
    del live
```

The loop grows the live heap in four steps. `build` returns a list of `n` dictionaries, each holding an id and a host string. `gc.collect()` runs a full collection and `time.perf_counter()` brackets it. Nothing in `live` is garbage, so the collection finds nothing to free, and every millisecond it takes is pure scanning. I ran it three times on CPython 3.12.3 on an AMD Ryzen 5 5500U laptop, and the results varied by a few milliseconds from run to run:

| Live dicts | Full collection, three runs (ms) |
|---:|---|
| 250,000 | 5.5, 10.0, 7.9 |
| 500,000 | 12.9, 18.2, 12.9 |
| 1,000,000 | 19.2, 28.3, 20.6 |
| 2,000,000 | 45.8, 52.5, 41.3 |

The pattern is the point. Doubling the live data roughly doubles the time, even though the amount of garbage is zero. CPython runs a full collection only occasionally, so a request does not pay this price every time, which is exactly why it shows up as a rare tail and not a steady slowdown. This is also a small-scale picture: forty-odd milliseconds on a laptop becomes a larger number for a heap of tens of gigabytes, and the one-off collection can land on whichever request happens to be running. The experiment establishes the scaling of one collector, CPython's, on one machine. It does not say that every collector pauses this long, and it does not compare languages.

## 1.2.4 A documented case: the cache the collector kept scanning

The shape we just measured, a pause that tracks the live heap, is what Discord reported in a 2020 engineering post about its "Read States" service, which keeps track of which channels and messages each user has read. The service sat on the hot path of every connection, message send and message read, and kept a large in-memory least-recently-used (LRU) cache, a structure that keeps the most recently used entries and discards the oldest. It was written in Go, and the post says they were running Go 1.9.2 and had also tried 1.8 and 1.10 without improvement.

Their graphs showed latency and CPU spikes roughly every two minutes. The team suspected the garbage collector, but they had written the service carefully, with few allocations, so there was not much garbage. Digging into the Go source, they learned that Go forces a collection at least every two minutes regardless of how much the heap has grown. Tuning the collector's trigger did nothing, because the service was not allocating fast enough for the trigger to matter. What made the spikes large was not a mass of freeable memory. It was that the collector had to scan the entire LRU cache to confirm that what remained was still referenced. The workaround they found matched the mechanism: shrink the cache so there is less to scan, and partition it into many smaller caches. That had its own price: a smaller cache is less likely to hold a given user's entry, so more requests fell through to a database load and the 99th-percentile latency got worse. After load testing various capacities they settled on a compromise they described as satisfying enough. Eventually they rewrote the service in Rust, where, the post says, an entry evicted from the cache is freed immediately and does not wait around for a collector, and there is no run-time process to decide whether it should be freed.

Two cautions keep this honest. It is a single company's account of a single service from 2020, and Go's collector has changed since then, so it supports the mechanism, a pause that scales with live data, and says nothing regarding the present performance of Go. And it describes a service chosen because it was extreme: a huge cache on a latency-sensitive path. Most services never see this problem.

## 1.2.5 What Rust does instead

Section 1.1 showed the mechanism: every value has one owner, and when the owner goes out of scope the value is freed, at a place you can read in the source. The `Drop` trace there showed the order. What this section adds is the cost model. Freeing work is done at the point of release, and it depends on how much is being released, since nothing has to rediscover which data is still alive.

Here is the Rust counterpart of our experiment. It builds the same kind of live heap, two million `String` values standing in for cache entries, plus a small batch of a thousand, then times freeing each:

```rust
use std::time::Instant;

fn main() {
    for n in [250_000usize, 500_000, 1_000_000, 2_000_000] {
        let live: Vec<String> = (0..n).map(|i| format!("host-{i}")).collect();
        let batch: Vec<String> = (0..1000).map(|i| format!("batch-{i}")).collect();

        let t = Instant::now();
        drop(batch);
        let small = t.elapsed();

        let t = Instant::now();
        drop(live);
        let big = t.elapsed();

        println!(
            "{n:>9} live strings: free 1,000 = {:>6.3} ms, free all = {:>7.1} ms",
            small.as_secs_f64() * 1000.0,
            big.as_secs_f64() * 1000.0
        );
    }
}
```

`drop(x)` ends the life of `x` right there and frees its memory, the explicit form of what happens automatically at the end of a scope. The program times two releases per round: the small batch while the large live heap is still alive, then the live heap itself. Compiled with `rustc -O` (optimizations on) and run three times on the same laptop, the small batch always took 0.008 or 0.009 ms. Freeing everything took:

| Live strings | Free all, three runs (ms) |
|---:|---|
| 250,000 | 2.9, 2.9, 3.7 |
| 500,000 | 6.9, 5.9, 5.4 |
| 1,000,000 | 13.5, 18.2, 12.4 |
| 2,000,000 | 29.5, 28.0, 22.8 |

Read the two columns against the Python table. In Rust, retiring a thousand entries costs the same eight microseconds whether the live heap holds a quarter of a million items or two million, because nothing scans the survivors. The cost tracks the garbage. In the Python table, finding that there is no garbage at all costs a time that tracks the survivors. That difference is the entire argument for no collector, and it explains why the pause in Discord's Go service tracked the size of its cache.

The comparison has limits, and they matter. The Python test used dictionaries and the Rust test used strings, so the absolute numbers are not comparable, and the experiment should not be read as "Rust is X times faster." What it supports is the shape of each cost: collection time scaled with live data, and release time scaled with released data. Both programs were run on one machine, and wall-clock timings of this size vary from run to run.

## 1.2.6 The costs of having no collector

The second table already shows that freeing is not free. Dropping two million strings took 23 to 30 milliseconds, and it happened on the thread that dropped them. If that thread is serving requests, those are 23 to 30 milliseconds of stall, a pause of our own making. The difference from a collector is that it is deterministic and visible: you can read the line where it happens, and you can move it. Handing the structure to another thread to drop looks like this:

```rust
use std::thread;
use std::time::Instant;

fn main() {
    let live: Vec<String> = (0..2_000_000).map(|i| format!("host-{i}")).collect();

    let t = Instant::now();
    let cleaner = thread::spawn(move || drop(live));
    println!("handed off in {:.3} ms", t.elapsed().as_secs_f64() * 1000.0);

    cleaner.join().unwrap();
    println!("freed on the other thread");
}
```

The `move` keyword transfers ownership of `live` into the new thread's closure, so from that moment the original thread can no longer touch it, which is what makes the hand-off safe. The program printed `handed off in 0.086 ms`, then `freed on the other thread`. The worker thread paid for the freeing and the request thread did not. Having to choose where this cost lands is the price of controlling it.

A second cost is that reference cycles are no longer cleaned up for you. Rust does offer shared ownership through `Rc`, a pointer type that keeps a count of owners and frees the value when the count reaches zero. That is the same idea as CPython's counting, with the same weakness: two values that point at each other keep each other's counts above zero forever. The next program builds exactly that, with two nodes that each hold a handle to the other. Each node prints a message when it is freed:

```rust
use std::cell::RefCell;
use std::rc::Rc;

struct Node {
    name: &'static str,
    next: RefCell<Option<Rc<Node>>>,
}

impl Drop for Node {
    fn drop(&mut self) {
        println!("freeing {}", self.name);
    }
}

fn main() {
    let a = Rc::new(Node { name: "a", next: RefCell::new(None) });
    let b = Rc::new(Node { name: "b", next: RefCell::new(Some(Rc::clone(&a))) });
    *a.next.borrow_mut() = Some(Rc::clone(&b));

    println!("a count = {}, b count = {}", Rc::strong_count(&a), Rc::strong_count(&b));
    drop(a);
    drop(b);
    println!("both handles dropped");
}
```

`RefCell` lets us change `a.next` after `a` already exists; it is covered with interior mutability in Chapter 37. Trace the counts. After `a` is created its count is 1. Creating `b` clones a handle to `a`, so a's count becomes 2. Then `a.next` is pointed at a clone of `b`, so b's count becomes 2 as well, which is what the first line printed: `a count = 2, b count = 2`. Our `drop(a)` and `drop(b)` give up the two handles we hold, taking each count from 2 down to 1. Each node is still held by the other, so neither count reaches zero. The program printed `both handles dropped` and never printed `freeing a` or `freeing b`. For comparison, I also ran the same pattern without a cycle, one node with two handles, and it printed `freeing a` as soon as both handles were dropped. The cycle version leaks. The Rust Book states that Rust does not guarantee against leaks and that leaks are memory safe, so the compiler accepts this program. The remedy, a non-owning handle called `Weak`, belongs to Chapter 36.

Two further costs are the ones section 1.1 named. The compiler's rules push you to decide ownership up front, which is real design work for graph-shaped data, like our cache of cross-referenced entries. And where several threads must share one value, you will reach for `Arc`, the thread-safe counterpart of `Rc`, which brings back an atomic reference count and its small per-clone cost, but only where you asked for sharing.

None of this makes the garbage-collected choice wrong. For most backend code, including most of what Python and Go are used for, a collector's pauses never matter, and it frees the programmer from ownership design entirely. The case for no collector is narrower and sharper: a latency-sensitive path, a large live heap, a need for predictable timing, or a place where a runtime cannot go.

## 1.2.7 Try it yourself

1. In `gcpause.py`, replace the list of one million dictionaries with a list of one million plain integers (`list(range(1_000_000))`). Predict whether the full collection gets faster, slower or stays the same, then run it. What does the result tell you about what the collector spends its time on?
2. In `freecost.rs`, the "free all" time for two million strings is 23 to 30 ms. Without changing the data, name two ways to keep that cost from landing on a request thread.
3. In the cycle program, change the line that builds the cycle so that `b` holds a non-owning handle. Without writing the code, state which type you would need and what the printed counts should become.

**Solutions.**

1. It gets faster, but not to zero. I ran both on CPython 3.12.3: a full collection with nothing built took about 0.3 ms, one million integers took 5.5 to 6.9 ms, and one million dictionaries took 17.8 to 18.8 ms. Integers cannot hold references to other objects, so the collector has nothing to follow inside them, which is why they cost about a third as much as dictionaries. The list holding them is still a container with a million slots, and the collector has to look at every slot. The collector's work follows the number of objects and references it must visit, not the bytes of memory you use.
2. Move the drop to another thread, as in `bgdrop.rs`, so the freeing happens off the request path. Or avoid one giant release by retiring entries gradually, for example evicting a few at a time instead of discarding the whole structure at once. Either way, the decision about where the cost goes is yours, which is the reverse of a collector, where the runtime chooses.
3. You need `Weak`, which holds a reference that does not count as an owner. With one side non-owning, the strong count of the node it points at stays at 1 and not 2, so dropping the last owner brings that count to zero and the node is freed, and the `freeing` lines are printed. Chapter 36 develops this fully.

## Closing thought

A garbage collector pays to find out what is dead, and the bill grows with everything that is alive. Rust pays at the moment something dies, and the bill grows only with what dies. Choosing between them is choosing where you want the cost to sit, and why a stall in a production service so often turns out to be the cost of keeping a large live heap in view.

## Sources

- [The Rust Programming Language, 4.1 What Is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html): garbage collection versus manual memory management versus Rust's compile-time ownership, and that ownership adds no run-time cost.
- [The Rust Programming Language, 15.6 Reference Cycles Can Leak Memory](https://doc.rust-lang.org/book/ch15-06-reference-cycles.html): the statement that memory leaks are memory safe in Rust, and the `Rc` and `RefCell` cycle.
- [Why Discord is switching from Go to Rust](https://discord.com/blog/why-discord-is-switching-from-go-to-rust) (published February 4, 2020): the Read States service, the two-minute spikes, the forced collection every two minutes, the Go version, and the scan of the entire LRU cache.
- [A Guide to the Go Garbage Collector](https://go.dev/doc/gc-guide): how a stop-the-world collector differs from Go's mostly concurrent one, and the `GOGC` trade-off between collector CPU and memory.
- [Python `gc` module documentation](https://docs.python.org/3/library/gc.html): `gc.collect()` and the garbage collector's generations and thresholds.

The ingest service and its cache are a hypothetical scenario written for this section; the Discord account is a documented first-party report. Python timings come from CPython 3.12.3 and Rust timings from `rustc` 1.99.1 with `-O`, edition 2024, all on one AMD Ryzen 5 5500U laptop, run three times each, so they show shapes of cost and not benchmarks. The roadmap lists Rust 1.100.1 as current stable, so diagnostic output could differ slightly on that release.

Verified on: 2026-12-11
