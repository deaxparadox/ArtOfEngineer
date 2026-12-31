# Learning Map v4: Backend + GenAI Engineering

*Updated Dec 8, 2026. Target: higher-responsibility backend and GenAI roles. Reported experience: 1 year 10 months; preparation depth is set by the responsibilities sought. Existing self-ratings are starting estimates, not demonstrated proficiency.*

## How to use this map

**Goal:** independently design, implement, test, deploy, operate, and defend substantial backend and GenAI systems. Compensation and job titles are targeting inputs; they do not define the technical standard.

- **Tier A — depth:** Python, DSA, SQL/database internals, backend, distributed systems, GenAI, testing, performance, security, delivery, and engineering ownership. Explain the mechanism, implement it, investigate its failures, and justify alternatives.
- **Tier B — supporting breadth:** adjacent data engineering and frontend topics, plus unfamiliar cloud/model ecosystems. Explain what each solves, when to use it, and its limitations. Promote anything needed by the target role or claimed on the resume to depth. Document AI and voice require depth wherever they underpin your project claims.
- **Priority sets order, not a ceiling:** P0 = foundational gaps and claims you must defend; P1 = core role capabilities; P2 = extensions and role-specific depth. No existing topic is removed to limit study volume.
- **Answer in layers:** a 10-second headline → a 60-second explanation → implementation details, evidence, trade-offs, and failure behavior. Practice aloud, then prove the explanation in code or an experiment where applicable.
- **Evidence over familiarity:** reading a topic is preparation. Mastery means solving an unfamiliar variation, inspecting actual behavior, and explaining where your solution stops working. Separate measured results, estimates, and production experience.
- **Use the detailed subject maps:** [Python](../python/README.md), [Backend](../backend/README.md), and [GenAI](../gen_ai/README.md). This document defines the required capability and the work that demonstrates it.
- Verify runtime-specific behavior, library APIs, provider limits, security guidance, and prices against primary documentation when studying or implementing them. Record the versions and environment used in experiments.

## Capability expectations

| Area | Required demonstration |
| --- | --- |
| Problem solving | Solve unseen Easy/Medium problems, explain correctness and complexity, and adapt when constraints change; extend difficulty for the target interview format |
| Backend correctness | State business invariants and preserve them through concurrency, retries, crashes, and partial failure |
| Databases | Write SQL unaided, read plans, explain transaction behavior, and demonstrate safe schema/data changes |
| GenAI | Build retrieval and agent systems, isolate quality failures, and justify changes with held-out evaluation and cost/latency measurements |
| Architecture | Turn ambiguous requirements into a justified design, estimate capacity, and explain failure and recovery behavior |
| Performance and operations | Profile a bottleneck, test realistic load, deploy safely, investigate an incident, and restore data |
| Ownership | Change an unfamiliar codebase, review code, document decisions, communicate uncertainty, and take a feature through delivery |
| Project credibility | Defend your contribution and every resume claim using architecture, measurements, limitations, and alternatives |

These are preparation expectations, not a claim that completing a syllabus guarantees a particular title or offer.

## Numbering and references

Chapters use `4`; topics use `4.1`; study units use `4.1.1`. Every numbered item has a direct link: for example, [Chapter 4](#chapter-4), [4.3 Authentication, authorization and abuse prevention](#topic-4-3), and [4.3.1 Sessions vs JWT](#topic-4-3-1). Checkboxes track individual study units.

The existing chapter and topic numbers are retained; previously unnumbered material now has its own ID. Keep published IDs stable: append new siblings instead of renumbering existing ones, and preserve an old anchor with a redirect note if material moves. Unnumbered guidance and capability expectations above describe how to use the curriculum.

## Chapter index

- [Chapter 1: DSA](#chapter-1)
- [Chapter 2: Python Core and Async](#chapter-2)
- [Chapter 3: SQL and Databases](#chapter-3)
- [Chapter 4: Backend and Web Engineering](#chapter-4)
- [Chapter 5: System Design (HLD + LLD)](#chapter-5)
- [Chapter 6: Scenario Debugging, Observability, Cost and Evaluation](#chapter-6)
- [Chapter 7: Your Projects: Stories and Metrics](#chapter-7)
- [Chapter 8: AI / LLM Engineering](#chapter-8)
- [Chapter 9: Data Engineering (breadth)](#chapter-9)
- [Chapter 10: Document AI / OCR](#chapter-10)
- [Chapter 11: Cloud and DevOps](#chapter-11)
- [Chapter 12: Frontend (lite)](#chapter-12)
- [Chapter 13: Operating Systems, Linux and Networking](#chapter-13)
- [Chapter 14: Testing and Correctness Engineering](#chapter-14)
- [Chapter 15: Performance and Capacity Engineering](#chapter-15)
- [Chapter 16: Engineering Ownership, Codebases and Communication](#chapter-16)
- [Chapter 17: Integrated Implementation and Recovery Exercises](#chapter-17)

---

**TIER A: DEPTH**

<a id="chapter-1"></a>

## Chapter 1: DSA

Metadata: baseline 0–1 · **P0/P1** (foundation: easy → medium; extend for target loops)

<a id="topic-1-1"></a>

### 1.1 [Foundations](QA-1.1-foundations.md)

- [ ] <a id="topic-1-1-1"></a> **[1.1.1](#topic-1-1-1)** [Big-O time and space complexity](QA-1.1-foundations.md#topic-1-1-1)
- [ ] <a id="topic-1-1-2"></a> **[1.1.2](#topic-1-1-2)** [Amortized complexity](QA-1.1-foundations.md#topic-1-1-2)
- [ ] <a id="topic-1-1-3"></a> **[1.1.3](#topic-1-1-3)** [Python list, dict, set, and deque](QA-1.1-foundations.md#topic-1-1-3)
- [ ] <a id="topic-1-1-4"></a> **[1.1.4](#topic-1-1-4)** [Python heapq, Counter, and defaultdict](QA-1.1-foundations.md#topic-1-1-4)
- [ ] <a id="topic-1-1-5"></a> **[1.1.5](#topic-1-1-5)** [Sorting with a key function and slicing](QA-1.1-foundations.md#topic-1-1-5)

<a id="topic-1-2"></a>

### 1.2 Core patterns

- [ ] <a id="topic-1-2-1"></a> **[1.2.1](#topic-1-2-1)** [Arrays/strings: two pointers, sliding window, prefix sums](QA-1.2.1-arrays-and-strings.md#topic-1-2-1)
- [ ] <a id="topic-1-2-2"></a> **[1.2.2](#topic-1-2-2)** [Hashing: frequency maps, two-sum family, grouping](QA-1.2.2-hashing.md#topic-1-2-2)
- [ ] <a id="topic-1-2-3"></a> **[1.2.3](#topic-1-2-3)** [Stack/queue: monotonic stack, parentheses, BFS queue](QA-1.2.3-stacks-and-queues.md#topic-1-2-3)
- [ ] <a id="topic-1-2-4"></a> **[1.2.4](#topic-1-2-4)** [Linked lists: reverse, cycle, merge](QA-1.2.4-linked-lists.md#topic-1-2-4)
- [ ] <a id="topic-1-2-5"></a> **[1.2.5](#topic-1-2-5)** [Trees: DFS/BFS, BST operations, depth/diameter](QA-1.2.5-trees.md#topic-1-2-5)
- [ ] <a id="topic-1-2-6"></a> **[1.2.6](#topic-1-2-6)** [Graphs: BFS/DFS, components, topological sort](QA-1.2.6-graphs.md#topic-1-2-6)
- [ ] <a id="topic-1-2-7"></a> **[1.2.7](#topic-1-2-7)** [Binary search, including search on answer](QA-1.2.7-binary-search.md#topic-1-2-7)
- [ ] <a id="topic-1-2-8"></a> **[1.2.8](#topic-1-2-8)** [Heaps and top-K](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8)
- [ ] <a id="topic-1-2-9"></a> **[1.2.9](#topic-1-2-9)** [Recursion/backtracking: subsets, permutations](QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9)
- [ ] <a id="topic-1-2-10"></a> **[1.2.10](#topic-1-2-10)** [Intro DP: 1D, knapsack-lite, LIS](QA-1.2.10-intro-dynamic-programming.md#topic-1-2-10)
- [ ] <a id="topic-1-2-11"></a> **[1.2.11](#topic-1-2-11)** [Greedy: intervals, scheduling](QA-1.2.11-greedy-intervals-and-scheduling.md#topic-1-2-11)
- [ ] <a id="topic-1-2-12"></a> **[1.2.12](#topic-1-2-12)** [Bit manipulation: XOR tricks, masks](QA-1.2.12-bit-manipulation.md#topic-1-2-12)

<a id="topic-1-3"></a>

### 1.3 Data-structure design problems

- [ ] <a id="topic-1-3-1"></a> **[1.3.1](#topic-1-3-1)** [LRU cache](QA-1.3.1-lru-cache.md#topic-1-3-1)
- [ ] <a id="topic-1-3-2"></a> **[1.3.2](#topic-1-3-2)** [LFU cache (concept)](QA-1.3.2-lfu-cache.md#topic-1-3-2)
- [ ] <a id="topic-1-3-3"></a> **[1.3.3](#topic-1-3-3)** [Min-stack](QA-1.3.3-min-stack.md#topic-1-3-3)
- [ ] <a id="topic-1-3-4"></a> **[1.3.4](#topic-1-3-4)** [Rate limiter](QA-1.3.4-rate-limiter.md#topic-1-3-4)
- [ ] <a id="topic-1-3-5"></a> **[1.3.5](#topic-1-3-5)** [Iterator designs](QA-1.3.5-iterator-designs.md#topic-1-3-5)

<a id="topic-1-4"></a>

### 1.4 Interview craft

- [ ] <a id="topic-1-4-1"></a> **[1.4.1](#topic-1-4-1)** [Restate the problem and clarify requirements](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1)
- [ ] <a id="topic-1-4-2"></a> **[1.4.2](#topic-1-4-2)** [Work through examples and choose an approach](QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2)
- [ ] <a id="topic-1-4-3"></a> **[1.4.3](#topic-1-4-3)** [Explain correctness, complexity, and edge cases](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3)
- [ ] <a id="topic-1-4-4"></a> **[1.4.4](#topic-1-4-4)** [Code, test, and think aloud](QA-1.4.4-code-test-and-think-aloud.md#topic-1-4-4)
- [ ] <a id="topic-1-4-5"></a> **[1.4.5](#topic-1-4-5)** [Handle being stuck](QA-1.4.5-handle-being-stuck.md#topic-1-4-5) (see [16.5](#topic-16-5))

<a id="topic-1-5"></a>

### 1.5 Machine coding

- [ ] <a id="topic-1-5-1"></a> **[1.5.1](#topic-1-5-1)** [Code a small system in 60–90 minutes](QA-1.5.1-code-a-small-system-in-60-90-minutes.md#topic-1-5-1)
- [ ] <a id="topic-1-5-2"></a> **[1.5.2](#topic-1-5-2)** [Parking-lot implementation](QA-1.5.2-parking-lot-implementation.md#topic-1-5-2)
- [ ] <a id="topic-1-5-3"></a> **[1.5.3](#topic-1-5-3)** [Splitwise implementation](QA-1.5.3-splitwise-implementation.md#topic-1-5-3)
- [ ] <a id="topic-1-5-4"></a> **[1.5.4](#topic-1-5-4)** [LRU-cache implementation](QA-1.5.4-lru-cache-implementation.md#topic-1-5-4)

<a id="topic-1-6"></a>

### 1.6 Extended toolkit

- [ ] <a id="topic-1-6-1"></a> **[1.6.1](#topic-1-6-1)** [Union-find](QA-1.6.1-union-find.md#topic-1-6-1)
- [ ] <a id="topic-1-6-2"></a> **[1.6.2](#topic-1-6-2)** [Tries](QA-1.6.2-tries.md#topic-1-6-2)
- [ ] <a id="topic-1-6-3"></a> **[1.6.3](#topic-1-6-3)** [Shortest paths](QA-1.6.3-shortest-paths.md#topic-1-6-3)
- [ ] <a id="topic-1-6-4"></a> **[1.6.4](#topic-1-6-4)** [Broader DP: 2D problems and state transitions](QA-1.6.4-broader-dynamic-programming.md#topic-1-6-4)
- [ ] <a id="topic-1-6-5"></a> **[1.6.5](#topic-1-6-5)** [Sorting internals](QA-1.6.5-sorting-internals.md#topic-1-6-5)
- [ ] <a id="topic-1-6-6"></a> **[1.6.6](#topic-1-6-6)** [Selected Hard problems when target interviews require them; explain correctness rather than memorize templates](QA-1.6.6-selected-hard-problems.md#topic-1-6-6)

<a id="chapter-2"></a>

## Chapter 2: Python Core and Async

Metadata: baseline 2 · **P1**

<a id="topic-2-1"></a>

### 2.1 Python language

- [ ] <a id="topic-2-1-1"></a> **[2.1.1](#topic-2-1-1)** [Mutability, immutability, and references](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1)
- [ ] <a id="topic-2-1-2"></a> **[2.1.2](#topic-2-1-2)** [Shallow copy vs deepcopy](QA-2.1.2-shallow-copy-vs-deepcopy.md#topic-2-1-2)
- [ ] <a id="topic-2-1-3"></a> **[2.1.3](#topic-2-1-3)** [List vs tuple](QA-2.1.3-list-vs-tuple.md#topic-2-1-3)
- [ ] <a id="topic-2-1-4"></a> **[2.1.4](#topic-2-1-4)** [Dict-key hash/equality rules, hashability, and collisions](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4)
- [ ] <a id="topic-2-1-5"></a> **[2.1.5](#topic-2-1-5)** [Iterators and generators (`yield`)](QA-2.1.5-iterators-and-generators.md#topic-2-1-5)
- [ ] <a id="topic-2-1-6"></a> **[2.1.6](#topic-2-1-6)** [Comprehensions](QA-2.1.6-comprehensions.md#topic-2-1-6)
- [ ] <a id="topic-2-1-7"></a> **[2.1.7](#topic-2-1-7)** [Read large files without loading them fully](QA-2.1.7-read-large-files-without-loading-them-fully.md#topic-2-1-7)
- [ ] <a id="topic-2-1-8"></a> **[2.1.8](#topic-2-1-8)** [Decorators and closures](QA-2.1.8-decorators-and-closures.md#topic-2-1-8)
- [ ] <a id="topic-2-1-9"></a> **[2.1.9](#topic-2-1-9)** [Preserve decorator metadata with `functools.wraps`](QA-2.1.9-preserve-decorator-metadata-with-functools-wraps.md#topic-2-1-9)
- [ ] <a id="topic-2-1-10"></a> **[2.1.10](#topic-2-1-10)** [Write timing, retry, and caching decorators from scratch](QA-2.1.10-timing-retry-and-caching-decorators.md#topic-2-1-10)
- [ ] <a id="topic-2-1-11"></a> **[2.1.11](#topic-2-1-11)** [Write an argument-type-checking decorator using annotations, `inspect.signature`, and `typing.get_type_hints`; confirm behavior in documentation](QA-2.1.11-argument-type-checking-decorator.md#topic-2-1-11)
- [ ] <a id="topic-2-1-12"></a> **[2.1.12](#topic-2-1-12)** [Magic/dunder methods](QA-2.1.12-magic-and-dunder-methods.md#topic-2-1-12)
- [ ] <a id="topic-2-1-13"></a> **[2.1.13](#topic-2-1-13)** [Dataclasses and `__slots__`](QA-2.1.13-dataclasses-and-slots.md#topic-2-1-13)
- [ ] <a id="topic-2-1-14"></a> **[2.1.14](#topic-2-1-14)** [Context managers](QA-2.1.14-context-managers.md#topic-2-1-14)
- [ ] <a id="topic-2-1-15"></a> **[2.1.15](#topic-2-1-15)** [Typing and Protocol](QA-2.1.15-typing-and-protocol.md#topic-2-1-15)
- [ ] <a id="topic-2-1-16"></a> **[2.1.16](#topic-2-1-16)** [Pydantic](QA-2.1.16-pydantic.md#topic-2-1-16)
- [ ] <a id="topic-2-1-17"></a> **[2.1.17](#topic-2-1-17)** [Exceptions](QA-2.1.17-exceptions.md#topic-2-1-17)
- [ ] <a id="topic-2-1-18"></a> **[2.1.18](#topic-2-1-18)** [Packaging](QA-2.1.18-packaging.md#topic-2-1-18)

<a id="topic-2-2"></a>

### 2.2 Python runtime

- [ ] <a id="topic-2-2-1"></a> **[2.2.1](#topic-2-2-1)** [GIL](QA-2.2.1-gil.md#topic-2-2-1)
- [ ] <a id="topic-2-2-2"></a> **[2.2.2](#topic-2-2-2)** [Memory management and garbage collection](QA-2.2.2-memory-management-and-garbage-collection.md#topic-2-2-2)
- [ ] <a id="topic-2-2-3"></a> **[2.2.3](#topic-2-2-3)** [Threads vs processes vs asyncio: when to use each](QA-2.2.3-threads-processes-and-asyncio.md#topic-2-2-3)

<a id="topic-2-3"></a>

### 2.3 Async programming

- [ ] <a id="topic-2-3-1"></a> **[2.3.1](#topic-2-3-1)** [Event loop and coroutines](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1)
- [ ] <a id="topic-2-3-2"></a> **[2.3.2](#topic-2-3-2)** [Tasks, `gather`, and `TaskGroup`](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2)
- [ ] <a id="topic-2-3-3"></a> **[2.3.3](#topic-2-3-3)** [Timeouts and cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3)
- [ ] <a id="topic-2-3-4"></a> **[2.3.4](#topic-2-3-4)** [Blocking calls in async code and `run_in_executor`](QA-2.3.4-blocking-calls-and-run-in-executor.md#topic-2-3-4)
- [ ] <a id="topic-2-3-5"></a> **[2.3.5](#topic-2-3-5)** [Async database sessions](QA-2.3.5-async-database-sessions.md#topic-2-3-5)
- [ ] <a id="topic-2-3-6"></a> **[2.3.6](#topic-2-3-6)** [Semaphores, queues, and backpressure](QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6)
- [ ] <a id="topic-2-3-7"></a> **[2.3.7](#topic-2-3-7)** [SSE vs WebSocket vs polling vs plain HTTP; relate this to your SSE streaming work](QA-2.3.7-sse-websocket-polling-and-http.md#topic-2-3-7)

<a id="topic-2-4"></a>

### 2.4 Python testing tools

- [ ] <a id="topic-2-4-1"></a> **[2.4.1](#topic-2-4-1)** [pytest fixtures](QA-2.4.1-pytest-fixtures.md#topic-2-4-1)
- [ ] <a id="topic-2-4-2"></a> **[2.4.2](#topic-2-4-2)** [Parametrized tests](QA-2.4.2-parametrized-tests.md#topic-2-4-2)
- [ ] <a id="topic-2-4-3"></a> **[2.4.3](#topic-2-4-3)** [Mocking](QA-2.4.3-mocking.md#topic-2-4-3)
- [ ] <a id="topic-2-4-4"></a> **[2.4.4](#topic-2-4-4)** [pytest-asyncio](QA-2.4.4-pytest-asyncio.md#topic-2-4-4)
- [ ] <a id="topic-2-4-5"></a> **[2.4.5](#topic-2-4-5)** [Unit vs integration tests](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5)

<a id="topic-2-5"></a>

### 2.5 Production Python

- [ ] <a id="topic-2-5-1"></a> **[2.5.1](#topic-2-5-1)** [Project structure and dependency boundaries](QA-2.5.1-project-structure-and-dependency-boundaries.md#topic-2-5-1)
- [ ] <a id="topic-2-5-2"></a> **[2.5.2](#topic-2-5-2)** [Reproducible environments](QA-2.5.2-reproducible-environments.md#topic-2-5-2)
- [ ] <a id="topic-2-5-3"></a> **[2.5.3](#topic-2-5-3)** [Configuration and logging](QA-2.5.3-configuration-and-logging.md#topic-2-5-3)
- [ ] <a id="topic-2-5-4"></a> **[2.5.4](#topic-2-5-4)** [Resource cleanup](QA-2.5.4-resource-cleanup.md#topic-2-5-4)
- [ ] <a id="topic-2-5-5"></a> **[2.5.5](#topic-2-5-5)** [Sync and async client lifecycles](QA-2.5.5-sync-and-async-client-lifecycles.md#topic-2-5-5)
- [ ] <a id="topic-2-5-6"></a> **[2.5.6](#topic-2-5-6)** [Inspect framework and library source when behavior is unclear](QA-2.5.6-inspect-framework-and-library-source.md#topic-2-5-6)

<a id="topic-2-6"></a>

<!-- sde/AGENTS.md instruction changed -->

### 2.6 Concurrency correctness

- [ ] <a id="topic-2-6-1"></a> **[2.6.1](#topic-2-6-1)** [Shared mutable state and locks](QA-2.6.1-shared-mutable-state-and-locks.md#topic-2-6-1)
- [ ] <a id="topic-2-6-2"></a> **[2.6.2](#topic-2-6-2)** [Cancellation cleanup and timeout propagation](QA-2.6.2-cancellation-cleanup-and-timeout-propagation.md#topic-2-6-2)
- [ ] <a id="topic-2-6-3"></a> **[2.6.3](#topic-2-6-3)** [Bounded concurrency and task leaks](QA-2.6.3-bounded-concurrency-and-task-leaks.md#topic-2-6-3)
- [ ] <a id="topic-2-6-4"></a> **[2.6.4](#topic-2-6-4)** [Runtime/build-dependent GIL behavior vs application guarantees](QA-2.6.4-runtime-build-dependent-gil-behavior.md#topic-2-6-4)

<a id="topic-2-7"></a>

### 2.7 Drill

- [ ] <a id="topic-2-7-1"></a> **[2.7.1](#topic-2-7-1)** [implement a bounded async ingestion worker](QA-2.7.1-bounded-async-ingestion-worker.md#topic-2-7-1)
- [ ] <a id="topic-2-7-2"></a> **[2.7.2](#topic-2-7-2)** [cancel it during processing and prove resources close and work can resume safely](QA-2.7.2-cancellation-cleanup-and-safe-resumption.md#topic-2-7-2)

<a id="chapter-3"></a>

## Chapter 3: SQL and Databases

Metadata: baseline 0–1 · **P0** (biggest resume mismatch)

<a id="topic-3-1"></a>

### 3.1 SQL queries

- [ ] <a id="topic-3-1-1"></a> **[3.1.1](#topic-3-1-1)** [SELECT and WHERE](QA-3.1.1-select-and-where.md#topic-3-1-1)
- [ ] <a id="topic-3-1-2"></a> **[3.1.2](#topic-3-1-2)** [GROUP BY and HAVING](QA-3.1.2-group-by-and-having.md#topic-3-1-2)
- [ ] <a id="topic-3-1-3"></a> **[3.1.3](#topic-3-1-3)** [JOIN types, self-joins, and anti-joins](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3)
- [ ] <a id="topic-3-1-4"></a> **[3.1.4](#topic-3-1-4)** [Subqueries and CTEs, including recursive CTEs](QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4)
- [ ] <a id="topic-3-1-5"></a> **[3.1.5](#topic-3-1-5)** [Window functions](QA-3.1.5-window-functions.md#topic-3-1-5)
- [ ] <a id="topic-3-1-6"></a> **[3.1.6](#topic-3-1-6)** [NULL semantics](QA-3.1.6-null-semantics.md#topic-3-1-6)
- [ ] <a id="topic-3-1-7"></a> **[3.1.7](#topic-3-1-7)** [Set operations](QA-3.1.7-set-operations.md#topic-3-1-7)

<a id="topic-3-2"></a>

### 3.2 Data modelling

- [ ] <a id="topic-3-2-1"></a> **[3.2.1](#topic-3-2-1)** [Keys and constraints](QA-3.2.1-keys-and-constraints.md#topic-3-2-1)
- [ ] <a id="topic-3-2-2"></a> **[3.2.2](#topic-3-2-2)** [Normalization from 1NF–3NF and when to denormalize](QA-3.2.2-normalization-1nf-3nf-and-denormalization.md#topic-3-2-2)
- [ ] <a id="topic-3-2-3"></a> **[3.2.3](#topic-3-2-3)** [Many-to-many relationships](QA-3.2.3-many-to-many-relationships.md#topic-3-2-3)
- [ ] <a id="topic-3-2-4"></a> **[3.2.4](#topic-3-2-4)** [Multi-tenancy: tenant_id, schema-per-tenant, and row-level security (RLS)](QA-3.2.4-multi-tenancy-tenant-id-schema-per-tenant-and-rls.md#topic-3-2-4)
- [ ] <a id="topic-3-2-5"></a> **[3.2.5](#topic-3-2-5)** [Soft deletes and audit columns](QA-3.2.5-soft-deletes-and-audit-columns.md#topic-3-2-5)

<a id="topic-3-3"></a>

### 3.3 Database performance

- [ ] <a id="topic-3-3-1"></a> **[3.3.1](#topic-3-3-1)** [B-tree indexes](QA-3.3.1-b-tree-indexes.md#topic-3-3-1)
- [ ] <a id="topic-3-3-2"></a> **[3.3.2](#topic-3-3-2)** [Composite indexes and leftmost-prefix behavior](QA-3.3.2-composite-indexes-and-leftmost-prefix-behavior.md#topic-3-3-2)
- [ ] <a id="topic-3-3-3"></a> **[3.3.3](#topic-3-3-3)** [Partial and covering indexes](QA-3.3.3-partial-and-covering-indexes.md#topic-3-3-3)
- [ ] <a id="topic-3-3-4"></a> **[3.3.4](#topic-3-3-4)** [EXPLAIN ANALYZE](QA-3.3.4-explain-analyze.md#topic-3-3-4)
- [ ] <a id="topic-3-3-5"></a> **[3.3.5](#topic-3-3-5)** [N+1 queries: causes, detection, and fixes](QA-3.3.5-n-plus-one-queries-causes-detection-and-fixes.md#topic-3-3-5)
- [ ] <a id="topic-3-3-6"></a> **[3.3.6](#topic-3-3-6)** [Keyset vs offset pagination](QA-3.3.6-keyset-vs-offset-pagination.md#topic-3-3-6)
- [ ] <a id="topic-3-3-7"></a> **[3.3.7](#topic-3-3-7)** [Connection pooling](QA-3.3.7-connection-pooling.md#topic-3-3-7)

<a id="topic-3-4"></a>

### 3.4 Transactions and concurrency

- [ ] <a id="topic-3-4-1"></a> **[3.4.1](#topic-3-4-1)** [ACID](QA-3.4.1-acid.md#topic-3-4-1)
- [ ] <a id="topic-3-4-2"></a> **[3.4.2](#topic-3-4-2)** [Isolation levels](QA-3.4.2-isolation-levels.md#topic-3-4-2)
- [ ] <a id="topic-3-4-3"></a> **[3.4.3](#topic-3-4-3)** [Row locks and SELECT FOR UPDATE](QA-3.4.3-row-locks-and-select-for-update.md#topic-3-4-3)
- [ ] <a id="topic-3-4-4"></a> **[3.4.4](#topic-3-4-4)** [Deadlocks](QA-3.4.4-deadlocks.md#topic-3-4-4)
- [ ] <a id="topic-3-4-5"></a> **[3.4.5](#topic-3-4-5)** [Optimistic locking](QA-3.4.5-optimistic-locking.md#topic-3-4-5)
- [ ] <a id="topic-3-4-6"></a> **[3.4.6](#topic-3-4-6)** [Unique constraints for race prevention](QA-3.4.6-unique-constraints-for-race-prevention.md#topic-3-4-6)

<a id="topic-3-5"></a>

### 3.5 Schema migrations

- [ ] <a id="topic-3-5-1"></a> **[3.5.1](#topic-3-5-1)** [Safe add, backfill, NOT NULL, and rename operations](QA-3.5.1-safe-add-backfill-not-null-and-rename-operations.md#topic-3-5-1)
- [ ] <a id="topic-3-5-2"></a> **[3.5.2](#topic-3-5-2)** [Zero-downtime and phased migrations](QA-3.5.2-zero-downtime-and-phased-migrations.md#topic-3-5-2)
- [ ] <a id="topic-3-5-3"></a> **[3.5.3](#topic-3-5-3)** [Defend your business-to-location-scoped migration](QA-3.5.3-defend-your-business-to-location-scoped-migration.md#topic-3-5-3)
- [ ] <a id="topic-3-5-4"></a> **[3.5.4](#topic-3-5-4)** [Alembic and Django migration internals](QA-3.5.4-alembic-and-django-migration-internals.md#topic-3-5-4)

<a id="topic-3-6"></a>

### 3.6 Other data stores

- [ ] <a id="topic-3-6-1"></a> **[3.6.1](#topic-3-6-1)** [Redis types, TTL, caching, locks, and pub/sub](QA-3.6.1-redis-types-ttl-caching-locks-and-pubsub.md#topic-3-6-1)
- [ ] <a id="topic-3-6-2"></a> **[3.6.2](#topic-3-6-2)** [Redis vs Postgres for caching](QA-3.6.2-redis-vs-postgres-for-caching.md#topic-3-6-2)
- [ ] <a id="topic-3-6-3"></a> **[3.6.3](#topic-3-6-3)** [SQL vs NoSQL](QA-3.6.3-sql-vs-nosql.md#topic-3-6-3)
- [ ] <a id="topic-3-6-4"></a> **[3.6.4](#topic-3-6-4)** [Supabase: what it is and is not](QA-3.6.4-supabase-what-it-is-and-is-not.md#topic-3-6-4)

<a id="topic-3-7"></a>

### 3.7 Analytics SQL

- [ ] <a id="topic-3-7-1"></a> **[3.7.1](#topic-3-7-1)** [Deduplication with ROW_NUMBER](QA-3.7.1-deduplication-with-row-number.md#topic-3-7-1)
- [ ] <a id="topic-3-7-2"></a> **[3.7.2](#topic-3-7-2)** [Nth-highest values](QA-3.7.2-nth-highest-values.md#topic-3-7-2)
- [ ] <a id="topic-3-7-3"></a> **[3.7.3](#topic-3-7-3)** [Top-N per group](QA-3.7.3-top-n-per-group.md#topic-3-7-3)
- [ ] <a id="topic-3-7-4"></a> **[3.7.4](#topic-3-7-4)** [Gaps-and-islands](QA-3.7.4-gaps-and-islands.md#topic-3-7-4)
- [ ] <a id="topic-3-7-5"></a> **[3.7.5](#topic-3-7-5)** [Running totals](QA-3.7.5-running-totals.md#topic-3-7-5)
- [ ] <a id="topic-3-7-6"></a> **[3.7.6](#topic-3-7-6)** [Cohorts](QA-3.7.6-cohorts.md#topic-3-7-6); connect these queries to [9](#chapter-9)

<a id="topic-3-8"></a>

### 3.8 Database internals

- [ ] <a id="topic-3-8-1"></a> **[3.8.1](#topic-3-8-1)** [Pages and storage layout](QA-3.8.1-pages-and-storage-layout.md#topic-3-8-1)
- [ ] <a id="topic-3-8-2"></a> **[3.8.2](#topic-3-8-2)** [B-tree behavior](QA-3.8.2-b-tree-behavior.md#topic-3-8-2)
- [ ] <a id="topic-3-8-3"></a> **[3.8.3](#topic-3-8-3)** [Planner statistics, selectivity, and join strategies](QA-3.8.3-planner-statistics-selectivity-and-join-strategies.md#topic-3-8-3)
- [ ] <a id="topic-3-8-4"></a> **[3.8.4](#topic-3-8-4)** [MVCC snapshots](QA-3.8.4-mvcc-snapshots.md#topic-3-8-4)
- [ ] <a id="topic-3-8-5"></a> **[3.8.5](#topic-3-8-5)** [Vacuum and bloat](QA-3.8.5-vacuum-and-bloat.md#topic-3-8-5)
- [ ] <a id="topic-3-8-6"></a> **[3.8.6](#topic-3-8-6)** [WAL and crash recovery](QA-3.8.6-wal-and-crash-recovery.md#topic-3-8-6)
- [ ] <a id="topic-3-8-7"></a> **[3.8.7](#topic-3-8-7)** [Inspect actual plans and transaction interleavings](QA-3.8.7-inspect-actual-plans-and-transaction-interleavings.md#topic-3-8-7)

<a id="topic-3-9"></a>

### 3.9 Replication and recovery

- [ ] <a id="topic-3-9-1"></a> **[3.9.1](#topic-3-9-1)** [Synchronous vs asynchronous replication](QA-3.9.1-synchronous-vs-asynchronous-replication.md#topic-3-9-1)
- [ ] <a id="topic-3-9-2"></a> **[3.9.2](#topic-3-9-2)** [Replication lag and read-after-write expectations](QA-3.9.2-replication-lag-and-read-after-write-expectations.md#topic-3-9-2)
- [ ] <a id="topic-3-9-3"></a> **[3.9.3](#topic-3-9-3)** [Failover](QA-3.9.3-failover.md#topic-3-9-3)
- [ ] <a id="topic-3-9-4"></a> **[3.9.4](#topic-3-9-4)** [Backups and point-in-time recovery](QA-3.9.4-backups-and-point-in-time-recovery.md#topic-3-9-4)
- [ ] <a id="topic-3-9-5"></a> **[3.9.5](#topic-3-9-5)** [Replication vs a recoverable backup](QA-3.9.5-replication-vs-a-recoverable-backup.md#topic-3-9-5)

<a id="topic-3-10"></a>

### 3.10 Partitioning and scale

- [ ] <a id="topic-3-10-1"></a> **[3.10.1](#topic-3-10-1)** [Partition pruning](QA-3.10.1-partition-pruning.md#topic-3-10-1)
- [ ] <a id="topic-3-10-2"></a> **[3.10.2](#topic-3-10-2)** [Hot partitions and shard-key choice](QA-3.10.2-hot-partitions-and-shard-key-choice.md#topic-3-10-2)
- [ ] <a id="topic-3-10-3"></a> **[3.10.3](#topic-3-10-3)** [Cross-shard operations](QA-3.10.3-cross-shard-operations.md#topic-3-10-3)
- [ ] <a id="topic-3-10-4"></a> **[3.10.4](#topic-3-10-4)** [Rebalancing](QA-3.10.4-rebalancing.md#topic-3-10-4)
- [ ] <a id="topic-3-10-5"></a> **[3.10.5](#topic-3-10-5)** [Connection budgets across API and worker replicas](QA-3.10.5-connection-budgets-across-api-and-worker-replicas.md#topic-3-10-5)

<a id="topic-3-11"></a>

### 3.11 Drills

- [ ] <a id="topic-3-11-1"></a> **[3.11.1](#topic-3-11-1)** [reproduce a lost-update or write-skew case](QA-3.11.1-reproduce-a-lost-update-or-write-skew-case.md#topic-3-11-1)
- [ ] <a id="topic-3-11-2"></a> **[3.11.2](#topic-3-11-2)** [compare isolation/locking fixes](QA-3.11.2-compare-isolation-and-locking-fixes.md#topic-3-11-2)
- [ ] <a id="topic-3-11-3"></a> **[3.11.3](#topic-3-11-3)** [optimize a query on realistically sized/skewed data](QA-3.11.3-optimize-a-query-on-realistically-sized-and-skewed-data.md#topic-3-11-3)
- [ ] <a id="topic-3-11-4"></a> **[3.11.4](#topic-3-11-4)** [rehearse a backfill under writes](QA-3.11.4-rehearse-a-backfill-under-writes.md#topic-3-11-4)
- [ ] <a id="topic-3-11-5"></a> **[3.11.5](#topic-3-11-5)** [restore a backup and verify business invariants](QA-3.11.5-restore-a-backup-and-verify-business-invariants.md#topic-3-11-5)

<a id="chapter-4"></a>

## Chapter 4: Backend and Web Engineering

Metadata: baseline 2 (practical) · **P1**

<a id="topic-4-1"></a>

### 4.1 HTTP, REST and networking

- [ ] <a id="topic-4-1-1"></a> **[4.1.1](#topic-4-1-1)** [HTTP methods and status codes](QA-4.1.1-http-methods-and-status-codes.md#topic-4-1-1)
- [ ] <a id="topic-4-1-2"></a> **[4.1.2](#topic-4-1-2)** [HTTP idempotency](QA-4.1.2-http-idempotency.md#topic-4-1-2)
- [ ] <a id="topic-4-1-3"></a> **[4.1.3](#topic-4-1-3)** [Headers and CORS](QA-4.1.3-headers-and-cors.md#topic-4-1-3)
- [ ] <a id="topic-4-1-4"></a> **[4.1.4](#topic-4-1-4)** [API versioning, pagination, and errors](QA-4.1.4-api-versioning-pagination-and-errors.md#topic-4-1-4)
- [ ] <a id="topic-4-1-5"></a> **[4.1.5](#topic-4-1-5)** [REST vs GraphQL vs gRPC](QA-4.1.5-rest-vs-graphql-vs-grpc.md#topic-4-1-5)
- [ ] <a id="topic-4-1-6"></a> **[4.1.6](#topic-4-1-6)** [TCP, DNS, and TLS basics](QA-4.1.6-tcp-dns-and-tls-basics.md#topic-4-1-6)
- [ ] <a id="topic-4-1-7"></a> **[4.1.7](#topic-4-1-7)** [HTTP/1.1 vs HTTP/2](QA-4.1.7-http-1-1-vs-http-2.md#topic-4-1-7)

<a id="topic-4-2"></a>

### 4.2 Backend frameworks and servers

- [ ] <a id="topic-4-2-1"></a> **[4.2.1](#topic-4-2-1)** [FastAPI dependency injection (DI)](QA-4.2.1-fastapi-dependency-injection.md#topic-4-2-1)
- [ ] <a id="topic-4-2-2"></a> **[4.2.2](#topic-4-2-2)** [FastAPI Pydantic integration](QA-4.2.2-fastapi-pydantic-integration.md#topic-4-2-2)
- [ ] <a id="topic-4-2-3"></a> **[4.2.3](#topic-4-2-3)** [FastAPI lifespan and middleware](QA-4.2.3-fastapi-lifespan-and-middleware.md#topic-4-2-3)
- [ ] <a id="topic-4-2-4"></a> **[4.2.4](#topic-4-2-4)** [FastAPI background tasks vs Celery](QA-4.2.4-fastapi-background-tasks-vs-celery.md#topic-4-2-4)
- [ ] <a id="topic-4-2-5"></a> **[4.2.5](#topic-4-2-5)** [Django/DRF ORM and serializers](QA-4.2.5-django-drf-orm-and-serializers.md#topic-4-2-5)
- [ ] <a id="topic-4-2-6"></a> **[4.2.6](#topic-4-2-6)** [Django middleware and signals](QA-4.2.6-django-middleware-and-signals.md#topic-4-2-6)
- [ ] <a id="topic-4-2-7"></a> **[4.2.7](#topic-4-2-7)** [Django Channels and multiple settings files](QA-4.2.7-django-channels-and-multiple-settings-files.md#topic-4-2-7)
- [ ] <a id="topic-4-2-8"></a> **[4.2.8](#topic-4-2-8)** [FastAPI vs Django: argue both sides](QA-4.2.8-fastapi-vs-django-argue-both-sides.md#topic-4-2-8)
- [ ] <a id="topic-4-2-9"></a> **[4.2.9](#topic-4-2-9)** [WSGI vs ASGI](QA-4.2.9-wsgi-vs-asgi.md#topic-4-2-9)
- [ ] <a id="topic-4-2-10"></a> **[4.2.10](#topic-4-2-10)** [Gunicorn, uvicorn, and pre-fork behavior](QA-4.2.10-gunicorn-uvicorn-and-pre-fork-behavior.md#topic-4-2-10)
- [ ] <a id="topic-4-2-11"></a> **[4.2.11](#topic-4-2-11)** [Running FastAPI under Gunicorn](QA-4.2.11-running-fastapi-under-gunicorn.md#topic-4-2-11)

<a id="topic-4-3"></a>

### 4.3 Authentication, authorization and abuse prevention

- [ ] <a id="topic-4-3-1"></a> **[4.3.1](#topic-4-3-1)** [Sessions vs JWT](QA-4.3.1-sessions-vs-jwt.md#topic-4-3-1)
- [ ] <a id="topic-4-3-2"></a> **[4.3.2](#topic-4-3-2)** [Refresh tokens](QA-4.3.2-refresh-tokens.md#topic-4-3-2)
- [ ] <a id="topic-4-3-3"></a> **[4.3.3](#topic-4-3-3)** [OAuth2](QA-4.3.3-oauth2.md#topic-4-3-3)
- [ ] <a id="topic-4-3-4"></a> **[4.3.4](#topic-4-3-4)** [Role-based access control (RBAC)](QA-4.3.4-role-based-access-control-rbac.md#topic-4-3-4)
- [ ] <a id="topic-4-3-5"></a> **[4.3.5](#topic-4-3-5)** [Multi-tenant authorization](QA-4.3.5-multi-tenant-authorization.md#topic-4-3-5)
- [ ] <a id="topic-4-3-6"></a> **[4.3.6](#topic-4-3-6)** [OWASP top issues](QA-4.3.6-owasp-top-issues.md#topic-4-3-6)
- [ ] <a id="topic-4-3-7"></a> **[4.3.7](#topic-4-3-7)** [Rate limiting and abuse prevention](QA-4.3.7-rate-limiting-and-abuse-prevention.md#topic-4-3-7)

<a id="topic-4-4"></a>

### 4.4 Asynchronous processing

- [ ] <a id="topic-4-4-1"></a> **[4.4.1](#topic-4-4-1)** [Celery tasks, retries, and idempotency](QA-4.4.1-celery-tasks-retries-and-idempotency.md#topic-4-4-1)
- [ ] <a id="topic-4-4-2"></a> **[4.4.2](#topic-4-4-2)** [Celery beat vs cron](QA-4.4.2-celery-beat-vs-cron.md#topic-4-4-2)
- [ ] <a id="topic-4-4-3"></a> **[4.4.3](#topic-4-4-3)** [RabbitMQ acknowledgements, redelivery, and dead-letter queues (DLQ)](QA-4.4.3-rabbitmq-acknowledgements-redelivery-and-dead-letter-queues.md#topic-4-4-3)
- [ ] <a id="topic-4-4-4"></a> **[4.4.4](#topic-4-4-4)** [Redis queues](QA-4.4.4-redis-queues.md#topic-4-4-4)
- [ ] <a id="topic-4-4-5"></a> **[4.4.5](#topic-4-4-5)** [Kafka concepts](QA-4.4.5-kafka-concepts.md#topic-4-4-5)
- [ ] <a id="topic-4-4-6"></a> **[4.4.6](#topic-4-4-6)** [Kafka vs RabbitMQ/Celery](QA-4.4.6-kafka-vs-rabbitmq-and-celery.md#topic-4-4-6)

<a id="topic-4-5"></a>

### 4.5 Caching

- [ ] <a id="topic-4-5-1"></a> **[4.5.1](#topic-4-5-1)** [Cache-aside](QA-4.5.1-cache-aside.md#topic-4-5-1)
- [ ] <a id="topic-4-5-2"></a> **[4.5.2](#topic-4-5-2)** [Time to live (TTL)](QA-4.5.2-time-to-live-ttl.md#topic-4-5-2)
- [ ] <a id="topic-4-5-3"></a> **[4.5.3](#topic-4-5-3)** [Cache invalidation](QA-4.5.3-cache-invalidation.md#topic-4-5-3)
- [ ] <a id="topic-4-5-4"></a> **[4.5.4](#topic-4-5-4)** [Cache stampede](QA-4.5.4-cache-stampede.md#topic-4-5-4)

<a id="topic-4-6"></a>

### 4.6 External integrations

- [ ] <a id="topic-4-6-1"></a> **[4.6.1](#topic-4-6-1)** [Webhooks: retries, signatures, and duplicate handling](QA-4.6.1-webhooks-retries-signatures-and-duplicate-handling.md#topic-4-6-1)
- [ ] <a id="topic-4-6-2"></a> **[4.6.2](#topic-4-6-2)** [Twilio/LiveKit architecture: defend your Staffmind work](QA-4.6.2-twilio-livekit-architecture-defend-your-staffmind-work.md#topic-4-6-2)

<a id="topic-4-7"></a>

### 4.7 API and domain correctness

- [ ] <a id="topic-4-7-1"></a> **[4.7.1](#topic-4-7-1)** [Explicit business invariants](QA-4.7.1-explicit-business-invariants.md#topic-4-7-1)
- [ ] <a id="topic-4-7-2"></a> **[4.7.2](#topic-4-7-2)** [State transitions](QA-4.7.2-state-transitions.md#topic-4-7-2)
- [ ] <a id="topic-4-7-3"></a> **[4.7.3](#topic-4-7-3)** [Idempotency-key scope and expiry](QA-4.7.3-idempotency-key-scope-and-expiry.md#topic-4-7-3)
- [ ] <a id="topic-4-7-4"></a> **[4.7.4](#topic-4-7-4)** [Request fingerprints](QA-4.7.4-request-fingerprints.md#topic-4-7-4)
- [ ] <a id="topic-4-7-5"></a> **[4.7.5](#topic-4-7-5)** [Optimistic concurrency](QA-4.7.5-optimistic-concurrency.md#topic-4-7-5)
- [ ] <a id="topic-4-7-6"></a> **[4.7.6](#topic-4-7-6)** [Schema compatibility](QA-4.7.6-schema-compatibility.md#topic-4-7-6)
- [ ] <a id="topic-4-7-7"></a> **[4.7.7](#topic-4-7-7)** [Consistent error contracts](QA-4.7.7-consistent-error-contracts.md#topic-4-7-7)

<a id="topic-4-8"></a>

### 4.8 End-to-end asynchronous delivery

- [ ] <a id="topic-4-8-1"></a> **[4.8.1](#topic-4-8-1)** [Transactional outbox and inbox](QA-4.8.1-transactional-outbox-and-inbox.md#topic-4-8-1)
- [ ] <a id="topic-4-8-2"></a> **[4.8.2](#topic-4-8-2)** [Consumer deduplication](QA-4.8.2-consumer-deduplication.md#topic-4-8-2)
- [ ] <a id="topic-4-8-3"></a> **[4.8.3](#topic-4-8-3)** [Retry ownership across layers](QA-4.8.3-retry-ownership-across-layers.md#topic-4-8-3)
- [ ] <a id="topic-4-8-4"></a> **[4.8.4](#topic-4-8-4)** [Poison messages](QA-4.8.4-poison-messages.md#topic-4-8-4)
- [ ] <a id="topic-4-8-5"></a> **[4.8.5](#topic-4-8-5)** [Replay and reconciliation](QA-4.8.5-replay-and-reconciliation.md#topic-4-8-5)
- [ ] <a id="topic-4-8-6"></a> **[4.8.6](#topic-4-8-6)** [Why a queue guarantee does not make an external side effect exactly once](QA-4.8.6-why-a-queue-guarantee-does-not-make-an-external-side-effect-exactly-once.md#topic-4-8-6)

<a id="topic-4-9"></a>

### 4.9 Security in implementation

- [ ] <a id="topic-4-9-1"></a> **[4.9.1](#topic-4-9-1)** [Object-level and tenant authorization](QA-4.9.1-object-level-and-tenant-authorization.md#topic-4-9-1)
- [ ] <a id="topic-4-9-2"></a> **[4.9.2](#topic-4-9-2)** [Cookie and session security](QA-4.9.2-cookie-and-session-security.md#topic-4-9-2)
- [ ] <a id="topic-4-9-3"></a> **[4.9.3](#topic-4-9-3)** [CSRF](QA-4.9.3-csrf.md#topic-4-9-3)
- [ ] <a id="topic-4-9-4"></a> **[4.9.4](#topic-4-9-4)** [XSS](QA-4.9.4-xss.md#topic-4-9-4)
- [ ] <a id="topic-4-9-5"></a> **[4.9.5](#topic-4-9-5)** [SQL injection](QA-4.9.5-sql-injection.md#topic-4-9-5)
- [ ] <a id="topic-4-9-6"></a> **[4.9.6](#topic-4-9-6)** [SSRF](QA-4.9.6-ssrf.md#topic-4-9-6)
- [ ] <a id="topic-4-9-7"></a> **[4.9.7](#topic-4-9-7)** [File-upload validation](QA-4.9.7-file-upload-validation.md#topic-4-9-7)
- [ ] <a id="topic-4-9-8"></a> **[4.9.8](#topic-4-9-8)** [Webhook replay](QA-4.9.8-webhook-replay.md#topic-4-9-8)
- [ ] <a id="topic-4-9-9"></a> **[4.9.9](#topic-4-9-9)** [Token expiry and revocation](QA-4.9.9-token-expiry-and-revocation.md#topic-4-9-9)
- [ ] <a id="topic-4-9-10"></a> **[4.9.10](#topic-4-9-10)** [Secret rotation](QA-4.9.10-secret-rotation.md#topic-4-9-10)
- [ ] <a id="topic-4-9-11"></a> **[4.9.11](#topic-4-9-11)** [Least privilege](QA-4.9.11-least-privilege.md#topic-4-9-11)
- [ ] <a id="topic-4-9-12"></a> **[4.9.12](#topic-4-9-12)** [Sensitive-log redaction](QA-4.9.12-sensitive-log-redaction.md#topic-4-9-12)

<a id="topic-4-10"></a>

### 4.10 Backend correctness drills

- [ ] <a id="topic-4-10-1"></a> **[4.10.1](#topic-4-10-1)** [Concurrently retry an order request](QA-4.10.1-concurrently-retry-an-order-request.md#topic-4-10-1)
- [ ] <a id="topic-4-10-2"></a> **[4.10.2](#topic-4-10-2)** [Crash a worker after an external side effect](QA-4.10.2-crash-a-worker-after-an-external-side-effect.md#topic-4-10-2)
- [ ] <a id="topic-4-10-3"></a> **[4.10.3](#topic-4-10-3)** [Replay a signed webhook](QA-4.10.3-replay-a-signed-webhook.md#topic-4-10-3)
- [ ] <a id="topic-4-10-4"></a> **[4.10.4](#topic-4-10-4)** [Attempt cross-tenant reads and writes](QA-4.10.4-attempt-cross-tenant-reads-and-writes.md#topic-4-10-4)
- [ ] <a id="topic-4-10-5"></a> **[4.10.5](#topic-4-10-5)** [Define expected outcomes and prove them with integration tests](QA-4.10.5-define-expected-outcomes-and-prove-them-with-integration-tests.md#topic-4-10-5) ([14](#chapter-14))

<a id="chapter-5"></a>

## Chapter 5: System Design (HLD + LLD)

Metadata: baseline 2 · **P1** (rewritten)

<a id="topic-5-1"></a>

### 5.1 Framework

- [ ] <a id="topic-5-1-1"></a> **[5.1.1](#topic-5-1-1)** [Clarify functional and non-functional requirements → estimate scale → define API → data model → HLD → deep dive → bottlenecks → trade-offs → **"now it breaks" phase**](QA-5.1.1-requirements-to-failure-analysis.md#topic-5-1-1)
- [ ] <a id="topic-5-1-2"></a> **[5.1.2](#topic-5-1-2)** [Ask clarifying questions before drawing anything](QA-5.1.2-ask-clarifying-questions-before-drawing-anything.md#topic-5-1-2)

<a id="topic-5-2"></a>

### 5.2 Back-of-envelope estimation

- [ ] <a id="topic-5-2-1"></a> **[5.2.1](#topic-5-2-1)** [DAU → read/write QPS, peak factor, storage per year, bandwidth, cache size](QA-5.2.1-dau-to-qps-storage-bandwidth-and-cache-size.md#topic-5-2-1)
- [ ] <a id="topic-5-2-2"></a> **[5.2.2](#topic-5-2-2)** [Latency and size reference numbers; powers of two](QA-5.2.2-latency-size-reference-numbers-and-powers-of-two.md#topic-5-2-2)

<a id="topic-5-3"></a>

### 5.3 System building blocks and trade-offs

- [ ] <a id="topic-5-3-1"></a> **[5.3.1](#topic-5-3-1)** [L4 vs L7 load balancers and balancing algorithms](QA-5.3.1-l4-vs-l7-load-balancers-and-balancing-algorithms.md#topic-5-3-1)
- [ ] <a id="topic-5-3-2"></a> **[5.3.2](#topic-5-3-2)** [Reverse proxy](QA-5.3.2-reverse-proxy.md#topic-5-3-2)
- [ ] <a id="topic-5-3-3"></a> **[5.3.3](#topic-5-3-3)** [API gateway](QA-5.3.3-api-gateway.md#topic-5-3-3)
- [ ] <a id="topic-5-3-4"></a> **[5.3.4](#topic-5-3-4)** [Caching layers, eviction, and invalidation](QA-5.3.4-caching-layers-eviction-and-invalidation.md#topic-5-3-4)
- [ ] <a id="topic-5-3-5"></a> **[5.3.5](#topic-5-3-5)** [Content delivery network (CDN)](QA-5.3.5-content-delivery-network-cdn.md#topic-5-3-5)
- [ ] <a id="topic-5-3-6"></a> **[5.3.6](#topic-5-3-6)** [Replication](QA-5.3.6-replication.md#topic-5-3-6)
- [ ] <a id="topic-5-3-7"></a> **[5.3.7](#topic-5-3-7)** [Sharding and partitioning](QA-5.3.7-sharding-and-partitioning.md#topic-5-3-7)
- [ ] <a id="topic-5-3-8"></a> **[5.3.8](#topic-5-3-8)** [Indexing](QA-5.3.8-indexing.md#topic-5-3-8)
- [ ] <a id="topic-5-3-9"></a> **[5.3.9](#topic-5-3-9)** [Consistency models and CAP](QA-5.3.9-consistency-models-and-cap.md#topic-5-3-9)
- [ ] <a id="topic-5-3-10"></a> **[5.3.10](#topic-5-3-10)** [RabbitMQ vs Kafka vs SQS](QA-5.3.10-rabbitmq-vs-kafka-vs-sqs.md#topic-5-3-10)
- [ ] <a id="topic-5-3-11"></a> **[5.3.11](#topic-5-3-11)** [Queue/stream ordering, acknowledgement, redelivery, and DLQ](QA-5.3.11-queue-stream-ordering-acknowledgement-redelivery-and-dlq.md#topic-5-3-11)
- [ ] <a id="topic-5-3-12"></a> **[5.3.12](#topic-5-3-12)** [Polling, SSE, and WebSocket](QA-5.3.12-polling-sse-and-websocket.md#topic-5-3-12)
- [ ] <a id="topic-5-3-13"></a> **[5.3.13](#topic-5-3-13)** [Blob storage](QA-5.3.13-blob-storage.md#topic-5-3-13)
- [ ] <a id="topic-5-3-14"></a> **[5.3.14](#topic-5-3-14)** [Inverted-index search (concept)](QA-5.3.14-inverted-index-search-concept.md#topic-5-3-14)
- [ ] <a id="topic-5-3-15"></a> **[5.3.15](#topic-5-3-15)** [Token bucket rate limiting](QA-5.3.15-token-bucket-rate-limiting.md#topic-5-3-15)
- [ ] <a id="topic-5-3-16"></a> **[5.3.16](#topic-5-3-16)** [Leaky bucket rate limiting](QA-5.3.16-leaky-bucket-rate-limiting.md#topic-5-3-16)
- [ ] <a id="topic-5-3-17"></a> **[5.3.17](#topic-5-3-17)** [Sliding-window rate limiting](QA-5.3.17-sliding-window-rate-limiting.md#topic-5-3-17)
- [ ] <a id="topic-5-3-18"></a> **[5.3.18](#topic-5-3-18)** [ID generation](QA-5.3.18-id-generation.md#topic-5-3-18)
- [ ] <a id="topic-5-3-19"></a> **[5.3.19](#topic-5-3-19)** [Consistent hashing](QA-5.3.19-consistent-hashing.md#topic-5-3-19)
- [ ] <a id="topic-5-3-20"></a> **[5.3.20](#topic-5-3-20)** [Bloom filter](QA-5.3.20-bloom-filter.md#topic-5-3-20)
- [ ] <a id="topic-5-3-21"></a> **[5.3.21](#topic-5-3-21)** [Distributed locks](QA-5.3.21-distributed-locks.md#topic-5-3-21)

<a id="topic-5-4"></a>

### 5.4 Reliability patterns

- [ ] <a id="topic-5-4-1"></a> **[5.4.1](#topic-5-4-1)** [Idempotent consumers and idempotency keys](QA-5.4.1-idempotent-consumers-and-idempotency-keys.md#topic-5-4-1)
- [ ] <a id="topic-5-4-2"></a> **[5.4.2](#topic-5-4-2)** [Deduplication and webhook duplicate handling](QA-5.4.2-deduplication-and-webhook-duplicate-handling.md#topic-5-4-2)
- [ ] <a id="topic-5-4-3"></a> **[5.4.3](#topic-5-4-3)** [Outbox pattern and enqueue-before-commit race](QA-5.4.3-outbox-pattern-and-enqueue-before-commit-race.md#topic-5-4-3)
- [ ] <a id="topic-5-4-4"></a> **[5.4.4](#topic-5-4-4)** [Closing the gap between job success and acknowledgement](QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md#topic-5-4-4)
- [ ] <a id="topic-5-4-5"></a> **[5.4.5](#topic-5-4-5)** [Retries with backoff and jitter](QA-5.4.5-retries-with-backoff-and-jitter.md#topic-5-4-5)
- [ ] <a id="topic-5-4-6"></a> **[5.4.6](#topic-5-4-6)** [Timeouts](QA-5.4.6-timeouts.md#topic-5-4-6)
- [ ] <a id="topic-5-4-7"></a> **[5.4.7](#topic-5-4-7)** [Circuit breaker](QA-5.4.7-circuit-breaker.md#topic-5-4-7)
- [ ] <a id="topic-5-4-8"></a> **[5.4.8](#topic-5-4-8)** [Saga and compensation (concept)](QA-5.4.8-saga-and-compensation-concept.md#topic-5-4-8)
- [ ] <a id="topic-5-4-9"></a> **[5.4.9](#topic-5-4-9)** [Unique constraints, row locks, and optimistic locking for concurrent registrations](QA-5.4.9-unique-constraints-row-locks-and-optimistic-locking-for-concurrent-registrations.md#topic-5-4-9)
- [ ] <a id="topic-5-4-10"></a> **[5.4.10](#topic-5-4-10)** [Monolith-to-microservices migration: strangler pattern and shared-data dependencies](QA-5.4.10-monolith-to-microservices-migration-strangler-pattern-and-shared-data-dependencies.md#topic-5-4-10)

<a id="topic-5-5"></a>

### 5.5 Design catalogue

- [ ] <a id="topic-5-5-1"></a> **[5.5.1](#topic-5-5-1)** [Tier 1 (first): URL shortener](QA-5.5.1-url-shortener.md#topic-5-5-1)
- [ ] <a id="topic-5-5-2"></a> **[5.5.2](#topic-5-5-2)** [Tier 1 (first): rate limiter](QA-5.5.2-rate-limiter.md#topic-5-5-2)
- [ ] <a id="topic-5-5-3"></a> **[5.5.3](#topic-5-5-3)** [Tier 1 (first): notification service (email/SMS with retries and dedupe)](QA-5.5.3-notification-service.md#topic-5-5-3)
- [ ] <a id="topic-5-5-4"></a> **[5.5.4](#topic-5-5-4)** [Tier 1 (first): file upload + processing pipeline](QA-5.5.4-file-upload-and-processing-pipeline.md#topic-5-5-4)
- [ ] <a id="topic-5-5-5"></a> **[5.5.5](#topic-5-5-5)** [Tier 1 (first): job scheduler/task queue](QA-5.5.5-job-scheduler-and-task-queue.md#topic-5-5-5)
- [ ] <a id="topic-5-5-6"></a> **[5.5.6](#topic-5-5-6)** [Tier 1 (first): chat / real-time updates](QA-5.5.6-chat-and-real-time-updates.md#topic-5-5-6)
- [ ] <a id="topic-5-5-7"></a> **[5.5.7](#topic-5-5-7)** [Tier 2: payments/wallet/fund transfer (ledger, idempotency)](QA-5.5.7-payments-wallet-and-fund-transfer.md#topic-5-5-7)
- [ ] <a id="topic-5-5-8"></a> **[5.5.8](#topic-5-5-8)** [Tier 2: booking system (double booking, seat locking)](QA-5.5.8-booking-system.md#topic-5-5-8)
- [ ] <a id="topic-5-5-9"></a> **[5.5.9](#topic-5-5-9)** [Tier 2: e-commerce order flow](QA-5.5.9-e-commerce-order-flow.md#topic-5-5-9)
- [ ] <a id="topic-5-5-10"></a> **[5.5.10](#topic-5-5-10)** [Tier 2: multi-tenant SaaS](QA-5.5.10-multi-tenant-saas.md#topic-5-5-10)
- [ ] <a id="topic-5-5-11"></a> **[5.5.11](#topic-5-5-11)** [Tier 2: news feed](QA-5.5.11-news-feed.md#topic-5-5-11)
- [ ] <a id="topic-5-5-12"></a> **[5.5.12](#topic-5-5-12)** [Tier 2: autocomplete](QA-5.5.12-autocomplete.md#topic-5-5-12)
- [ ] <a id="topic-5-5-13"></a> **[5.5.13](#topic-5-5-13)** [Tier 2: unique-ID service](QA-5.5.13-unique-id-service.md#topic-5-5-13)
- [ ] <a id="topic-5-5-14"></a> **[5.5.14](#topic-5-5-14)** [Tier 2: event/analytics ingestion](QA-5.5.14-event-and-analytics-ingestion.md#topic-5-5-14)
- [ ] <a id="topic-5-5-15"></a> **[5.5.15](#topic-5-5-15)** [Tier 3 (AI/data): enterprise assistant (RAG + security + hallucination controls)](QA-5.5.15-enterprise-assistant.md#topic-5-5-15)
- [ ] <a id="topic-5-5-16"></a> **[5.5.16](#topic-5-5-16)** [Tier 3 (AI/data): high-volume chatbot (1M requests; consistent answers; caching)](QA-5.5.16-high-volume-chatbot.md#topic-5-5-16)
- [ ] <a id="topic-5-5-17"></a> **[5.5.17](#topic-5-5-17)** [Tier 3 (AI/data): document-intelligence pipeline](QA-5.5.17-document-intelligence-pipeline.md#topic-5-5-17)
- [ ] <a id="topic-5-5-18"></a> **[5.5.18](#topic-5-5-18)** [Tier 3 (AI/data): voice-agent platform](QA-5.5.18-voice-agent-platform.md#topic-5-5-18)
- [ ] <a id="topic-5-5-19"></a> **[5.5.19](#topic-5-5-19)** [Tier 3 (AI/data): agent workflow engine](QA-5.5.19-agent-workflow-engine.md#topic-5-5-19)
- [ ] <a id="topic-5-5-20"></a> **[5.5.20](#topic-5-5-20)** [Tier 3 (AI/data): end-to-end data pipeline](QA-5.5.20-end-to-end-data-pipeline.md#topic-5-5-20)

<a id="topic-5-6"></a>

### 5.6 Low-level design and OOP

- [ ] <a id="topic-5-6-1"></a> **[5.6.1](#topic-5-6-1)** [SOLID](QA-5.6.1-solid.md#topic-5-6-1)
- [ ] <a id="topic-5-6-2"></a> **[5.6.2](#topic-5-6-2)** [Composition vs inheritance](QA-5.6.2-composition-vs-inheritance.md#topic-5-6-2)
- [ ] <a id="topic-5-6-3"></a> **[5.6.3](#topic-5-6-3)** [Strategy pattern](QA-5.6.3-strategy-pattern.md#topic-5-6-3)
- [ ] <a id="topic-5-6-4"></a> **[5.6.4](#topic-5-6-4)** [Factory pattern](QA-5.6.4-factory-pattern.md#topic-5-6-4)
- [ ] <a id="topic-5-6-5"></a> **[5.6.5](#topic-5-6-5)** [Observer pattern](QA-5.6.5-observer-pattern.md#topic-5-6-5)
- [ ] <a id="topic-5-6-6"></a> **[5.6.6](#topic-5-6-6)** [State pattern](QA-5.6.6-state-pattern.md#topic-5-6-6)
- [ ] <a id="topic-5-6-7"></a> **[5.6.7](#topic-5-6-7)** [Thread-safety basics](QA-5.6.7-thread-safety-basics.md#topic-5-6-7)
- [ ] <a id="topic-5-6-8"></a> **[5.6.8](#topic-5-6-8)** [Code a parking lot from scratch](QA-5.6.8-parking-lot-from-scratch.md#topic-5-6-8)
- [ ] <a id="topic-5-6-9"></a> **[5.6.9](#topic-5-6-9)** [Code an LRU cache from scratch](QA-5.6.9-lru-cache-from-scratch.md#topic-5-6-9)
- [ ] <a id="topic-5-6-10"></a> **[5.6.10](#topic-5-6-10)** [Code a rate limiter from scratch](QA-5.6.10-rate-limiter-from-scratch.md#topic-5-6-10)
- [ ] <a id="topic-5-6-11"></a> **[5.6.11](#topic-5-6-11)** [Code a Splitwise ledger from scratch](QA-5.6.11-splitwise-ledger-from-scratch.md#topic-5-6-11)
- [ ] <a id="topic-5-6-12"></a> **[5.6.12](#topic-5-6-12)** [Code BookMyShow LLD from scratch](QA-5.6.12-bookmyshow-lld-from-scratch.md#topic-5-6-12)

<a id="topic-5-7"></a>

### 5.7 Non-functional design lenses

- [ ] <a id="topic-5-7-1"></a> **[5.7.1](#topic-5-7-1)** [End every design with security and multi-tenancy considerations](QA-5.7.1-security-and-multi-tenancy-design-review.md#topic-5-7-1)
- [ ] <a id="topic-5-7-2"></a> **[5.7.2](#topic-5-7-2)** [Observability](QA-5.7.2-observability.md#topic-5-7-2)
- [ ] <a id="topic-5-7-3"></a> **[5.7.3](#topic-5-7-3)** [Cost](QA-5.7.3-cost.md#topic-5-7-3)
- [ ] <a id="topic-5-7-4"></a> **[5.7.4](#topic-5-7-4)** [Reliability and SLOs](QA-5.7.4-reliability-and-slos.md#topic-5-7-4)

<a id="topic-5-8"></a>

### 5.8 Defending your own systems

- [ ] <a id="topic-5-8-1"></a> **[5.8.1](#topic-5-8-1)** Draw Staffmind from memory
- [ ] <a id="topic-5-8-2"></a> **[5.8.2](#topic-5-8-2)** Draw Founder's Lab from memory
- [ ] <a id="topic-5-8-3"></a> **[5.8.3](#topic-5-8-3)** Draw StructureIQ from memory
- [ ] <a id="topic-5-8-4"></a> **[5.8.4](#topic-5-8-4)** Scale each system 10x
- [ ] <a id="topic-5-8-5"></a> **[5.8.5](#topic-5-8-5)** List failure modes and explain what you would change

<a id="topic-5-9"></a>

### 5.9 Practice protocol

- [ ] <a id="topic-5-9-1"></a> **[5.9.1](#topic-5-9-1)** 45 min timed
- [ ] <a id="topic-5-9-2"></a> **[5.9.2](#topic-5-9-2)** speak aloud
- [ ] <a id="topic-5-9-3"></a> **[5.9.3](#topic-5-9-3)** draw on paper/Excalidraw
- [ ] <a id="topic-5-9-4"></a> **[5.9.4](#topic-5-9-4)** record
- [ ] <a id="topic-5-9-5"></a> **[5.9.5](#topic-5-9-5)** compare with a reference
- [ ] <a id="topic-5-9-6"></a> **[5.9.6](#topic-5-9-6)** weekly mock

<a id="topic-5-10"></a>

### 5.10 Distributed-systems depth

- [ ] <a id="topic-5-10-1"></a> **[5.10.1](#topic-5-10-1)** [Linearizability vs serializability](QA-5.10.1-linearizability-vs-serializability.md#topic-5-10-1)
- [ ] <a id="topic-5-10-2"></a> **[5.10.2](#topic-5-10-2)** [Eventual, causal, and session consistency](QA-5.10.2-eventual-causal-and-session-consistency.md#topic-5-10-2)
- [ ] <a id="topic-5-10-3"></a> **[5.10.3](#topic-5-10-3)** [Replication/quorum trade-offs and network-partition behavior](QA-5.10.3-replication-quorums-and-partitions.md#topic-5-10-3)
- [ ] <a id="topic-5-10-4"></a> **[5.10.4](#topic-5-10-4)** [Leader election and consensus fundamentals](QA-5.10.4-leader-election-and-consensus.md#topic-5-10-4)
- [ ] <a id="topic-5-10-5"></a> **[5.10.5](#topic-5-10-5)** [Distinguish leader election from safety of subsequent writes](QA-5.10.5-leader-election-vs-write-safety.md#topic-5-10-5)
- [ ] <a id="topic-5-10-6"></a> **[5.10.6](#topic-5-10-6)** [Trace a small consensus log example without requiring a production consensus implementation](QA-5.10.6-small-consensus-log-trace.md#topic-5-10-6)
- [ ] <a id="topic-5-10-7"></a> **[5.10.7](#topic-5-10-7)** [Physical vs logical clocks](QA-5.10.7-physical-vs-logical-clocks.md#topic-5-10-7)
- [ ] <a id="topic-5-10-8"></a> **[5.10.8](#topic-5-10-8)** [Ordering scope and duplicate/out-of-order events](QA-5.10.8-ordering-scope-and-event-delivery.md#topic-5-10-8)
- [ ] <a id="topic-5-10-9"></a> **[5.10.9](#topic-5-10-9)** [Leases and fencing tokens](QA-5.10.9-leases-and-fencing-tokens.md#topic-5-10-9)
- [ ] <a id="topic-5-10-10"></a> **[5.10.10](#topic-5-10-10)** [Why a distributed lock alone cannot make every side effect safe](QA-5.10.10-limits-of-distributed-lock-side-effect-safety.md#topic-5-10-10)
- [ ] <a id="topic-5-10-11"></a> **[5.10.11](#topic-5-10-11)** [Trace commit, publish, consume, and acknowledgement crash boundaries](QA-5.10.11-commit-publish-consume-ack-crash-boundaries.md#topic-5-10-11)
- [ ] <a id="topic-5-10-12"></a> **[5.10.12](#topic-5-10-12)** [Define guarantees at each boundary and how reconciliation repairs uncertain outcomes](QA-5.10.12-boundary-guarantees-and-reconciliation.md#topic-5-10-12)

<a id="topic-5-11"></a>

### 5.11 Architectural judgment

- [ ] <a id="topic-5-11-1"></a> **[5.11.1](#topic-5-11-1)** [define business invariants and consistency boundaries](QA-5.11.1-business-invariants-and-consistency-boundaries.md#topic-5-11-1)
- [ ] <a id="topic-5-11-2"></a> **[5.11.2](#topic-5-11-2)** [start with the smallest design that satisfies requirements](QA-5.11.2-smallest-design-that-satisfies-requirements.md#topic-5-11-2)
- [ ] <a id="topic-5-11-3"></a> **[5.11.3](#topic-5-11-3)** [justify every queue/cache/service split with a requirement or measurement](QA-5.11.3-justify-queues-caches-and-service-splits.md#topic-5-11-3)
- [ ] <a id="topic-5-11-4"></a> **[5.11.4](#topic-5-11-4)** [write a migration path when constraints change](QA-5.11.4-migration-path-when-constraints-change.md#topic-5-11-4)

<a id="topic-5-12"></a>

### 5.12 Scenario precision

- [ ] <a id="topic-5-12-1"></a> **[5.12.1](#topic-5-12-1)** [give scale a time unit, peak factor, payload distribution, concurrency, and read/write mix](QA-5.12.1-scale-time-peaks-payloads-concurrency-and-mix.md#topic-5-12-1)
- [ ] <a id="topic-5-12-2"></a> **[5.12.2](#topic-5-12-2)** [replace vague scale claims such as "1M requests" with explicit assumptions in each exercise](QA-5.12.2-replace-vague-scale-claims-with-explicit-assumptions.md#topic-5-12-2)

<a id="chapter-6"></a>

## Chapter 6: Scenario Debugging, Observability, Cost and Evaluation

Metadata: **P0** (your most-faced interview format)

*Code-level API debugging is already strong; this section is about **diagnosing out loud from a symptom with no code**.*

<a id="topic-6-1"></a>

### 6.1 Answer shape (use for every scenario)

- [ ] <a id="topic-6-1-1"></a> **[6.1.1](#topic-6-1-1)** [Structure a scenario debugging answer](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1) — classify (availability / latency / cost / quality) → scope (who, what, since when) → what changed → a first check that splits the problem → ranked hypotheses → mitigate (rollback, flag, scale) → verify → root-cause fix → prevent (tests, alerts, runbook) → communicate
- [ ] <a id="topic-6-1-2"></a> **[6.1.2](#topic-6-1-2)** [Rule-out questions](QA-6.1.2-rule-out-questions.md#topic-6-1-2) — each check eliminates a class of cause
- [ ] <a id="topic-6-1-3"></a> **[6.1.3](#topic-6-1-3)** [Measure latency percentiles](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) — p50, p95, p99, and timely success

<a id="topic-6-2"></a>

### 6.2 Twist drills

- [ ] <a id="topic-6-2-1"></a> **[6.2.1](#topic-6-2-1)** [Change one fact and answer again](QA-6.2.1-change-one-fact-and-answer-again.md#topic-6-2-1)
- [ ] <a id="topic-6-2-2"></a> **[6.2.2](#topic-6-2-2)** [Destructive migration](QA-6.2.2-destructive-migration.md#topic-6-2-2)
- [ ] <a id="topic-6-2-3"></a> **[6.2.3](#topic-6-2-3)** [Incident at 3 a.m.](QA-6.2.3-incident-at-3-a-m.md#topic-6-2-3)
- [ ] <a id="topic-6-2-4"></a> **[6.2.4](#topic-6-2-4)** [No rollback possible](QA-6.2.4-no-rollback-possible.md#topic-6-2-4)
- [ ] <a id="topic-6-2-5"></a> **[6.2.5](#topic-6-2-5)** [Flat error rate despite the symptom](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5)

<a id="topic-6-3"></a>

### 6.3 Scenario card bank (card = symptom, first check, hypotheses, mitigation, fix, prevention)

- [ ] <a id="topic-6-3-1"></a> **[6.3.1](#topic-6-3-1)** Backend/system — [Emails queued but not delivered](QA-6.3.1-emails-queued-but-not-delivered.md#topic-6-3-1)
- [ ] <a id="topic-6-3-2"></a> **[6.3.2](#topic-6-3-2)** Backend/system — [Same email twice](QA-6.3.2-same-email-twice.md#topic-6-3-2)
- [ ] <a id="topic-6-3-3"></a> **[6.3.3](#topic-6-3-3)** Backend/system — [p99 rises from 300 ms to 4 seconds after deploy](QA-6.3.3-p99-300-ms-to-4-s-after-deploy.md#topic-6-3-3)
- [ ] <a id="topic-6-3-4"></a> **[6.3.4](#topic-6-3-4)** Backend/system — [Enqueue before commit](QA-6.3.4-enqueue-before-commit.md#topic-6-3-4)
- [ ] <a id="topic-6-3-5"></a> **[6.3.5](#topic-6-3-5)** Backend/system — [Webhook retries](QA-6.3.5-webhook-retries.md#topic-6-3-5)
- [ ] <a id="topic-6-3-6"></a> **[6.3.6](#topic-6-3-6)** Backend/system — [Database CPU at 96%](QA-6.3.6-database-cpu-at-96-percent.md#topic-6-3-6)
- [ ] <a id="topic-6-3-7"></a> **[6.3.7](#topic-6-3-7)** Backend/system — [Connection pool exhaustion](QA-6.3.7-connection-pool-exhaustion.md#topic-6-3-7)
- [ ] <a id="topic-6-3-8"></a> **[6.3.8](#topic-6-3-8)** Backend/system — [Worker memory growth](QA-6.3.8-worker-memory-growth.md#topic-6-3-8)
- [ ] <a id="topic-6-3-9"></a> **[6.3.9](#topic-6-3-9)** Backend/system — [Third-party outage](QA-6.3.9-third-party-outage.md#topic-6-3-9)
- [ ] <a id="topic-6-3-10"></a> **[6.3.10](#topic-6-3-10)** Backend/system — [Cache stampede](QA-6.3.10-cache-stampede.md#topic-6-3-10)
- [ ] <a id="topic-6-3-11"></a> **[6.3.11](#topic-6-3-11)** Backend/system — [Deadlocks](QA-6.3.11-deadlocks.md#topic-6-3-11)
- [ ] <a id="topic-6-3-12"></a> **[6.3.12](#topic-6-3-12)** Backend/system — [Migration locking a table](QA-6.3.12-migration-locking-a-table.md#topic-6-3-12)
- [ ] <a id="topic-6-3-13"></a> **[6.3.13](#topic-6-3-13)** Backend/system — [Acknowledgement gap](QA-6.3.13-acknowledgement-gap.md#topic-6-3-13)
- [ ] <a id="topic-6-3-14"></a> **[6.3.14](#topic-6-3-14)** Backend/system — [Concurrent registration race](QA-6.3.14-concurrent-registration-race.md#topic-6-3-14)
- [ ] <a id="topic-6-3-15"></a> **[6.3.15](#topic-6-3-15)** Backend/system — [Celery beat running twice](QA-6.3.15-celery-beat-running-twice.md#topic-6-3-15)
- [ ] <a id="topic-6-3-16"></a> **[6.3.16](#topic-6-3-16)** Backend/system — [Disk and log growth](QA-6.3.16-disk-and-log-growth.md#topic-6-3-16)
- [ ] <a id="topic-6-3-17"></a> **[6.3.17](#topic-6-3-17)** Backend/system — [Safe rollback](QA-6.3.17-safe-rollback.md#topic-6-3-17)
- [ ] <a id="topic-6-3-18"></a> **[6.3.18](#topic-6-3-18)** AI — [RAG finds the right passages but answers incorrectly](QA-6.3.18-rag-right-chunks-wrong-answer.md#topic-6-3-18)
- [ ] <a id="topic-6-3-19"></a> **[6.3.19](#topic-6-3-19)** AI — [RAG is missing information](QA-6.3.19-rag-missing-information.md#topic-6-3-19)
- [ ] <a id="topic-6-3-20"></a> **[6.3.20](#topic-6-3-20)** AI — [Agent loops](QA-6.3.20-agent-loops.md#topic-6-3-20)
- [ ] <a id="topic-6-3-21"></a> **[6.3.21](#topic-6-3-21)** AI — [Planner agent makes cost 10x higher](QA-6.3.21-planner-agent-cost-increases-tenfold.md#topic-6-3-21)
- [ ] <a id="topic-6-3-22"></a> **[6.3.22](#topic-6-3-22)** AI — [Hallucination in production](QA-6.3.22-hallucination-in-production.md#topic-6-3-22)
- [ ] <a id="topic-6-3-23"></a> **[6.3.23](#topic-6-3-23)** AI — [LLM latency spike](QA-6.3.23-llm-latency-spike.md#topic-6-3-23)
- [ ] <a id="topic-6-3-24"></a> **[6.3.24](#topic-6-3-24)** AI — [Prompt-injection incident](QA-6.3.24-prompt-injection-incident.md#topic-6-3-24)
- [ ] <a id="topic-6-3-25"></a> **[6.3.25](#topic-6-3-25)** AI — [Evaluation regression after a prompt or model change](QA-6.3.25-eval-regression-after-prompt-model-change.md#topic-6-3-25)
- [ ] <a id="topic-6-3-26"></a> **[6.3.26](#topic-6-3-26)** AI — [Model API returns HTTP 429](QA-6.3.26-llm-api-429-rate-limits.md#topic-6-3-26)
- [ ] <a id="topic-6-3-27"></a> **[6.3.27](#topic-6-3-27)** AI — [Context window overflow](QA-6.3.27-context-window-overflow.md#topic-6-3-27)
- [ ] <a id="topic-6-3-28"></a> **[6.3.28](#topic-6-3-28)** AI — [Stale vector index](QA-6.3.28-stale-vector-index.md#topic-6-3-28)
- [ ] <a id="topic-6-3-29"></a> **[6.3.29](#topic-6-3-29)** AI — [Inconsistent answers to similar questions](QA-6.3.29-inconsistent-answers-to-similar-questions.md#topic-6-3-29)
- [ ] <a id="topic-6-3-30"></a> **[6.3.30](#topic-6-3-30)** AI — [Tool-call and schema failures](QA-6.3.30-tool-call-schema-failures.md#topic-6-3-30)
- [ ] <a id="topic-6-3-31"></a> **[6.3.31](#topic-6-3-31)** Your own — [Your debugging stories from project evidence](QA-6.3.31-your-project-debugging-stories.md#topic-6-3-31) — three-day rescue, N+1, 167-page PDF, and hallucinated variants

<a id="topic-6-4"></a>

### 6.4 RAG/agent debugging template

- [ ] <a id="topic-6-4-1"></a> **[6.4.1](#topic-6-4-1)** [Trace retrieval and generation](QA-6.4.1-trace-retrieval-and-generation.md#topic-6-4-1) — candidate passages, final context, and answer claims
- [ ] <a id="topic-6-4-2"></a> **[6.4.2](#topic-6-4-2)** [Diagnose low context recall](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2) — chunking, top-k, reranking, filters, stale indexes, and multi-hop retrieval
- [ ] <a id="topic-6-4-3"></a> **[6.4.3](#topic-6-4-3)** [Diagnose low faithfulness with adequate recall](QA-6.4.3-diagnose-low-faithfulness.md#topic-6-4-3) — context position, noise, conflicts, grounding instructions, and model priors
- [ ] <a id="topic-6-4-4"></a> **[6.4.4](#topic-6-4-4)** [Audit the reference answer and judge](QA-6.4.4-audit-the-reference-answer-and-judge.md#topic-6-4-4) — completeness, reference versions, and human review
- [ ] <a id="topic-6-4-5"></a> **[6.4.5](#topic-6-4-5)** [Add the failing case to a regression set](QA-6.4.5-add-a-regression-case.md#topic-6-4-5)

<a id="topic-6-5"></a>

### 6.5 Observability

- [ ] <a id="topic-6-5-1"></a> **[6.5.1](#topic-6-5-1)** [Logs, metrics, traces, and correlation](QA-6.5.1-logs-metrics-traces-and-correlation.md#topic-6-5-1)
- [ ] <a id="topic-6-5-2"></a> **[6.5.2](#topic-6-5-2)** [Structured logging](QA-6.5.2-structured-logging.md#topic-6-5-2)
- [ ] <a id="topic-6-5-3"></a> **[6.5.3](#topic-6-5-3)** [Histograms and percentiles](QA-6.5.3-histograms-and-percentiles.md#topic-6-5-3)
- [ ] <a id="topic-6-5-4"></a> **[6.5.4](#topic-6-5-4)** [Cardinality cost](QA-6.5.4-cardinality-cost.md#topic-6-5-4)
- [ ] <a id="topic-6-5-5"></a> **[6.5.5](#topic-6-5-5)** [RED vs USE](QA-6.5.5-red-vs-use.md#topic-6-5-5)
- [ ] <a id="topic-6-5-6"></a> **[6.5.6](#topic-6-5-6)** [Golden signals](QA-6.5.6-golden-signals.md#topic-6-5-6)
- [ ] <a id="topic-6-5-7"></a> **[6.5.7](#topic-6-5-7)** [Tracing and sampling](QA-6.5.7-tracing-and-sampling.md#topic-6-5-7)
- [ ] <a id="topic-6-5-8"></a> **[6.5.8](#topic-6-5-8)** [OpenTelemetry](QA-6.5.8-opentelemetry.md#topic-6-5-8)
- [ ] <a id="topic-6-5-9"></a> **[6.5.9](#topic-6-5-9)** [SLI, SLO, and error budget](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9)
- [ ] <a id="topic-6-5-10"></a> **[6.5.10](#topic-6-5-10)** [Burn-rate alerts](QA-6.5.10-burn-rate-alerts.md#topic-6-5-10)
- [ ] <a id="topic-6-5-11"></a> **[6.5.11](#topic-6-5-11)** [Runbooks](QA-6.5.11-runbooks.md#topic-6-5-11)
- [ ] <a id="topic-6-5-12"></a> **[6.5.12](#topic-6-5-12)** [Health checks](QA-6.5.12-health-checks.md#topic-6-5-12)
- [ ] <a id="topic-6-5-13"></a> **[6.5.13](#topic-6-5-13)** [Python stack: logging/structlog, Prometheus, OTel, Sentry, Grafana/Loki](QA-6.5.13-python-observability-stack.md#topic-6-5-13)

<a id="topic-6-6"></a>

### 6.6 Evaluation fundamentals

- [ ] <a id="topic-6-6-1"></a> **[6.6.1](#topic-6-6-1)** [Offline vs online evaluation](QA-6.6.1-offline-vs-online-evaluation.md#topic-6-6-1)
- [ ] <a id="topic-6-6-2"></a> **[6.6.2](#topic-6-6-2)** [Retrieval metrics: context recall/precision and MRR](QA-6.6.2-retrieval-metrics.md#topic-6-6-2)
- [ ] <a id="topic-6-6-3"></a> **[6.6.3](#topic-6-6-3)** [Generation metrics: faithfulness, completeness, and relevance](QA-6.6.3-generation-metrics.md#topic-6-6-3)
- [ ] <a id="topic-6-6-4"></a> **[6.6.4](#topic-6-6-4)** [Agent metrics: task success, tool accuracy, and steps](QA-6.6.4-agent-metrics.md#topic-6-6-4)
- [ ] <a id="topic-6-6-5"></a> **[6.6.5](#topic-6-6-5)** [LLM-as-judge limits](QA-6.6.5-llm-as-judge-limits.md#topic-6-6-5) — calibrate against humans and inspect missed failures
- [ ] <a id="topic-6-6-6"></a> **[6.6.6](#topic-6-6-6)** [Gating prompt and model changes](QA-6.6.6-gating-prompt-and-model-changes.md#topic-6-6-6)
- [ ] <a id="topic-6-6-7"></a> **[6.6.7](#topic-6-6-7)** [Drift](QA-6.6.7-drift.md#topic-6-6-7)

<a id="topic-6-7"></a>

### 6.7 Backend and LLM cost optimization

- [ ] <a id="topic-6-7-1"></a> **[6.7.1](#topic-6-7-1)** [Backend cost: compute, DB, egress, log/metric volume](QA-6.7.1-backend-cost.md#topic-6-7-1)
- [ ] <a id="topic-6-7-2"></a> **[6.7.2](#topic-6-7-2)** [Rightsizing and caching](QA-6.7.2-rightsizing-and-caching.md#topic-6-7-2)
- [ ] <a id="topic-6-7-3"></a> **[6.7.3](#topic-6-7-3)** [Measure input/output tokens per call and cost per workflow](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3)
- [ ] <a id="topic-6-7-4"></a> **[6.7.4](#topic-6-7-4)** [Prompt caching](QA-6.7.4-prompt-caching.md#topic-6-7-4)
- [ ] <a id="topic-6-7-5"></a> **[6.7.5](#topic-6-7-5)** [Model routing](QA-6.7.5-model-routing.md#topic-6-7-5)
- [ ] <a id="topic-6-7-6"></a> **[6.7.6](#topic-6-7-6)** [Context trimming and reranking](QA-6.7.6-context-trimming-and-reranking.md#topic-6-7-6)
- [ ] <a id="topic-6-7-7"></a> **[6.7.7](#topic-6-7-7)** [Semantic caching](QA-6.7.7-semantic-caching.md#topic-6-7-7)
- [ ] <a id="topic-6-7-8"></a> **[6.7.8](#topic-6-7-8)** [Batch APIs](QA-6.7.8-batch-apis.md#topic-6-7-8)
- [ ] <a id="topic-6-7-9"></a> **[6.7.9](#topic-6-7-9)** [Agent step and token caps](QA-6.7.9-agent-step-and-token-caps.md#topic-6-7-9)
- [ ] <a id="topic-6-7-10"></a> **[6.7.10](#topic-6-7-10)** [Explain optimization trade-offs and check live pricing](QA-6.7.10-optimization-trade-offs-and-live-pricing.md#topic-6-7-10)

<a id="topic-6-8"></a>

### 6.8 Observability and debugging drills

- [ ] <a id="topic-6-8-1"></a> **[6.8.1](#topic-6-8-1)** [Instrument one FastAPI or Django app](QA-6.8.1-instrument-a-fastapi-app.md#topic-6-8-1)
- [ ] <a id="topic-6-8-2"></a> **[6.8.2](#topic-6-8-2)** [Instrument one RAG or LangGraph app](QA-6.8.2-instrument-a-rag-app.md#topic-6-8-2)
- [ ] <a id="topic-6-8-3"></a> **[6.8.3](#topic-6-8-3)** [Break things on purpose in the exercise environment](QA-6.8.3-break-things-in-the-exercise-environment.md#topic-6-8-3)
- [ ] <a id="topic-6-8-4"></a> **[6.8.4](#topic-6-8-4)** [Create a public postmortems repository with 4 entries](QA-6.8.4-postmortems-repository.md#topic-6-8-4)
- [ ] <a id="topic-6-8-5"></a> **[6.8.5](#topic-6-8-5)** [Practice a 90-second spoken script: debug a slow API](QA-6.8.5-spoken-script-debug-a-slow-api.md#topic-6-8-5)
- [ ] <a id="topic-6-8-6"></a> **[6.8.6](#topic-6-8-6)** [Practice a 90-second spoken script: how would you monitor X](QA-6.8.6-spoken-script-monitor-a-service.md#topic-6-8-6)
- [ ] <a id="topic-6-8-7"></a> **[6.8.7](#topic-6-8-7)** [Practice a 90-second spoken script: cut LLM cost](QA-6.8.7-spoken-script-cut-llm-cost.md#topic-6-8-7)
- [ ] <a id="topic-6-8-8"></a> **[6.8.8](#topic-6-8-8)** [Practice a 90-second spoken script: evaluate this RAG app](QA-6.8.8-spoken-script-evaluate-rag.md#topic-6-8-8)

<a id="topic-6-9"></a>

### 6.9 Evaluation as experimentation

- [ ] <a id="topic-6-9-1"></a> **[6.9.1](#topic-6-9-1)** [Define user tasks and failure categories; construct representative, versioned datasets with answerable, unanswerable, conflicting, stale, adversarial, and permission-sensitive examples](QA-6.9.1-representative-versioned-evaluation-datasets.md#topic-6-9-1)
- [ ] <a id="topic-6-9-2"></a> **[6.9.2](#topic-6-9-2)** [Separate development/tuning and held-out sets; prevent source/answer leakage; document annotation rules, disagreements, and dataset limitations](QA-6.9.2-held-out-sets-leakage-and-annotation.md#topic-6-9-2)
- [ ] <a id="topic-6-9-3"></a> **[6.9.3](#topic-6-9-3)** [Compare a baseline and one controlled change; inspect per-category errors, sample size, variability, and confidence intervals rather than only an aggregate score](QA-6.9.3-controlled-paired-evaluation.md#topic-6-9-3)
- [ ] <a id="topic-6-9-4"></a> **[6.9.4](#topic-6-9-4)** [Calibrate automated judges against human labels; test judge bias and disagreement; define quality/security/cost/latency release gates and rollback conditions](QA-6.9.4-judge-calibration-release-and-rollback.md#topic-6-9-4)
- [ ] <a id="topic-6-9-5"></a> **[6.9.5](#topic-6-9-5)** [Evaluate retrieval, generation, tool selection, tool arguments, side effects, and whole-task success separately; connect production feedback to reviewed regression cases](QA-6.9.5-stage-evaluation-and-production-regressions.md#topic-6-9-5)

<a id="topic-6-10"></a>

### 6.10 Operational drills

- [ ] <a id="topic-6-10-1"></a> **[6.10.1](#topic-6-10-1)** [Model-provider outage](QA-6.10.1-model-provider-outage.md#topic-6-10-1)
- [ ] <a id="topic-6-10-2"></a> **[6.10.2](#topic-6-10-2)** [Partial stream failure](QA-6.10.2-partial-stream-failure.md#topic-6-10-2)
- [ ] <a id="topic-6-10-3"></a> **[6.10.3](#topic-6-10-3)** [Retry storm](QA-6.10.3-retry-storm.md#topic-6-10-3)
- [ ] <a id="topic-6-10-4"></a> **[6.10.4](#topic-6-10-4)** [Growing queue age](QA-6.10.4-growing-queue-age.md#topic-6-10-4)
- [ ] <a id="topic-6-10-5"></a> **[6.10.5](#topic-6-10-5)** [Permission/index mismatch](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5)
- [ ] <a id="topic-6-10-6"></a> **[6.10.6](#topic-6-10-6)** [Poisoned source content](QA-6.10.6-poisoned-source-content.md#topic-6-10-6)
- [ ] <a id="topic-6-10-7"></a> **[6.10.7](#topic-6-10-7)** [Mitigate within defined service budgets and verify recovery](QA-6.10.7-mitigate-and-verify-recovery.md#topic-6-10-7)

<a id="topic-6-11"></a>

### 6.11 Cost accounting

- [ ] <a id="topic-6-11-1"></a> **[6.11.1](#topic-6-11-1)** [Include ingestion/re-indexing, embeddings, rerankers, failed/retried calls, tools, storage and idle capacity](QA-6.11.1-account-for-the-full-workflow-cost.md#topic-6-11-1)
- [ ] <a id="topic-6-11-2"></a> **[6.11.2](#topic-6-11-2)** [Report cost per successful task alongside quality and tail latency](QA-6.11.2-cost-per-successful-task.md#topic-6-11-2)

<a id="chapter-7"></a>

## Chapter 7: Your Projects: Stories and Metrics

Metadata: **P0**

<a id="topic-7-1"></a>

### 7.1 Metrics ledger

- [ ] <a id="topic-7-1-1"></a> **[7.1.1](#topic-7-1-1)** Maintain one table: claim, exact number, how measured, baseline, your role, evidence, and answer if challenged
- [ ] <a id="topic-7-1-2"></a> **[7.1.2](#topic-7-1-2)** List all 9 root causes from the rescue
- [ ] <a id="topic-7-1-3"></a> **[7.1.3](#topic-7-1-3)** Defend the 11 s → 2.1 s improvement
- [ ] <a id="topic-7-1-4"></a> **[7.1.4](#topic-7-1-4)** Defend 50+ migrations across 30+ tables
- [ ] <a id="topic-7-1-5"></a> **[7.1.5](#topic-7-1-5)** Explain the 167-page vs approximately 50-page result
- [ ] <a id="topic-7-1-6"></a> **[7.1.6](#topic-7-1-6)** Explain hallucinated variants and the schema plus allowlist fix
- [ ] <a id="topic-7-1-7"></a> **[7.1.7](#topic-7-1-7)** Record which model and why: OpenAI vs local
- [ ] <a id="topic-7-1-8"></a> **[7.1.8](#topic-7-1-8)** Record cost per prompt and per page
- [ ] <a id="topic-7-1-9"></a> **[7.1.9](#topic-7-1-9)** Explain whether two models were used

<a id="topic-7-2"></a>

### 7.2 Project explanations

- [ ] <a id="topic-7-2-1"></a> **[7.2.1](#topic-7-2-1)** Prepare Staffmind: 60-second, 3-minute, and deep-dive explanations
- [ ] <a id="topic-7-2-2"></a> **[7.2.2](#topic-7-2-2)** Prepare Founder's Lab: 60-second, 3-minute, and deep-dive explanations
- [ ] <a id="topic-7-2-3"></a> **[7.2.3](#topic-7-2-3)** Prepare StructureIQ: 60-second, 3-minute, and deep-dive explanations
- [ ] <a id="topic-7-2-4"></a> **[7.2.4](#topic-7-2-4)** Prepare VoiceOpsAI: 60-second, 3-minute, and deep-dive explanations
- [ ] <a id="topic-7-2-5"></a> **[7.2.5](#topic-7-2-5)** Prepare the rescue: 60-second, 3-minute, and deep-dive explanations
- [ ] <a id="topic-7-2-6"></a> **[7.2.6](#topic-7-2-6)** Draw architecture from memory; explain decisions, rejected alternatives, and what you would change
- [ ] <a id="topic-7-2-7"></a> **[7.2.7](#topic-7-2-7)** Confirm project names and resume inclusion, including StructureIQ vs StructuredIQ

<a id="topic-7-3"></a>

### 7.3 Behavioural bank

- [ ] <a id="topic-7-3-1"></a> **[7.3.1](#topic-7-3-1)** introduce yourself
- [ ] <a id="topic-7-3-2"></a> **[7.3.2](#topic-7-3-2)** service vs product company
- [ ] <a id="topic-7-3-3"></a> **[7.3.3](#topic-7-3-3)** team structure
- [ ] <a id="topic-7-3-4"></a> **[7.3.4](#topic-7-3-4)** why leaving
- [ ] <a id="topic-7-3-5"></a> **[7.3.5](#topic-7-3-5)** why this company
- [ ] <a id="topic-7-3-6"></a> **[7.3.6](#topic-7-3-6)** strengths/weaknesses
- [ ] <a id="topic-7-3-7"></a> **[7.3.7](#topic-7-3-7)** conflict
- [ ] <a id="topic-7-3-8"></a> **[7.3.8](#topic-7-3-8)** failure
- [ ] <a id="topic-7-3-9"></a> **[7.3.9](#topic-7-3-9)** ownership
- [ ] <a id="topic-7-3-10"></a> **[7.3.10](#topic-7-3-10)** deadline pressure

<a id="topic-7-4"></a>

### 7.4 Salary talking points

- [ ] <a id="topic-7-4-1"></a> **[7.4.1](#topic-7-4-1)** Explain current CTC honestly
- [ ] <a id="topic-7-4-2"></a> **[7.4.2](#topic-7-4-2)** Use forward-looking salary talking points

<a id="topic-7-5"></a>

### 7.5 Ownership evidence

- [ ] <a id="topic-7-5-1"></a> **[7.5.1](#topic-7-5-1)** One design proposal
- [ ] <a id="topic-7-5-2"></a> **[7.5.2](#topic-7-5-2)** One meaningful code-review example
- [ ] <a id="topic-7-5-3"></a> **[7.5.3](#topic-7-5-3)** One compatibility or migration decision
- [ ] <a id="topic-7-5-4"></a> **[7.5.4](#topic-7-5-4)** One incident and recovery account
- [ ] <a id="topic-7-5-5"></a> **[7.5.5](#topic-7-5-5)** One example of simplifying scope while preserving requirements

<a id="topic-7-6"></a>

### 7.6 Keep evidence honest

- [ ] <a id="topic-7-6-1"></a> **[7.6.1](#topic-7-6-1)** separate personal experiments from production work, team outcomes from your contribution, and estimates from measurements
- [ ] <a id="topic-7-6-2"></a> **[7.6.2](#topic-7-6-2)** anonymize private systems and use synthetic data in public demonstrations

<a id="chapter-8"></a>

## Chapter 8: AI / LLM Engineering

Metadata: baseline 2 · **P0/P1** · Tier A depth

*GenAI is a core target discipline. Required depth includes implementation, measurement, failure investigation, and security; resume claims receive particular scrutiny.*
*Evaluation, cost and debugging for AI live in [6](#chapter-6).*

<a id="topic-8-1"></a>

### 8.1 LLM fundamentals

- [ ] <a id="topic-8-1-1"></a> **[8.1.1](#topic-8-1-1)** [Tokens](QA-8.1.1-tokens.md#topic-8-1-1)
- [ ] <a id="topic-8-1-2"></a> **[8.1.2](#topic-8-1-2)** [Context window](QA-8.1.2-context-window.md#topic-8-1-2)
- [ ] <a id="topic-8-1-3"></a> **[8.1.3](#topic-8-1-3)** [Temperature and top-p](QA-8.1.3-temperature-and-top-p.md#topic-8-1-3)
- [ ] <a id="topic-8-1-4"></a> **[8.1.4](#topic-8-1-4)** [Embeddings](QA-8.1.4-embeddings.md#topic-8-1-4)
- [ ] <a id="topic-8-1-5"></a> **[8.1.5](#topic-8-1-5)** [Hallucination](QA-8.1.5-hallucination.md#topic-8-1-5)
- [ ] <a id="topic-8-1-6"></a> **[8.1.6](#topic-8-1-6)** [Structured output](QA-8.1.6-structured-output.md#topic-8-1-6)
- [ ] <a id="topic-8-1-7"></a> **[8.1.7](#topic-8-1-7)** [Function and tool calling](QA-8.1.7-function-and-tool-calling.md#topic-8-1-7)
- [ ] <a id="topic-8-1-8"></a> **[8.1.8](#topic-8-1-8)** [Cost and latency](QA-8.1.8-cost-and-latency.md#topic-8-1-8)

<a id="topic-8-2"></a>

### 8.2 RAG architecture

- [ ] <a id="topic-8-2-1"></a> **[8.2.1](#topic-8-2-1)** [Ingestion and chunk strategies](QA-8.2.1-ingestion-and-chunk-strategies.md#topic-8-2-1)
- [ ] <a id="topic-8-2-2"></a> **[8.2.2](#topic-8-2-2)** [Semantically coherent chunks for mixed tables, images, and audio](QA-8.2.2-coherent-multimodal-chunks.md#topic-8-2-2)
- [ ] <a id="topic-8-2-3"></a> **[8.2.3](#topic-8-2-3)** [Embeddings and cosine similarity](QA-8.2.3-embeddings-and-cosine-similarity.md#topic-8-2-3)
- [ ] <a id="topic-8-2-4"></a> **[8.2.4](#topic-8-2-4)** [Vector stores: pgvector vs Pinecone and SQL vs NoSQL vector databases](QA-8.2.4-vector-stores-pgvector-and-pinecone.md#topic-8-2-4)
- [ ] <a id="topic-8-2-5"></a> **[8.2.5](#topic-8-2-5)** [Hybrid search](QA-8.2.5-hybrid-search.md#topic-8-2-5)
- [ ] <a id="topic-8-2-6"></a> **[8.2.6](#topic-8-2-6)** [Reranking](QA-8.2.6-reranking.md#topic-8-2-6)
- [ ] <a id="topic-8-2-7"></a> **[8.2.7](#topic-8-2-7)** [Query rewriting](QA-8.2.7-query-rewriting.md#topic-8-2-7)
- [ ] <a id="topic-8-2-8"></a> **[8.2.8](#topic-8-2-8)** [10M+ document indexes: partitioning, tiered and hierarchical indexes](QA-8.2.8-large-document-indexes.md#topic-8-2-8)
- [ ] <a id="topic-8-2-9"></a> **[8.2.9](#topic-8-2-9)** [RAG vs fine-tuning vs long context](QA-8.2.9-rag-fine-tuning-and-long-context.md#topic-8-2-9)
- [ ] <a id="topic-8-2-10"></a> **[8.2.10](#topic-8-2-10)** [When not to use RAG](QA-8.2.10-when-not-to-use-rag.md#topic-8-2-10)

<a id="topic-8-3"></a>

### 8.3 Agents and orchestration

- [ ] <a id="topic-8-3-1"></a> **[8.3.1](#topic-8-3-1)** [Workflow vs agent](QA-8.3.1-workflow-vs-agent.md#topic-8-3-1)
- [ ] <a id="topic-8-3-2"></a> **[8.3.2](#topic-8-3-2)** [ReAct](QA-8.3.2-react.md#topic-8-3-2)
- [ ] <a id="topic-8-3-3"></a> **[8.3.3](#topic-8-3-3)** [Plan-and-execute](QA-8.3.3-plan-and-execute.md#topic-8-3-3)
- [ ] <a id="topic-8-3-4"></a> **[8.3.4](#topic-8-3-4)** [Router architectures](QA-8.3.4-router-architectures.md#topic-8-3-4)
- [ ] <a id="topic-8-3-5"></a> **[8.3.5](#topic-8-3-5)** [LangGraph state and checkpointing](QA-8.3.5-langgraph-state-and-checkpointing.md#topic-8-3-5)
- [ ] <a id="topic-8-3-6"></a> **[8.3.6](#topic-8-3-6)** [LangGraph human-in-the-loop and streaming](QA-8.3.6-langgraph-human-in-the-loop-and-streaming.md#topic-8-3-6)
- [ ] <a id="topic-8-3-7"></a> **[8.3.7](#topic-8-3-7)** [Tool design](QA-8.3.7-tool-design.md#topic-8-3-7)
- [ ] <a id="topic-8-3-8"></a> **[8.3.8](#topic-8-3-8)** [Guardrails](QA-8.3.8-guardrails.md#topic-8-3-8)
- [ ] <a id="topic-8-3-9"></a> **[8.3.9](#topic-8-3-9)** [Loop and budget limits](QA-8.3.9-loop-and-budget-limits.md#topic-8-3-9)
- [ ] <a id="topic-8-3-10"></a> **[8.3.10](#topic-8-3-10)** [Multi-provider and agent routing](QA-8.3.10-multi-provider-and-agent-routing.md#topic-8-3-10)
- [ ] <a id="topic-8-3-11"></a> **[8.3.11](#topic-8-3-11)** [Fallback](QA-8.3.11-fallback.md#topic-8-3-11)

<a id="topic-8-4"></a>

### 8.4 Model Context Protocol (MCP)

- [ ] <a id="topic-8-4-1"></a> **[8.4.1](#topic-8-4-1)** [What MCP is (concept)](QA-8.4.1-what-mcp-is.md#topic-8-4-1)
- [ ] <a id="topic-8-4-2"></a> **[8.4.2](#topic-8-4-2)** [MCP vs plain HTTP calls vs agent tools](QA-8.4.2-mcp-vs-http-and-agent-tools.md#topic-8-4-2)
- [ ] <a id="topic-8-4-3"></a> **[8.4.3](#topic-8-4-3)** [How an agent picks a tool from descriptions in context](QA-8.4.3-how-agents-pick-tools.md#topic-8-4-3)
- [ ] <a id="topic-8-4-4"></a> **[8.4.4](#topic-8-4-4)** [Tool poisoning as indirect prompt injection](QA-8.4.4-tool-poisoning-as-indirect-prompt-injection.md#topic-8-4-4)
- [ ] <a id="topic-8-4-5"></a> **[8.4.5](#topic-8-4-5)** [Tool allowlists and version pinning](QA-8.4.5-tool-allowlists-and-version-pinning.md#topic-8-4-5)
- [ ] <a id="topic-8-4-6"></a> **[8.4.6](#topic-8-4-6)** [Isolate privileged tools from tools that read untrusted content](QA-8.4.6-isolate-privileged-tools.md#topic-8-4-6)

<a id="topic-8-5"></a>

### 8.5 Agent memory

- [ ] <a id="topic-8-5-1"></a> **[8.5.1](#topic-8-5-1)** [Short-term memory: types and uses](QA-8.5.1-short-term-memory.md#topic-8-5-1)
- [ ] <a id="topic-8-5-2"></a> **[8.5.2](#topic-8-5-2)** [Long-term memory: types and uses](QA-8.5.2-long-term-memory.md#topic-8-5-2)
- [ ] <a id="topic-8-5-3"></a> **[8.5.3](#topic-8-5-3)** [Verify the memory taxonomy at study time](QA-8.5.3-verify-the-memory-taxonomy.md#topic-8-5-3)

<a id="topic-8-6"></a>

### 8.6 Prompting and safety

- [ ] <a id="topic-8-6-1"></a> **[8.6.1](#topic-8-6-1)** [Prompting techniques](QA-8.6.1-prompting-techniques.md#topic-8-6-1)
- [ ] <a id="topic-8-6-2"></a> **[8.6.2](#topic-8-6-2)** [Prompt injection and prevention](QA-8.6.2-prompt-injection-and-prevention.md#topic-8-6-2)
- [ ] <a id="topic-8-6-3"></a> **[8.6.3](#topic-8-6-3)** [Personally identifiable information (PII)](QA-8.6.3-personally-identifiable-information.md#topic-8-6-3)
- [ ] <a id="topic-8-6-4"></a> **[8.6.4](#topic-8-6-4)** [Output validation](QA-8.6.4-output-validation.md#topic-8-6-4)
- [ ] <a id="topic-8-6-5"></a> **[8.6.5](#topic-8-6-5)** [Consistent answers at scale: caching and determinism](QA-8.6.5-consistent-answers-caching-and-determinism.md#topic-8-6-5)
- [ ] <a id="topic-8-6-6"></a> **[8.6.6](#topic-8-6-6)** [Regulated domains such as healthcare (concept)](QA-8.6.6-regulated-domains-healthcare.md#topic-8-6-6)
- [ ] <a id="topic-8-6-7"></a> **[8.6.7](#topic-8-6-7)** [Agent payments flow (concept)](QA-8.6.7-agent-payments-flow.md#topic-8-6-7)

<a id="topic-8-7"></a>

### 8.7 Real-time voice

- [ ] <a id="topic-8-7-1"></a> **[8.7.1](#topic-8-7-1)** [STT → LLM → TTS latency budget](QA-8.7.1-stt-llm-tts-latency-budget.md#topic-8-7-1)
- [ ] <a id="topic-8-7-2"></a> **[8.7.2](#topic-8-7-2)** [Interruptions; relate these to your Staffmind/LiveKit work](QA-8.7.2-interruptions.md#topic-8-7-2)

<a id="topic-8-8"></a>

### 8.8 Take-home readiness

- [ ] <a id="topic-8-8-1"></a> **[8.8.1](#topic-8-8-1)** Build a small agent or RAG app in 1–2 days
- [ ] <a id="topic-8-8-2"></a> **[8.8.2](#topic-8-8-2)** Include tests, README, and evaluations

<a id="topic-8-9"></a>

### 8.9 Model and mathematical foundations

- [ ] <a id="topic-8-9-1"></a> **[8.9.1](#topic-8-9-1)** [Vectors, tensors, dot products, and norms](QA-8.9.1-vectors-tensors-dot-products-and-norms.md#topic-8-9-1)
- [ ] <a id="topic-8-9-2"></a> **[8.9.2](#topic-8-9-2)** [Probability and conditional probability](QA-8.9.2-probability-and-conditional-probability.md#topic-8-9-2)
- [ ] <a id="topic-8-9-3"></a> **[8.9.3](#topic-8-9-3)** [Entropy and cross-entropy](QA-8.9.3-entropy-and-cross-entropy.md#topic-8-9-3)
- [ ] <a id="topic-8-9-4"></a> **[8.9.4](#topic-8-9-4)** [Gradients and basic statistical estimation](QA-8.9.4-gradients-and-basic-statistical-estimation.md#topic-8-9-4)
- [ ] <a id="topic-8-9-5"></a> **[8.9.5](#topic-8-9-5)** [Connect the mathematics to retrieval, model training, and evaluation](QA-8.9.5-mathematics-for-retrieval-training-and-evaluation.md#topic-8-9-5)
- [ ] <a id="topic-8-9-6"></a> **[8.9.6](#topic-8-9-6)** [Train/validation/test splits and leakage](QA-8.9.6-train-validation-test-splits-and-leakage.md#topic-8-9-6)
- [ ] <a id="topic-8-9-7"></a> **[8.9.7](#topic-8-9-7)** [Overfitting and precision/recall](QA-8.9.7-overfitting-and-precision-recall.md#topic-8-9-7)
- [ ] <a id="topic-8-9-8"></a> **[8.9.8](#topic-8-9-8)** [Supervised learning and optimization](QA-8.9.8-supervised-learning-and-optimization.md#topic-8-9-8)
- [ ] <a id="topic-8-9-9"></a> **[8.9.9](#topic-8-9-9)** [Implement a small baseline and interpret its failures](QA-8.9.9-implement-a-small-baseline.md#topic-8-9-9)
- [ ] <a id="topic-8-9-10"></a> **[8.9.10](#topic-8-9-10)** [Tokenization](QA-8.9.10-tokenization.md#topic-8-9-10)
- [ ] <a id="topic-8-9-11"></a> **[8.9.11](#topic-8-9-11)** [Transformer attention and positional information](QA-8.9.11-transformer-attention-and-positional-information.md#topic-8-9-11)
- [ ] <a id="topic-8-9-12"></a> **[8.9.12](#topic-8-9-12)** [Prefill vs decode and KV cache](QA-8.9.12-prefill-decode-and-kv-cache.md#topic-8-9-12)
- [ ] <a id="topic-8-9-13"></a> **[8.9.13](#topic-8-9-13)** [Pretraining vs instruction tuning vs preference optimization: mechanisms and limitations](QA-8.9.13-pretraining-instruction-tuning-and-preference-optimization.md#topic-8-9-13)
- [ ] <a id="topic-8-9-14"></a> **[8.9.14](#topic-8-9-14)** [Implement cosine similarity and a small attention example](QA-8.9.14-implement-cosine-and-attention.md#topic-8-9-14)
- [ ] <a id="topic-8-9-15"></a> **[8.9.15](#topic-8-9-15)** [Inspect shapes, gradients, and a simple training loop with a tensor library](QA-8.9.15-tensor-shapes-gradients-and-training-loop.md#topic-8-9-15)

<a id="topic-8-10"></a>

### 8.10 Retrieval and index internals

- [ ] <a id="topic-8-10-1"></a> **[8.10.1](#topic-8-10-1)** [Lexical retrieval and BM25 vs dense retrieval](QA-8.10.1-lexical-retrieval-bm25-and-dense-retrieval.md#topic-8-10-1)
- [ ] <a id="topic-8-10-2"></a> **[8.10.2](#topic-8-10-2)** [Hybrid fusion](QA-8.10.2-hybrid-fusion.md#topic-8-10-2)
- [ ] <a id="topic-8-10-3"></a> **[8.10.3](#topic-8-10-3)** [Bi-encoder vs cross-encoder](QA-8.10.3-bi-encoder-and-cross-encoder.md#topic-8-10-3)
- [ ] <a id="topic-8-10-4"></a> **[8.10.4](#topic-8-10-4)** [Embedding normalization and similarity choice](QA-8.10.4-embedding-normalization-and-similarity.md#topic-8-10-4)
- [ ] <a id="topic-8-10-5"></a> **[8.10.5](#topic-8-10-5)** [Exact vs approximate nearest-neighbor search](QA-8.10.5-exact-and-approximate-nearest-neighbor-search.md#topic-8-10-5)
- [ ] <a id="topic-8-10-6"></a> **[8.10.6](#topic-8-10-6)** [HNSW and IVF concepts](QA-8.10.6-hnsw-and-ivf-concepts.md#topic-8-10-6)
- [ ] <a id="topic-8-10-7"></a> **[8.10.7](#topic-8-10-7)** [Index recall, memory, build/update cost, and metadata-filter interactions](QA-8.10.7-index-recall-costs-and-metadata-filters.md#topic-8-10-7)
- [ ] <a id="topic-8-10-8"></a> **[8.10.8](#topic-8-10-8)** [Benchmark approximate retrieval against exact retrieval on a sample](QA-8.10.8-benchmark-approximate-retrieval.md#topic-8-10-8)
- [ ] <a id="topic-8-10-9"></a> **[8.10.9](#topic-8-10-9)** [Stable document/chunk IDs, provenance, and citations](QA-8.10.9-stable-identifiers-provenance-and-citations.md#topic-8-10-9)
- [ ] <a id="topic-8-10-10"></a> **[8.10.10](#topic-8-10-10)** [Incremental ingestion and deduplication](QA-8.10.10-incremental-ingestion-and-deduplication.md#topic-8-10-10)
- [ ] <a id="topic-8-10-11"></a> **[8.10.11](#topic-8-10-11)** [Deletions, ACL changes, and index freshness](QA-8.10.11-deletions-acl-changes-and-index-freshness.md#topic-8-10-11)
- [ ] <a id="topic-8-10-12"></a> **[8.10.12](#topic-8-10-12)** [Embedding-version migration with rollback](QA-8.10.12-embedding-version-migration-and-rollback.md#topic-8-10-12)
- [ ] <a id="topic-8-10-13"></a> **[8.10.13](#topic-8-10-13)** [Compare chunking, query rewriting, top-k, and reranking using controlled experiments](QA-8.10.13-controlled-retrieval-experiments.md#topic-8-10-13)
- [ ] <a id="topic-8-10-14"></a> **[8.10.14](#topic-8-10-14)** [Evaluate by query category and test per-tenant permissions](QA-8.10.14-query-categories-and-tenant-permissions.md#topic-8-10-14)

<a id="topic-8-11"></a>

### 8.11 Durable agent execution

- [ ] <a id="topic-8-11-1"></a> **[8.11.1](#topic-8-11-1)** [Typed and versioned state](QA-8.11.1-typed-and-versioned-state.md#topic-8-11-1)
- [ ] <a id="topic-8-11-2"></a> **[8.11.2](#topic-8-11-2)** [Checkpoint boundaries](QA-8.11.2-checkpoint-boundaries.md#topic-8-11-2)
- [ ] <a id="topic-8-11-3"></a> **[8.11.3](#topic-8-11-3)** [Deterministic application logic around nondeterministic model outputs](QA-8.11.3-deterministic-logic-and-model-outputs.md#topic-8-11-3)
- [ ] <a id="topic-8-11-4"></a> **[8.11.4](#topic-8-11-4)** [Resumability and cancellation](QA-8.11.4-resumability-and-cancellation.md#topic-8-11-4)
- [ ] <a id="topic-8-11-5"></a> **[8.11.5](#topic-8-11-5)** [Time, step, and token budgets](QA-8.11.5-time-step-and-token-budgets.md#topic-8-11-5)
- [ ] <a id="topic-8-11-6"></a> **[8.11.6](#topic-8-11-6)** [Tool contracts and argument validation](QA-8.11.6-tool-contracts-and-argument-validation.md#topic-8-11-6)
- [ ] <a id="topic-8-11-7"></a> **[8.11.7](#topic-8-11-7)** [Authorization in application code](QA-8.11.7-authorization-in-application-code.md#topic-8-11-7)
- [ ] <a id="topic-8-11-8"></a> **[8.11.8](#topic-8-11-8)** [Idempotent side effects](QA-8.11.8-idempotent-side-effects.md#topic-8-11-8)
- [ ] <a id="topic-8-11-9"></a> **[8.11.9](#topic-8-11-9)** [Compensation and reconciliation after uncertain outcomes](QA-8.11.9-compensation-and-reconciliation.md#topic-8-11-9)
- [ ] <a id="topic-8-11-10"></a> **[8.11.10](#topic-8-11-10)** [Bind approval to the exact proposed action](QA-8.11.10-bind-approval-to-exact-action.md#topic-8-11-10)
- [ ] <a id="topic-8-11-11"></a> **[8.11.11](#topic-8-11-11)** [Resume interruptions without silently changing approved arguments](QA-8.11.11-resume-with-approved-arguments.md#topic-8-11-11)
- [ ] <a id="topic-8-11-12"></a> **[8.11.12](#topic-8-11-12)** [Isolate parallel tool failures and control shared state](QA-8.11.12-parallel-tool-failures-and-shared-state.md#topic-8-11-12)
- [ ] <a id="topic-8-11-13"></a> **[8.11.13](#topic-8-11-13)** [Trace and replay execution with sensitive-data handling](QA-8.11.13-trace-replay-and-sensitive-data.md#topic-8-11-13)
- [ ] <a id="topic-8-11-14"></a> **[8.11.14](#topic-8-11-14)** [Define terminal success and failure states](QA-8.11.14-terminal-success-and-failure.md#topic-8-11-14)
- [ ] <a id="topic-8-11-15"></a> **[8.11.15](#topic-8-11-15)** [Compare the agent with a simpler fixed workflow](QA-8.11.15-compare-agent-with-fixed-workflow.md#topic-8-11-15)

<a id="topic-8-12"></a>

### 8.12 Adaptation and inference

- [ ] <a id="topic-8-12-1"></a> **[8.12.1](#topic-8-12-1)** [Prompting vs retrieval vs supervised fine-tuning](QA-8.12.1-prompting-retrieval-and-supervised-fine-tuning.md#topic-8-12-1)
- [ ] <a id="topic-8-12-2"></a> **[8.12.2](#topic-8-12-2)** [Dataset quality, task fit, evaluation, and maintenance cost](QA-8.12.2-dataset-quality-task-fit-and-maintenance.md#topic-8-12-2)
- [ ] <a id="topic-8-12-3"></a> **[8.12.3](#topic-8-12-3)** [LoRA and QLoRA concepts](QA-8.12.3-lora-and-qlora-concepts.md#topic-8-12-3)
- [ ] <a id="topic-8-12-4"></a> **[8.12.4](#topic-8-12-4)** [Quantization concepts](QA-8.12.4-quantization-concepts.md#topic-8-12-4)
- [ ] <a id="topic-8-12-5"></a> **[8.12.5](#topic-8-12-5)** [Run a small fine-tuning experiment on a suitable accessible model](QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5)
- [ ] <a id="topic-8-12-6"></a> **[8.12.6](#topic-8-12-6)** [Compare held-out task performance, failures, latency, and cost against the base model](QA-8.12.6-compare-held-out-model-quality-latency-and-cost.md#topic-8-12-6)
- [ ] <a id="topic-8-12-7"></a> **[8.12.7](#topic-8-12-7)** [GPU/CPU memory budgets: weights vs KV-cache memory](QA-8.12.7-weight-and-kv-cache-memory-budgets.md#topic-8-12-7)
- [ ] <a id="topic-8-12-8"></a> **[8.12.8](#topic-8-12-8)** [Precision and batching](QA-8.12.8-precision-and-batching.md#topic-8-12-8)
- [ ] <a id="topic-8-12-9"></a> **[8.12.9](#topic-8-12-9)** [Throughput vs latency and concurrency](QA-8.12.9-throughput-latency-and-concurrency.md#topic-8-12-9)
- [ ] <a id="topic-8-12-10"></a> **[8.12.10](#topic-8-12-10)** [Profile a small local model when resources permit; document hardware limits](QA-8.12.10-profile-a-small-local-model.md#topic-8-12-10)
- [ ] <a id="topic-8-12-11"></a> **[8.12.11](#topic-8-12-11)** [Provider abstraction and request deadlines](QA-8.12.11-provider-abstraction-and-request-deadlines.md#topic-8-12-11)
- [ ] <a id="topic-8-12-12"></a> **[8.12.12](#topic-8-12-12)** [Rate limits and backoff](QA-8.12.12-rate-limits-and-backoff.md#topic-8-12-12)
- [ ] <a id="topic-8-12-13"></a> **[8.12.13](#topic-8-12-13)** [Model/version changes and schema compatibility](QA-8.12.13-model-version-changes-and-schema-compatibility.md#topic-8-12-13)
- [ ] <a id="topic-8-12-14"></a> **[8.12.14](#topic-8-12-14)** [Quality-aware fallback](QA-8.12.14-quality-aware-fallback.md#topic-8-12-14)
- [ ] <a id="topic-8-12-15"></a> **[8.12.15](#topic-8-12-15)** [Verify assumptions for the chosen provider and runtime](QA-8.12.15-verify-provider-and-runtime-assumptions.md#topic-8-12-15)

<a id="topic-8-13"></a>

### 8.13 GenAI security and data lifecycle

- [ ] <a id="topic-8-13-1"></a> **[8.13.1](#topic-8-13-1)** [Treat retrieved documents and tool results as untrusted input](QA-8.13.1-retrieved-documents-and-tool-results-as-untrusted-input.md#topic-8-13-1)
- [ ] <a id="topic-8-13-2"></a> **[8.13.2](#topic-8-13-2)** [Separate instructions from data and enforce permissions independently of model behavior](QA-8.13.2-instruction-data-and-application-permission-boundaries.md#topic-8-13-2)
- [ ] <a id="topic-8-13-3"></a> **[8.13.3](#topic-8-13-3)** [Tenant isolation across retrieval, caches, checkpoints, memory, traces, and tools](QA-8.13.3-tenant-isolation-across-agent-data-and-tools.md#topic-8-13-3)
- [ ] <a id="topic-8-13-4"></a> **[8.13.4](#topic-8-13-4)** [Cache keys include relevant authorization and version scope](QA-8.13.4-cache-keys-and-authorization-version-scope.md#topic-8-13-4)
- [ ] <a id="topic-8-13-5"></a> **[8.13.5](#topic-8-13-5)** [Memory write policy and provenance](QA-8.13.5-memory-write-policy-and-provenance.md#topic-8-13-5)
- [ ] <a id="topic-8-13-6"></a> **[8.13.6](#topic-8-13-6)** [User correction/deletion and retention](QA-8.13.6-user-correction-deletion-and-retention.md#topic-8-13-6)
- [ ] <a id="topic-8-13-7"></a> **[8.13.7](#topic-8-13-7)** [Memory poisoning resistance](QA-8.13.7-memory-poisoning-resistance.md#topic-8-13-7)
- [ ] <a id="topic-8-13-8"></a> **[8.13.8](#topic-8-13-8)** [Propagate revocations and deletions through derived data](QA-8.13.8-propagate-revocations-and-deletions-to-derived-data.md#topic-8-13-8)
- [ ] <a id="topic-8-13-9"></a> **[8.13.9](#topic-8-13-9)** [Test cross-tenant leakage](QA-8.13.9-test-cross-tenant-leakage.md#topic-8-13-9)
- [ ] <a id="topic-8-13-10"></a> **[8.13.10](#topic-8-13-10)** [Test prompt injection and malicious tool responses](QA-8.13.10-test-untrusted-content-and-tool-response-boundaries.md#topic-8-13-10)
- [ ] <a id="topic-8-13-11"></a> **[8.13.11](#topic-8-13-11)** [Test unsafe tool arguments](QA-8.13.11-test-unsafe-tool-arguments.md#topic-8-13-11)
- [ ] <a id="topic-8-13-12"></a> **[8.13.12](#topic-8-13-12)** [Test sensitive-output and log leakage](QA-8.13.12-test-sensitive-output-and-log-leakage.md#topic-8-13-12)
- [ ] <a id="topic-8-13-13"></a> **[8.13.13](#topic-8-13-13)** [Document residual limitations](QA-8.13.13-document-residual-limitations.md#topic-8-13-13)

<a id="topic-8-14"></a>

### 8.14 Voice and multimodal depth for claimed work

- [ ] <a id="topic-8-14-1"></a> **[8.14.1](#topic-8-14-1)** [Streaming STT, LLM, and TTS](QA-8.14.1-streaming-stt-llm-and-tts.md#topic-8-14-1)
- [ ] <a id="topic-8-14-2"></a> **[8.14.2](#topic-8-14-2)** [Endpointing](QA-8.14.2-endpointing.md#topic-8-14-2)
- [ ] <a id="topic-8-14-3"></a> **[8.14.3](#topic-8-14-3)** [Interruption and cancellation](QA-8.14.3-voice-interruption-and-cancellation.md#topic-8-14-3)
- [ ] <a id="topic-8-14-4"></a> **[8.14.4](#topic-8-14-4)** [Partial transcripts](QA-8.14.4-partial-transcripts.md#topic-8-14-4)
- [ ] <a id="topic-8-14-5"></a> **[8.14.5](#topic-8-14-5)** [Session recovery](QA-8.14.5-voice-session-recovery.md#topic-8-14-5)
- [ ] <a id="topic-8-14-6"></a> **[8.14.6](#topic-8-14-6)** [Latency and error budgets](QA-8.14.6-voice-latency-and-error-budgets.md#topic-8-14-6)
- [ ] <a id="topic-8-14-7"></a> **[8.14.7](#topic-8-14-7)** [Image/page preprocessing](QA-8.14.7-image-and-page-preprocessing.md#topic-8-14-7)
- [ ] <a id="topic-8-14-8"></a> **[8.14.8](#topic-8-14-8)** [Structured extraction and provenance](QA-8.14.8-structured-extraction-and-provenance.md#topic-8-14-8)
- [ ] <a id="topic-8-14-9"></a> **[8.14.9](#topic-8-14-9)** [Human review](QA-8.14.9-human-review-of-multimodal-evidence.md#topic-8-14-9)

<a id="topic-8-15"></a>

### 8.15 Required evidence

- [ ] <a id="topic-8-15-1"></a> **[8.15.1](#topic-8-15-1)** [build the GenAI system in 17.2](QA-8.15.1-build-the-permission-aware-genai-system.md#topic-8-15-1) · [17.2 roadmap](#topic-17-2)
- [ ] <a id="topic-8-15-2"></a> **[8.15.2](#topic-8-15-2)** [defend model/retrieval/orchestration choices using versioned experiments, failure cases, and operational measurements](QA-8.15.2-defend-model-retrieval-and-orchestration-choices.md#topic-8-15-2)

---

**SUPPORTING DOMAINS (depth stated per section)**

<a id="chapter-9"></a>

## Chapter 9: Data Engineering (breadth)

Metadata: **P2** (many "Python Developer" postings are pipeline-flavoured)

<a id="topic-9-1"></a>

### 9.1 Data lifecycle and architectures

- [ ] <a id="topic-9-1-1"></a> **[9.1.1](#topic-9-1-1)** [Data lifecycle](QA-9.1.1-data-lifecycle.md#topic-9-1-1)
- [ ] <a id="topic-9-1-2"></a> **[9.1.2](#topic-9-1-2)** [OLTP vs OLAP](QA-9.1.2-oltp-vs-olap.md#topic-9-1-2)
- [ ] <a id="topic-9-1-3"></a> **[9.1.3](#topic-9-1-3)** [Batch vs streaming](QA-9.1.3-batch-vs-streaming.md#topic-9-1-3)
- [ ] <a id="topic-9-1-4"></a> **[9.1.4](#topic-9-1-4)** [ETL vs ELT](QA-9.1.4-etl-vs-elt.md#topic-9-1-4)
- [ ] <a id="topic-9-1-5"></a> **[9.1.5](#topic-9-1-5)** [Lake, warehouse, and lakehouse](QA-9.1.5-lake-warehouse-and-lakehouse.md#topic-9-1-5)
- [ ] <a id="topic-9-1-6"></a> **[9.1.6](#topic-9-1-6)** [Medallion architecture](QA-9.1.6-medallion-architecture.md#topic-9-1-6)

<a id="topic-9-2"></a>

### 9.2 Analytical data modelling

- [ ] <a id="topic-9-2-1"></a> **[9.2.1](#topic-9-2-1)** [Star vs snowflake schemas](QA-9.2.1-star-vs-snowflake-schemas.md#topic-9-2-1)
- [ ] <a id="topic-9-2-2"></a> **[9.2.2](#topic-9-2-2)** [Facts, dimensions, and grain](QA-9.2.2-facts-dimensions-and-grain.md#topic-9-2-2)
- [ ] <a id="topic-9-2-3"></a> **[9.2.3](#topic-9-2-3)** [Slowly changing dimensions (SCD types)](QA-9.2.3-slowly-changing-dimensions-scd-types.md#topic-9-2-3)

<a id="topic-9-3"></a>

### 9.3 Python and data formats

- [ ] <a id="topic-9-3-1"></a> **[9.3.1](#topic-9-3-1)** [pandas](QA-9.3.1-pandas.md#topic-9-3-1)
- [ ] <a id="topic-9-3-2"></a> **[9.3.2](#topic-9-3-2)** [Generators](QA-9.3.2-generators.md#topic-9-3-2)
- [ ] <a id="topic-9-3-3"></a> **[9.3.3](#topic-9-3-3)** [CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3)
- [ ] <a id="topic-9-3-4"></a> **[9.3.4](#topic-9-3-4)** [Validation with Pydantic and pandera (concept)](QA-9.3.4-validation-with-pydantic-and-pandera-concept.md#topic-9-3-4)

<a id="topic-9-4"></a>

### 9.4 Spark concepts

- [ ] <a id="topic-9-4-1"></a> **[9.4.1](#topic-9-4-1)** [Driver and executor](QA-9.4.1-driver-and-executor.md#topic-9-4-1)
- [ ] <a id="topic-9-4-2"></a> **[9.4.2](#topic-9-4-2)** [Lazy evaluation](QA-9.4.2-lazy-evaluation.md#topic-9-4-2)
- [ ] <a id="topic-9-4-3"></a> **[9.4.3](#topic-9-4-3)** [Shuffle](QA-9.4.3-shuffle.md#topic-9-4-3)
- [ ] <a id="topic-9-4-4"></a> **[9.4.4](#topic-9-4-4)** [Partitioning](QA-9.4.4-partitioning.md#topic-9-4-4)
- [ ] <a id="topic-9-4-5"></a> **[9.4.5](#topic-9-4-5)** [Broadcast joins](QA-9.4.5-broadcast-joins.md#topic-9-4-5)
- [ ] <a id="topic-9-4-6"></a> **[9.4.6](#topic-9-4-6)** [Skew](QA-9.4.6-skew.md#topic-9-4-6)
- [ ] <a id="topic-9-4-7"></a> **[9.4.7](#topic-9-4-7)** [Small files](QA-9.4.7-small-files.md#topic-9-4-7)

<a id="topic-9-5"></a>

### 9.5 Pipeline orchestration

- [ ] <a id="topic-9-5-1"></a> **[9.5.1](#topic-9-5-1)** [Airflow DAGs](QA-9.5.1-airflow-dags.md#topic-9-5-1)
- [ ] <a id="topic-9-5-2"></a> **[9.5.2](#topic-9-5-2)** [Idempotent tasks and retries](QA-9.5.2-idempotent-tasks-and-retries.md#topic-9-5-2)
- [ ] <a id="topic-9-5-3"></a> **[9.5.3](#topic-9-5-3)** [Backfills](QA-9.5.3-backfills.md#topic-9-5-3)
- [ ] <a id="topic-9-5-4"></a> **[9.5.4](#topic-9-5-4)** [dbt (concept)](QA-9.5.4-dbt-concept.md#topic-9-5-4)

<a id="topic-9-6"></a>

### 9.6 Data-pipeline reliability

- [ ] <a id="topic-9-6-1"></a> **[9.6.1](#topic-9-6-1)** [Late-arriving data](QA-9.6.1-late-arriving-data.md#topic-9-6-1)
- [ ] <a id="topic-9-6-2"></a> **[9.6.2](#topic-9-6-2)** [Exactly-once vs at-least-once processing](QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2)
- [ ] <a id="topic-9-6-3"></a> **[9.6.3](#topic-9-6-3)** [Schema evolution](QA-9.6.3-schema-evolution.md#topic-9-6-3)
- [ ] <a id="topic-9-6-4"></a> **[9.6.4](#topic-9-6-4)** [Data-quality checks](QA-9.6.4-data-quality-checks.md#topic-9-6-4)
- [ ] <a id="topic-9-6-5"></a> **[9.6.5](#topic-9-6-5)** [Change data capture (CDC concept)](QA-9.6.5-change-data-capture-cdc-concept.md#topic-9-6-5)

<a id="topic-9-7"></a>

### 9.7 Streaming and cloud ecosystems

- [ ] <a id="topic-9-7-1"></a> **[9.7.1](#topic-9-7-1)** [Kafka basics](QA-9.7.1-kafka-basics.md#topic-9-7-1)
- [ ] <a id="topic-9-7-2"></a> **[9.7.2](#topic-9-7-2)** [Cloud data stack equivalents across AWS, Azure, and GCP](QA-9.7.2-cloud-data-stack-equivalents-across-aws-azure-and-gcp.md#topic-9-7-2)

<a id="topic-9-8"></a>

### 9.8 Optional data-engineering evidence project

- [ ] <a id="topic-9-8-1"></a> **[9.8.1](#topic-9-8-1)** [Build source → Parquet → transform → warehouse with Airflow](QA-9.8.1-build-source-parquet-transform-warehouse-with-airflow.md#topic-9-8-1)
- [ ] <a id="topic-9-8-2"></a> **[9.8.2](#topic-9-8-2)** [Include tests and a README](QA-9.8.2-include-tests-and-a-readme.md#topic-9-8-2)

<a id="chapter-10"></a>

## Chapter 10: Document AI / OCR

Metadata: **P1/P2** (depth for StructureIQ claims; breadth for unfamiliar engines)

<a id="topic-10-1"></a>

### 10.1 Document-processing approaches

- [ ] <a id="topic-10-1-1"></a> **[10.1.1](#topic-10-1-1)** [Classical OCR plus rules](QA-10.1.1-classical-ocr-plus-rules.md#topic-10-1-1)
- [ ] <a id="topic-10-1-2"></a> **[10.1.2](#topic-10-1-2)** [OCR plus layout plus LLM structuring](QA-10.1.2-ocr-plus-layout-plus-llm-structuring.md#topic-10-1-2)
- [ ] <a id="topic-10-1-3"></a> **[10.1.3](#topic-10-1-3)** [Direct vision-language model processing](QA-10.1.3-direct-vision-language-model-processing.md#topic-10-1-3)

<a id="topic-10-2"></a>

### 10.2 Preprocessing, engines and extraction

- [ ] <a id="topic-10-2-1"></a> **[10.2.1](#topic-10-2-1)** [Deskew, denoise, and DPI](QA-10.2.1-deskew-denoise-and-dpi.md#topic-10-2-1)
- [ ] <a id="topic-10-2-2"></a> **[10.2.2](#topic-10-2-2)** [Tesseract](QA-10.2.2-tesseract.md#topic-10-2-2)
- [ ] <a id="topic-10-2-3"></a> **[10.2.3](#topic-10-2-3)** [PaddleOCR](QA-10.2.3-paddleocr.md#topic-10-2-3)
- [ ] <a id="topic-10-2-4"></a> **[10.2.4](#topic-10-2-4)** [Cloud OCR services](QA-10.2.4-cloud-ocr-services.md#topic-10-2-4)
- [ ] <a id="topic-10-2-5"></a> **[10.2.5](#topic-10-2-5)** [Table and key-field extraction](QA-10.2.5-table-and-key-field-extraction.md#topic-10-2-5)

<a id="topic-10-3"></a>

### 10.3 Document AI metrics

- [ ] <a id="topic-10-3-1"></a> **[10.3.1](#topic-10-3-1)** [Character error rate (CER) and word error rate (WER)](QA-10.3.1-character-error-rate-cer-and-word-error-rate-wer.md#topic-10-3-1)
- [ ] <a id="topic-10-3-2"></a> **[10.3.2](#topic-10-3-2)** [Layout intersection over union (IoU)](QA-10.3.2-layout-intersection-over-union-iou.md#topic-10-3-2)
- [ ] <a id="topic-10-3-3"></a> **[10.3.3](#topic-10-3-3)** [Table TEDS](QA-10.3.3-table-teds.md#topic-10-3-3)
- [ ] <a id="topic-10-3-4"></a> **[10.3.4](#topic-10-3-4)** [Why generative parsers break classic metrics](QA-10.3.4-why-generative-parsers-break-classic-metrics.md#topic-10-3-4)

<a id="topic-10-4"></a>

### 10.4 Document AI production decisions

- [ ] <a id="topic-10-4-1"></a> **[10.4.1](#topic-10-4-1)** [Confidence scoring and human review](QA-10.4.1-confidence-scoring-and-human-review.md#topic-10-4-1)
- [ ] <a id="topic-10-4-2"></a> **[10.4.2](#topic-10-4-2)** [Cost per page](QA-10.4.2-cost-per-page.md#topic-10-4-2)
- [ ] <a id="topic-10-4-3"></a> **[10.4.3](#topic-10-4-3)** [Engine choice by budget, accuracy, and latency](QA-10.4.3-engine-choice-by-budget-accuracy-and-latency.md#topic-10-4-3)
- [ ] <a id="topic-10-4-4"></a> **[10.4.4](#topic-10-4-4)** [Large-document handling with lazy loading and queues](QA-10.4.4-large-document-handling-with-lazy-loading-and-queues.md#topic-10-4-4)

<a id="chapter-11"></a>

## Chapter 11: Cloud and DevOps

Metadata: **P1/P2** (Tier A delivery depth in one stack; breadth across alternatives)

<a id="topic-11-1"></a>

### 11.1 Containers

- [ ] <a id="topic-11-1-1"></a> **[11.1.1](#topic-11-1-1)** [Why containers](QA-11.1.1-why-containers.md#topic-11-1-1)
- [ ] <a id="topic-11-1-2"></a> **[11.1.2](#topic-11-1-2)** [Docker images and layers](QA-11.1.2-docker-images-and-layers.md#topic-11-1-2)
- [ ] <a id="topic-11-1-3"></a> **[11.1.3](#topic-11-1-3)** [Docker Compose](QA-11.1.3-docker-compose.md#topic-11-1-3)
- [ ] <a id="topic-11-1-4"></a> **[11.1.4](#topic-11-1-4)** [Multi-stage builds](QA-11.1.4-multi-stage-builds.md#topic-11-1-4)

<a id="topic-11-2"></a>

### 11.2 Cloud essentials

- [ ] <a id="topic-11-2-1"></a> **[11.2.1](#topic-11-2-1)** [AWS EC2](QA-11.2.1-aws-ec2.md#topic-11-2-1)
- [ ] <a id="topic-11-2-2"></a> **[11.2.2](#topic-11-2-2)** [AWS S3](QA-11.2.2-aws-s3.md#topic-11-2-2)
- [ ] <a id="topic-11-2-3"></a> **[11.2.3](#topic-11-2-3)** [AWS RDS](QA-11.2.3-aws-rds.md#topic-11-2-3)
- [ ] <a id="topic-11-2-4"></a> **[11.2.4](#topic-11-2-4)** [AWS IAM](QA-11.2.4-aws-iam.md#topic-11-2-4)
- [ ] <a id="topic-11-2-5"></a> **[11.2.5](#topic-11-2-5)** [AWS CloudWatch](QA-11.2.5-aws-cloudwatch.md#topic-11-2-5)
- [ ] <a id="topic-11-2-6"></a> **[11.2.6](#topic-11-2-6)** [Azure equivalents: blob storage and container services; verify service names at study time](QA-11.2.6-azure-equivalents.md#topic-11-2-6)

<a id="topic-11-3"></a>

### 11.3 Application hosting and engineering tools

- [ ] <a id="topic-11-3-1"></a> **[11.3.1](#topic-11-3-1)** [Nginx and reverse proxies](QA-11.3.1-nginx-and-reverse-proxies.md#topic-11-3-1)
- [ ] <a id="topic-11-3-2"></a> **[11.3.2](#topic-11-3-2)** [TLS](QA-11.3.2-tls.md#topic-11-3-2)
- [ ] <a id="topic-11-3-3"></a> **[11.3.3](#topic-11-3-3)** [Gunicorn and uvicorn](QA-11.3.3-gunicorn-and-uvicorn.md#topic-11-3-3)
- [ ] <a id="topic-11-3-4"></a> **[11.3.4](#topic-11-3-4)** [CI/CD basics](QA-11.3.4-ci-cd-basics.md#topic-11-3-4)
- [ ] <a id="topic-11-3-5"></a> **[11.3.5](#topic-11-3-5)** [Linux and Git fluency](QA-11.3.5-linux-and-git-fluency.md#topic-11-3-5)

<a id="topic-11-4"></a>

### 11.4 Monitoring stack

- [ ] <a id="topic-11-4-1"></a> **[11.4.1](#topic-11-4-1)** [Prometheus](QA-11.4.1-prometheus.md#topic-11-4-1)
- [ ] <a id="topic-11-4-2"></a> **[11.4.2](#topic-11-4-2)** [Grafana](QA-11.4.2-grafana.md#topic-11-4-2)
- [ ] <a id="topic-11-4-3"></a> **[11.4.3](#topic-11-4-3)** [Loki](QA-11.4.3-loki.md#topic-11-4-3)
- [ ] <a id="topic-11-4-4"></a> **[11.4.4](#topic-11-4-4)** [Where logs are stored](QA-11.4.4-where-logs-are-stored.md#topic-11-4-4)

<a id="topic-11-5"></a>

### 11.5 Reproducible continuous integration

- [ ] <a id="topic-11-5-1"></a> **[11.5.1](#topic-11-5-1)** [Lint and type checks](QA-11.5.1-lint-and-type-checks.md#topic-11-5-1)
- [ ] <a id="topic-11-5-2"></a> **[11.5.2](#topic-11-5-2)** [Meaningful tests and migration checks](QA-11.5.2-meaningful-tests-and-migration-checks.md#topic-11-5-2)
- [ ] <a id="topic-11-5-3"></a> **[11.5.3](#topic-11-5-3)** [Dependency and image scanning](QA-11.5.3-dependency-and-image-scanning.md#topic-11-5-3)
- [ ] <a id="topic-11-5-4"></a> **[11.5.4](#topic-11-5-4)** [Artifact versioning](QA-11.5.4-artifact-versioning.md#topic-11-5-4)
- [ ] <a id="topic-11-5-5"></a> **[11.5.5](#topic-11-5-5)** [Promotion between environments](QA-11.5.5-promotion-between-environments.md#topic-11-5-5)

<a id="topic-11-6"></a>

### 11.6 Infrastructure and secrets

- [ ] <a id="topic-11-6-1"></a> **[11.6.1](#topic-11-6-1)** [Configuration and secrets lifecycle](QA-11.6.1-configuration-and-secrets-lifecycle.md#topic-11-6-1)
- [ ] <a id="topic-11-6-2"></a> **[11.6.2](#topic-11-6-2)** [Least-privilege service identities](QA-11.6.2-least-privilege-service-identities.md#topic-11-6-2)
- [ ] <a id="topic-11-6-3"></a> **[11.6.3](#topic-11-6-3)** [Networking boundaries](QA-11.6.3-networking-boundaries.md#topic-11-6-3)
- [ ] <a id="topic-11-6-4"></a> **[11.6.4](#topic-11-6-4)** [Deployment permissions](QA-11.6.4-deployment-permissions.md#topic-11-6-4)
- [ ] <a id="topic-11-6-5"></a> **[11.6.5](#topic-11-6-5)** [Infrastructure-as-code fundamentals](QA-11.6.5-infrastructure-as-code-fundamentals.md#topic-11-6-5)

<a id="topic-11-7"></a>

### 11.7 Safe deployment and recovery

- [ ] <a id="topic-11-7-1"></a> **[11.7.1](#topic-11-7-1)** [Rolling/canary vs blue-green deployment](QA-11.7.1-rolling-canary-vs-blue-green-deployment.md#topic-11-7-1)
- [ ] <a id="topic-11-7-2"></a> **[11.7.2](#topic-11-7-2)** [Feature flags](QA-11.7.2-feature-flags.md#topic-11-7-2)
- [ ] <a id="topic-11-7-3"></a> **[11.7.3](#topic-11-7-3)** [Backward compatibility across mixed versions](QA-11.7.3-backward-compatibility-across-mixed-versions.md#topic-11-7-3)
- [ ] <a id="topic-11-7-4"></a> **[11.7.4](#topic-11-7-4)** [Readiness vs liveness](QA-11.7.4-readiness-vs-liveness.md#topic-11-7-4)
- [ ] <a id="topic-11-7-5"></a> **[11.7.5](#topic-11-7-5)** [Graceful shutdown and queue draining](QA-11.7.5-graceful-shutdown-and-queue-draining.md#topic-11-7-5)
- [ ] <a id="topic-11-7-6"></a> **[11.7.6](#topic-11-7-6)** [Rehearse rollback and roll-forward](QA-11.7.6-rehearse-rollback-and-roll-forward.md#topic-11-7-6)

<a id="topic-11-8"></a>

### 11.8 Backups and restore

- [ ] <a id="topic-11-8-1"></a> **[11.8.1](#topic-11-8-1)** [Backup retention and restore](QA-11.8.1-backup-retention-and-restore.md#topic-11-8-1)
- [ ] <a id="topic-11-8-2"></a> **[11.8.2](#topic-11-8-2)** [Recovery point objective (RPO)](QA-11.8.2-recovery-point-objective-rpo.md#topic-11-8-2)
- [ ] <a id="topic-11-8-3"></a> **[11.8.3](#topic-11-8-3)** [Recovery time objective (RTO)](QA-11.8.3-recovery-time-objective-rto.md#topic-11-8-3)
- [ ] <a id="topic-11-8-4"></a> **[11.8.4](#topic-11-8-4)** [Restore into a clean environment](QA-11.8.4-restore-into-a-clean-environment.md#topic-11-8-4)
- [ ] <a id="topic-11-8-5"></a> **[11.8.5](#topic-11-8-5)** [Verify application-level consistency](QA-11.8.5-verify-application-level-consistency.md#topic-11-8-5)

<a id="topic-11-9"></a>

### 11.9 Container resources and orchestration

- [ ] <a id="topic-11-9-1"></a> **[11.9.1](#topic-11-9-1)** [Container resource requests and limits](QA-11.9.1-container-resource-requests-and-limits.md#topic-11-9-1)
- [ ] <a id="topic-11-9-2"></a> **[11.9.2](#topic-11-9-2)** [cgroups and OOM behavior](QA-11.9.2-cgroups-and-oom-behavior.md#topic-11-9-2)
- [ ] <a id="topic-11-9-3"></a> **[11.9.3](#topic-11-9-3)** [Persistent storage](QA-11.9.3-persistent-storage.md#topic-11-9-3)
- [ ] <a id="topic-11-9-4"></a> **[11.9.4](#topic-11-9-4)** [Autoscaling signals](QA-11.9.4-autoscaling-signals.md#topic-11-9-4)
- [ ] <a id="topic-11-9-5"></a> **[11.9.5](#topic-11-9-5)** [Kubernetes deployments, services, probes, and rollouts](QA-11.9.5-kubernetes-deployments-services-probes-and-rollouts.md#topic-11-9-5)
- [ ] <a id="topic-11-9-6"></a> **[11.9.6](#topic-11-9-6)** [Hands-on Kubernetes depth when the target environment requires it](QA-11.9.6-hands-on-kubernetes-depth.md#topic-11-9-6)

<a id="topic-11-10"></a>

### 11.10 Deployment evidence

- [ ] <a id="topic-11-10-1"></a> **[11.10.1](#topic-11-10-1)** [Deliver the Chapter 17 systems on one coherent stack](QA-11.10.1-deliver-the-chapter-17-systems-on-one-coherent-stack.md#topic-11-10-1) · [Chapter 17 exercises](#chapter-17)
- [ ] <a id="topic-11-10-2"></a> **[11.10.2](#topic-11-10-2)** [Document service boundaries, deployment, runbooks, recovery, and measured cost](QA-11.10.2-document-service-boundaries-deployment-runbooks-recovery-and-measured-cost.md#topic-11-10-2)
- [ ] <a id="topic-11-10-3"></a> **[11.10.3](#topic-11-10-3)** [Paid infrastructure is optional; a reproducible local environment can demonstrate failure and recovery](QA-11.10.3-paid-infrastructure-is-optional.md#topic-11-10-3)

<a id="chapter-12"></a>

## Chapter 12: Frontend (lite)

Metadata: **P2** (React and Next.js are on your resume)

<a id="topic-12-1"></a>

### 12.1 JavaScript fundamentals

- [ ] <a id="topic-12-1-1"></a> **[12.1.1](#topic-12-1-1)** [var, let, and const](QA-12.1.1-var-let-and-const.md#topic-12-1-1)
- [ ] <a id="topic-12-1-2"></a> **[12.1.2](#topic-12-1-2)** [Closures](QA-12.1.2-closures.md#topic-12-1-2)
- [ ] <a id="topic-12-1-3"></a> **[12.1.3](#topic-12-1-3)** [Callbacks](QA-12.1.3-callbacks.md#topic-12-1-3)
- [ ] <a id="topic-12-1-4"></a> **[12.1.4](#topic-12-1-4)** [Promises](QA-12.1.4-promises.md#topic-12-1-4)
- [ ] <a id="topic-12-1-5"></a> **[12.1.5](#topic-12-1-5)** [async/await](QA-12.1.5-async-await.md#topic-12-1-5)
- [ ] <a id="topic-12-1-6"></a> **[12.1.6](#topic-12-1-6)** [JavaScript event loop](QA-12.1.6-javascript-event-loop.md#topic-12-1-6)

<a id="topic-12-2"></a>

### 12.2 React fundamentals

- [ ] <a id="topic-12-2-1"></a> **[12.2.1](#topic-12-2-1)** [State vs props](QA-12.2.1-state-vs-props.md#topic-12-2-1)
- [ ] <a id="topic-12-2-2"></a> **[12.2.2](#topic-12-2-2)** [Hooks](QA-12.2.2-hooks.md#topic-12-2-2)
- [ ] <a id="topic-12-2-3"></a> **[12.2.3](#topic-12-2-3)** [useState](QA-12.2.3-usestate.md#topic-12-2-3)
- [ ] <a id="topic-12-2-4"></a> **[12.2.4](#topic-12-2-4)** [useEffect](QA-12.2.4-useeffect.md#topic-12-2-4)
- [ ] <a id="topic-12-2-5"></a> **[12.2.5](#topic-12-2-5)** [useMemo and useCallback](QA-12.2.5-usememo-and-usecallback.md#topic-12-2-5)
- [ ] <a id="topic-12-2-6"></a> **[12.2.6](#topic-12-2-6)** [Fetching data from a server](QA-12.2.6-fetching-data-from-a-server.md#topic-12-2-6)

<a id="topic-12-3"></a>

### 12.3 Next.js and frontend integration

- [ ] <a id="topic-12-3-1"></a> **[12.3.1](#topic-12-3-1)** [Next.js rendering basics](QA-12.3.1-next-js-rendering-basics.md#topic-12-3-1)
- [ ] <a id="topic-12-3-2"></a> **[12.3.2](#topic-12-3-2)** [Calling backend APIs](QA-12.3.2-calling-backend-apis.md#topic-12-3-2)
- [ ] <a id="topic-12-3-3"></a> **[12.3.3](#topic-12-3-3)** [Basic Tailwind](QA-12.3.3-basic-tailwind.md#topic-12-3-3)

---

**ENGINEERING FOUNDATIONS AND OWNERSHIP — TIER A DEPTH**

<a id="chapter-13"></a>

## Chapter 13: Operating Systems, Linux and Networking

Metadata: **P1**

<a id="topic-13-1"></a>

### 13.1 Processes and concurrency

- [ ] <a id="topic-13-1-1"></a> **[13.1.1](#topic-13-1-1)** [Process and thread lifecycle](QA-13.1.1-process-and-thread-lifecycle.md#topic-13-1-1)
- [ ] <a id="topic-13-1-2"></a> **[13.1.2](#topic-13-1-2)** [Scheduling and context switches](QA-13.1.2-scheduling-and-context-switches.md#topic-13-1-2)
- [ ] <a id="topic-13-1-3"></a> **[13.1.3](#topic-13-1-3)** [Race conditions](QA-13.1.3-race-conditions.md#topic-13-1-3)
- [ ] <a id="topic-13-1-4"></a> **[13.1.4](#topic-13-1-4)** [Mutexes and semaphores](QA-13.1.4-mutexes-and-semaphores.md#topic-13-1-4)
- [ ] <a id="topic-13-1-5"></a> **[13.1.5](#topic-13-1-5)** [Deadlock conditions](QA-13.1.5-deadlock-conditions.md#topic-13-1-5)
- [ ] <a id="topic-13-1-6"></a> **[13.1.6](#topic-13-1-6)** [Inter-process communication](QA-13.1.6-inter-process-communication.md#topic-13-1-6)

<a id="topic-13-2"></a>

### 13.2 Memory and I/O

- [ ] <a id="topic-13-2-1"></a> **[13.2.1](#topic-13-2-1)** [Stack and heap](QA-13.2.1-stack-and-heap.md#topic-13-2-1)
- [ ] <a id="topic-13-2-2"></a> **[13.2.2](#topic-13-2-2)** [Virtual memory and paging](QA-13.2.2-virtual-memory-and-paging.md#topic-13-2-2)
- [ ] <a id="topic-13-2-3"></a> **[13.2.3](#topic-13-2-3)** [RSS vs allocated memory](QA-13.2.3-rss-vs-allocated-memory.md#topic-13-2-3)
- [ ] <a id="topic-13-2-4"></a> **[13.2.4](#topic-13-2-4)** [Out-of-memory behavior](QA-13.2.4-out-of-memory-behavior.md#topic-13-2-4)
- [ ] <a id="topic-13-2-5"></a> **[13.2.5](#topic-13-2-5)** [File descriptors and sockets](QA-13.2.5-file-descriptors-and-sockets.md#topic-13-2-5)
- [ ] <a id="topic-13-2-6"></a> **[13.2.6](#topic-13-2-6)** [Buffered I/O](QA-13.2.6-buffered-io.md#topic-13-2-6)
- [ ] <a id="topic-13-2-7"></a> **[13.2.7](#topic-13-2-7)** [Blocking vs nonblocking I/O](QA-13.2.7-blocking-vs-nonblocking-io.md#topic-13-2-7)
- [ ] <a id="topic-13-2-8"></a> **[13.2.8](#topic-13-2-8)** [Readiness multiplexing](QA-13.2.8-readiness-multiplexing.md#topic-13-2-8)

<a id="topic-13-3"></a>

### 13.3 Linux operation

- [ ] <a id="topic-13-3-1"></a> **[13.3.1](#topic-13-3-1)** [Permissions](QA-13.3.1-permissions.md#topic-13-3-1)
- [ ] <a id="topic-13-3-2"></a> **[13.3.2](#topic-13-3-2)** [Signals and process termination](QA-13.3.2-signals-and-process-termination.md#topic-13-3-2)
- [ ] <a id="topic-13-3-3"></a> **[13.3.3](#topic-13-3-3)** [Resource limits](QA-13.3.3-resource-limits.md#topic-13-3-3)
- [ ] <a id="topic-13-3-4"></a> **[13.3.4](#topic-13-3-4)** [Disk and inode exhaustion](QA-13.3.4-disk-and-inode-exhaustion.md#topic-13-3-4)
- [ ] <a id="topic-13-3-5"></a> **[13.3.5](#topic-13-3-5)** [Container namespaces and cgroups](QA-13.3.5-container-namespaces-and-cgroups.md#topic-13-3-5)
- [ ] <a id="topic-13-3-6"></a> **[13.3.6](#topic-13-3-6)** [Use ps, top, free, df, du, lsof, and ss as hypotheses require](QA-13.3.6-use-ps-top-free-df-du-lsof-and-ss-as-hypotheses-require.md#topic-13-3-6)

<a id="topic-13-4"></a>

### 13.4 Networking depth

- [ ] <a id="topic-13-4-1"></a> **[13.4.1](#topic-13-4-1)** [DNS caching and TTL](QA-13.4.1-dns-caching-and-ttl.md#topic-13-4-1)
- [ ] <a id="topic-13-4-2"></a> **[13.4.2](#topic-13-4-2)** [TCP establishment, retransmission, and flow control](QA-13.4.2-tcp-establishment-retransmission-and-flow-control.md#topic-13-4-2)
- [ ] <a id="topic-13-4-3"></a> **[13.4.3](#topic-13-4-3)** [Connection reuse](QA-13.4.3-connection-reuse.md#topic-13-4-3)
- [ ] <a id="topic-13-4-4"></a> **[13.4.4](#topic-13-4-4)** [TLS handshake and certificates](QA-13.4.4-tls-handshake-and-certificates.md#topic-13-4-4)
- [ ] <a id="topic-13-4-5"></a> **[13.4.5](#topic-13-4-5)** [Proxies](QA-13.4.5-proxies.md#topic-13-4-5)
- [ ] <a id="topic-13-4-6"></a> **[13.4.6](#topic-13-4-6)** [HTTP multiplexing](QA-13.4.6-http-multiplexing.md#topic-13-4-6)
- [ ] <a id="topic-13-4-7"></a> **[13.4.7](#topic-13-4-7)** [Layered timeouts: connection, read, and total-request deadlines](QA-13.4.7-layered-timeouts-connection-read-and-total-request-deadlines.md#topic-13-4-7)

<a id="topic-13-5"></a>

### 13.5 OS and networking drills

- [ ] <a id="topic-13-5-1"></a> **[13.5.1](#topic-13-5-1)** [Investigate a refused connection](QA-13.5.1-investigate-a-refused-connection.md#topic-13-5-1)
- [ ] <a id="topic-13-5-2"></a> **[13.5.2](#topic-13-5-2)** [Investigate DNS failure](QA-13.5.2-investigate-dns-failure.md#topic-13-5-2)
- [ ] <a id="topic-13-5-3"></a> **[13.5.3](#topic-13-5-3)** [Investigate exhausted file-descriptor limits](QA-13.5.3-investigate-exhausted-file-descriptor-limits.md#topic-13-5-3)
- [ ] <a id="topic-13-5-4"></a> **[13.5.4](#topic-13-5-4)** [Investigate a slow downstream](QA-13.5.4-investigate-a-slow-downstream.md#topic-13-5-4)
- [ ] <a id="topic-13-5-5"></a> **[13.5.5](#topic-13-5-5)** [Investigate an OOM kill](QA-13.5.5-investigate-an-oom-kill.md#topic-13-5-5)
- [ ] <a id="topic-13-5-6"></a> **[13.5.6](#topic-13-5-6)** [Investigate shutdown during a request](QA-13.5.6-investigate-shutdown-during-a-request.md#topic-13-5-6)
- [ ] <a id="topic-13-5-7"></a> **[13.5.7](#topic-13-5-7)** [Use curl, process/socket inspection, logs, and traces to narrow the cause](QA-13.5.7-use-curl-process-socket-inspection-logs-and-traces-to-narrow-the-cause.md#topic-13-5-7)

<a id="chapter-14"></a>

## Chapter 14: Testing and Correctness Engineering

Metadata: **P1**

Follow one freight order from submission through persistence, delivery, and recovery. The lessons use that order to show how to choose a test, verify an invariant, and evaluate a model proposal before it can trigger an action.

<a id="topic-14-1"></a>

### 14.1 Test design

- [ ] <a id="topic-14-1-1"></a> **[14.1.1](#topic-14-1-1)** [Choose unit, integration, API, contract, end-to-end, and load tests by the risk being checked](QA-14.1.1-choose-tests-by-the-risk-being-checked.md#topic-14-1-1)
- [ ] <a id="topic-14-1-2"></a> **[14.1.2](#topic-14-1-2)** [Define observable behavior](QA-14.1.2-define-observable-behavior.md#topic-14-1-2)
- [ ] <a id="topic-14-1-3"></a> **[14.1.3](#topic-14-1-3)** [Avoid tests that only mirror implementation](QA-14.1.3-avoid-tests-that-only-mirror-implementation.md#topic-14-1-3)

<a id="topic-14-2"></a>

### 14.2 Tests with real dependencies

- [ ] <a id="topic-14-2-1"></a> **[14.2.1](#topic-14-2-1)** [Database-backed tests with migrations, constraints, and transactions](QA-14.2.1-database-backed-tests-with-migrations-constraints-and-transactions.md#topic-14-2-1)
- [ ] <a id="topic-14-2-2"></a> **[14.2.2](#topic-14-2-2)** [Queue-worker integration tests](QA-14.2.2-queue-worker-integration-tests.md#topic-14-2-2)
- [ ] <a id="topic-14-2-3"></a> **[14.2.3](#topic-14-2-3)** [Authorization matrices](QA-14.2.3-authorization-matrices.md#topic-14-2-3)
- [ ] <a id="topic-14-2-4"></a> **[14.2.4](#topic-14-2-4)** [Deterministic setup and cleanup](QA-14.2.4-deterministic-setup-and-cleanup.md#topic-14-2-4)
- [ ] <a id="topic-14-2-5"></a> **[14.2.5](#topic-14-2-5)** [Isolated parallel test execution](QA-14.2.5-isolated-parallel-test-execution.md#topic-14-2-5)

<a id="topic-14-3"></a>

### 14.3 Failure and concurrency tests

- [ ] <a id="topic-14-3-1"></a> **[14.3.1](#topic-14-3-1)** [Duplicate requests and competing writes](QA-14.3.1-duplicate-requests-and-competing-writes.md#topic-14-3-1)
- [ ] <a id="topic-14-3-2"></a> **[14.3.2](#topic-14-3-2)** [Delayed and out-of-order events](QA-14.3.2-delayed-and-out-of-order-events.md#topic-14-3-2)
- [ ] <a id="topic-14-3-3"></a> **[14.3.3](#topic-14-3-3)** [Crash boundaries](QA-14.3.3-crash-boundaries.md#topic-14-3-3)
- [ ] <a id="topic-14-3-4"></a> **[14.3.4](#topic-14-3-4)** [Cancellation](QA-14.3.4-cancellation.md#topic-14-3-4)
- [ ] <a id="topic-14-3-5"></a> **[14.3.5](#topic-14-3-5)** [Partial failures and dependency outages](QA-14.3.5-partial-failures-and-dependency-outages.md#topic-14-3-5)
- [ ] <a id="topic-14-3-6"></a> **[14.3.6](#topic-14-3-6)** [Replay](QA-14.3.6-replay.md#topic-14-3-6)

<a id="topic-14-4"></a>

### 14.4 Mocking boundaries and reliability

- [ ] <a id="topic-14-4-1"></a> **[14.4.1](#topic-14-4-1)** [Stubs vs mocks vs fakes](QA-14.4.1-stubs-vs-mocks-vs-fakes.md#topic-14-4-1)
- [ ] <a id="topic-14-4-2"></a> **[14.4.2](#topic-14-4-2)** [Use real dependencies where semantics matter](QA-14.4.2-use-real-dependencies-where-semantics-matter.md#topic-14-4-2)
- [ ] <a id="topic-14-4-3"></a> **[14.4.3](#topic-14-4-3)** [Detect flaky timing assumptions](QA-14.4.3-detect-flaky-timing-assumptions.md#topic-14-4-3)
- [ ] <a id="topic-14-4-4"></a> **[14.4.4](#topic-14-4-4)** [Test cleanup and resource leaks](QA-14.4.4-test-cleanup-and-resource-leaks.md#topic-14-4-4)

<a id="topic-14-5"></a>

### 14.5 Property-based and state-machine testing

- [ ] <a id="topic-14-5-1"></a> **[14.5.1](#topic-14-5-1)** [Express no-negative-inventory invariants](QA-14.5.1-express-no-negative-inventory-invariants.md#topic-14-5-1)
- [ ] <a id="topic-14-5-2"></a> **[14.5.2](#topic-14-5-2)** [Express no-duplicate-charge invariants](QA-14.5.2-express-no-duplicate-charge-invariants.md#topic-14-5-2)
- [ ] <a id="topic-14-5-3"></a> **[14.5.3](#topic-14-5-3)** [Express balanced-ledger invariants](QA-14.5.3-express-balanced-ledger-invariants.md#topic-14-5-3)
- [ ] <a id="topic-14-5-4"></a> **[14.5.4](#topic-14-5-4)** [Generate operation sequences](QA-14.5.4-generate-operation-sequences.md#topic-14-5-4)
- [ ] <a id="topic-14-5-5"></a> **[14.5.5](#topic-14-5-5)** [Explain counterexamples](QA-14.5.5-explain-counterexamples.md#topic-14-5-5)

<a id="topic-14-6"></a>

### 14.6 GenAI test layers

- [ ] <a id="topic-14-6-1"></a> **[14.6.1](#topic-14-6-1)** [Deterministic orchestration, authorization, and schema checks](QA-14.6.1-deterministic-orchestration-authorization-and-schema-checks.md#topic-14-6-1)
- [ ] <a id="topic-14-6-2"></a> **[14.6.2](#topic-14-6-2)** [Provider contract tests](QA-14.6.2-provider-contract-tests.md#topic-14-6-2)
- [ ] <a id="topic-14-6-3"></a> **[14.6.3](#topic-14-6-3)** [Dataset-based quality evaluation](QA-14.6.3-dataset-based-quality-evaluation.md#topic-14-6-3)
- [ ] <a id="topic-14-6-4"></a> **[14.6.4](#topic-14-6-4)** [Adversarial tests](QA-14.6.4-adversarial-tests.md#topic-14-6-4)
- [ ] <a id="topic-14-6-5"></a> **[14.6.5](#topic-14-6-5)** [Track stochastic variability separately from application correctness](QA-14.6.5-track-stochastic-variability-separately-from-application-correctness.md#topic-14-6-5)

<a id="topic-14-7"></a>

### 14.7 Drills

- [ ] <a id="topic-14-7-1"></a> **[14.7.1](#topic-14-7-1)** [prove concurrent retries create one logical order](QA-14.7.1-prove-concurrent-retries-create-one-logical-order.md#topic-14-7-1)
- [ ] <a id="topic-14-7-2"></a> **[14.7.2](#topic-14-7-2)** [expose a tenant-authorization bug](QA-14.7.2-expose-a-tenant-authorization-bug.md#topic-14-7-2)
- [ ] <a id="topic-14-7-3"></a> **[14.7.3](#topic-14-7-3)** [verify a worker crash does not lose accepted work or silently duplicate an external action](QA-14.7.3-verify-a-worker-crash-does-not-lose-accepted-work-or-silently-duplicate-an-external-action.md#topic-14-7-3)
- [ ] <a id="topic-14-7-4"></a> **[14.7.4](#topic-14-7-4)** [state unresolved external guarantees explicitly](QA-14.7.4-state-unresolved-external-guarantees-explicitly.md#topic-14-7-4)

<a id="chapter-15"></a>

## Chapter 15: Performance and Capacity Engineering

Metadata: **P1**

Measure the freight path through a morning rush. Follow queueing and stage timing to make one capacity change, then test where the service saturates again and apply the same reasoning to model-assisted invoice review.

<a id="topic-15-1"></a>

### 15.1 Performance measurement

- [ ] <a id="topic-15-1-1"></a> **[15.1.1](#topic-15-1-1)** [Define workload, payload distribution, concurrency, and arrival rate](QA-15.1.1-define-workload-payload-distribution-concurrency-and-arrival-rate.md#topic-15-1-1)
- [ ] <a id="topic-15-1-2"></a> **[15.1.2](#topic-15-1-2)** [Define warm/cold state, environment, and service objective before benchmarking](QA-15.1.2-define-warm-cold-state-environment-and-service-objective-before-benchmarking.md#topic-15-1-2)
- [ ] <a id="topic-15-1-3"></a> **[15.1.3](#topic-15-1-3)** [Distinguish throughput, response time, and queue wait](QA-15.1.3-distinguish-throughput-response-time-and-queue-wait.md#topic-15-1-3)

<a id="topic-15-2"></a>

### 15.2 Profiling

- [ ] <a id="topic-15-2-1"></a> **[15.2.1](#topic-15-2-1)** [CPU vs wall-clock time](QA-15.2.1-cpu-vs-wall-clock-time.md#topic-15-2-1)
- [ ] <a id="topic-15-2-2"></a> **[15.2.2](#topic-15-2-2)** [Allocation and memory growth](QA-15.2.2-allocation-and-memory-growth.md#topic-15-2-2)
- [ ] <a id="topic-15-2-3"></a> **[15.2.3](#topic-15-2-3)** [Event-loop blocking](QA-15.2.3-event-loop-blocking.md#topic-15-2-3)
- [ ] <a id="topic-15-2-4"></a> **[15.2.4](#topic-15-2-4)** [Database query plans](QA-15.2.4-database-query-plans.md#topic-15-2-4)
- [ ] <a id="topic-15-2-5"></a> **[15.2.5](#topic-15-2-5)** [Connection pools](QA-15.2.5-connection-pools.md#topic-15-2-5)
- [ ] <a id="topic-15-2-6"></a> **[15.2.6](#topic-15-2-6)** [Downstream spans](QA-15.2.6-downstream-spans.md#topic-15-2-6)
- [ ] <a id="topic-15-2-7"></a> **[15.2.7](#topic-15-2-7)** [Serialization overhead](QA-15.2.7-serialization-overhead.md#topic-15-2-7)
- [ ] <a id="topic-15-2-8"></a> **[15.2.8](#topic-15-2-8)** [Profile before optimizing](QA-15.2.8-profile-before-optimizing.md#topic-15-2-8)

<a id="topic-15-3"></a>

### 15.3 Load behavior

- [ ] <a id="topic-15-3-1"></a> **[15.3.1](#topic-15-3-1)** [Little's law under its assumptions](QA-15.3.1-little-s-law-under-its-assumptions.md#topic-15-3-1)
- [ ] <a id="topic-15-3-2"></a> **[15.3.2](#topic-15-3-2)** [Utilization and queueing](QA-15.3.2-utilization-and-queueing.md#topic-15-3-2)
- [ ] <a id="topic-15-3-3"></a> **[15.3.3](#topic-15-3-3)** [Saturation](QA-15.3.3-saturation.md#topic-15-3-3)
- [ ] <a id="topic-15-3-4"></a> **[15.3.4](#topic-15-3-4)** [Bottleneck migration](QA-15.3.4-bottleneck-migration.md#topic-15-3-4)
- [ ] <a id="topic-15-3-5"></a> **[15.3.5](#topic-15-3-5)** [Retry amplification](QA-15.3.5-retry-amplification.md#topic-15-3-5)
- [ ] <a id="topic-15-3-6"></a> **[15.3.6](#topic-15-3-6)** [Coordinated omission](QA-15.3.6-coordinated-omission.md#topic-15-3-6)
- [ ] <a id="topic-15-3-7"></a> **[15.3.7](#topic-15-3-7)** [Overload protection](QA-15.3.7-overload-protection.md#topic-15-3-7)

<a id="topic-15-4"></a>

### 15.4 Capacity controls

- [ ] <a id="topic-15-4-1"></a> **[15.4.1](#topic-15-4-1)** [Bounded queues and concurrency](QA-15.4.1-bounded-queues-and-concurrency.md#topic-15-4-1)
- [ ] <a id="topic-15-4-2"></a> **[15.4.2](#topic-15-4-2)** [Backpressure](QA-15.4.2-backpressure.md#topic-15-4-2)
- [ ] <a id="topic-15-4-3"></a> **[15.4.3](#topic-15-4-3)** [Admission control](QA-15.4.3-admission-control.md#topic-15-4-3)
- [ ] <a id="topic-15-4-4"></a> **[15.4.4](#topic-15-4-4)** [Per-tenant fairness and quotas](QA-15.4.4-per-tenant-fairness-and-quotas.md#topic-15-4-4)
- [ ] <a id="topic-15-4-5"></a> **[15.4.5](#topic-15-4-5)** [Load shedding](QA-15.4.5-load-shedding.md#topic-15-4-5)
- [ ] <a id="topic-15-4-6"></a> **[15.4.6](#topic-15-4-6)** [Autoscaling limits](QA-15.4.6-autoscaling-limits.md#topic-15-4-6)
- [ ] <a id="topic-15-4-7"></a> **[15.4.7](#topic-15-4-7)** [Show behavior when dependencies cannot keep up](QA-15.4.7-show-behavior-when-dependencies-cannot-keep-up.md#topic-15-4-7)

<a id="topic-15-5"></a>

### 15.5 GenAI performance

- [ ] <a id="topic-15-5-1"></a> **[15.5.1](#topic-15-5-1)** [Time to first token](QA-15.5.1-time-to-first-token.md#topic-15-5-1)
- [ ] <a id="topic-15-5-2"></a> **[15.5.2](#topic-15-5-2)** [Inter-token latency](QA-15.5.2-inter-token-latency.md#topic-15-5-2)
- [ ] <a id="topic-15-5-3"></a> **[15.5.3](#topic-15-5-3)** [Total task latency](QA-15.5.3-total-task-latency.md#topic-15-5-3)
- [ ] <a id="topic-15-5-4"></a> **[15.5.4](#topic-15-5-4)** [Retrieval, reranker, and tool time](QA-15.5.4-retrieval-reranker-and-tool-time.md#topic-15-5-4)
- [ ] <a id="topic-15-5-5"></a> **[15.5.5](#topic-15-5-5)** [Token throughput](QA-15.5.5-token-throughput.md#topic-15-5-5)
- [ ] <a id="topic-15-5-6"></a> **[15.5.6](#topic-15-5-6)** [Concurrent sessions](QA-15.5.6-concurrent-sessions.md#topic-15-5-6)
- [ ] <a id="topic-15-5-7"></a> **[15.5.7](#topic-15-5-7)** [Cancellation waste](QA-15.5.7-cancellation-waste.md#topic-15-5-7)
- [ ] <a id="topic-15-5-8"></a> **[15.5.8](#topic-15-5-8)** [Evaluate quality and cost with performance](QA-15.5.8-evaluate-quality-and-cost-with-performance.md#topic-15-5-8)

<a id="topic-15-6"></a>

### 15.6 Drill

- [ ] <a id="topic-15-6-1"></a> **[15.6.1](#topic-15-6-1)** [publish a reproducible baseline, locate one bottleneck, make one justified change, and compare throughput, p95/p99, error rate, resource use, quality, and cost](QA-15.6.1-publish-a-reproducible-baseline-and-compare-one-change.md#topic-15-6-1)
- [ ] <a id="topic-15-6-2"></a> **[15.6.2](#topic-15-6-2)** [identify the next saturation point](QA-15.6.2-identify-the-next-saturation-point.md#topic-15-6-2)

<a id="chapter-16"></a>

## Chapter 16: Engineering Ownership, Codebases and Communication

Metadata: **P0/P1**

Take an unfamiliar freight repository from a reproducible bug to a reviewed feature release. Use the same change to practice design judgment, cross-version compatibility, recovery, and a clear handoff.

<a id="topic-16-1"></a>

### 16.1 Working in an unfamiliar codebase

- [ ] <a id="topic-16-1-1"></a> **[16.1.1](#topic-16-1-1)** [Set up an existing project](QA-16.1.1-set-up-an-existing-project.md#topic-16-1-1)
- [ ] <a id="topic-16-1-2"></a> **[16.1.2](#topic-16-1-2)** [Trace a request or job through its layers](QA-16.1.2-trace-a-request-or-job-through-its-layers.md#topic-16-1-2)
- [ ] <a id="topic-16-1-3"></a> **[16.1.3](#topic-16-1-3)** [Inspect history and tests](QA-16.1.3-inspect-history-and-tests.md#topic-16-1-3)
- [ ] <a id="topic-16-1-4"></a> **[16.1.4](#topic-16-1-4)** [Reproduce a bug](QA-16.1.4-reproduce-a-bug.md#topic-16-1-4)
- [ ] <a id="topic-16-1-5"></a> **[16.1.5](#topic-16-1-5)** [Make a narrow compatibility-preserving fix](QA-16.1.5-make-a-narrow-compatibility-preserving-fix.md#topic-16-1-5)

<a id="topic-16-2"></a>

### 16.2 Maintainable design

- [ ] <a id="topic-16-2-1"></a> **[16.2.1](#topic-16-2-1)** [Cohesive modules and domain boundaries](QA-16.2.1-cohesive-modules-and-domain-boundaries.md#topic-16-2-1)
- [ ] <a id="topic-16-2-2"></a> **[16.2.2](#topic-16-2-2)** [Dependency direction](QA-16.2.2-dependency-direction.md#topic-16-2-2)
- [ ] <a id="topic-16-2-3"></a> **[16.2.3](#topic-16-2-3)** [Explicit interfaces](QA-16.2.3-explicit-interfaces.md#topic-16-2-3)
- [ ] <a id="topic-16-2-4"></a> **[16.2.4](#topic-16-2-4)** [Error handling](QA-16.2.4-error-handling.md#topic-16-2-4)
- [ ] <a id="topic-16-2-5"></a> **[16.2.5](#topic-16-2-5)** [Incremental refactoring](QA-16.2.5-incremental-refactoring.md#topic-16-2-5)
- [ ] <a id="topic-16-2-6"></a> **[16.2.6](#topic-16-2-6)** [Useful abstraction vs speculative generality](QA-16.2.6-useful-abstraction-vs-speculative-generality.md#topic-16-2-6)

<a id="topic-16-3"></a>

### 16.3 Design proposals

- [ ] <a id="topic-16-3-1"></a> **[16.3.1](#topic-16-3-1)** [User problem, requirements, and invariants](QA-16.3.1-user-problem-requirements-and-invariants.md#topic-16-3-1)
- [ ] <a id="topic-16-3-2"></a> **[16.3.2](#topic-16-3-2)** [Assumptions and options](QA-16.3.2-assumptions-and-options.md#topic-16-3-2)
- [ ] <a id="topic-16-3-3"></a> **[16.3.3](#topic-16-3-3)** [Decision and rationale](QA-16.3.3-decision-and-rationale.md#topic-16-3-3)
- [ ] <a id="topic-16-3-4"></a> **[16.3.4](#topic-16-3-4)** [Rollout and migration](QA-16.3.4-rollout-and-migration.md#topic-16-3-4)
- [ ] <a id="topic-16-3-5"></a> **[16.3.5](#topic-16-3-5)** [Observability and cost](QA-16.3.5-observability-and-cost.md#topic-16-3-5)
- [ ] <a id="topic-16-3-6"></a> **[16.3.6](#topic-16-3-6)** [Risks and unresolved questions](QA-16.3.6-risks-and-unresolved-questions.md#topic-16-3-6)
- [ ] <a id="topic-16-3-7"></a> **[16.3.7](#topic-16-3-7)** [Why a simpler option is sufficient or insufficient](QA-16.3.7-why-a-simpler-option-is-sufficient-or-insufficient.md#topic-16-3-7)

<a id="topic-16-4"></a>

### 16.4 Collaboration

- [ ] <a id="topic-16-4-1"></a> **[16.4.1](#topic-16-4-1)** [Readable pull requests](QA-16.4.1-readable-pull-requests.md#topic-16-4-1)
- [ ] <a id="topic-16-4-2"></a> **[16.4.2](#topic-16-4-2)** [Substantive code review](QA-16.4.2-substantive-code-review.md#topic-16-4-2)
- [ ] <a id="topic-16-4-3"></a> **[16.4.3](#topic-16-4-3)** [API and schema contracts](QA-16.4.3-api-and-schema-contracts.md#topic-16-4-3)
- [ ] <a id="topic-16-4-4"></a> **[16.4.4](#topic-16-4-4)** [Version compatibility](QA-16.4.4-version-compatibility.md#topic-16-4-4)
- [ ] <a id="topic-16-4-5"></a> **[16.4.5](#topic-16-4-5)** [Git conflicts, reverts, and bisect](QA-16.4.5-git-conflicts-reverts-and-bisect.md#topic-16-4-5)
- [ ] <a id="topic-16-4-6"></a> **[16.4.6](#topic-16-4-6)** [Dependency upgrades](QA-16.4.6-dependency-upgrades.md#topic-16-4-6)
- [ ] <a id="topic-16-4-7"></a> **[16.4.7](#topic-16-4-7)** [Communicate blockers early](QA-16.4.7-communicate-blockers-early.md#topic-16-4-7)

<a id="topic-16-5"></a>

### 16.5 Speaking and interview reasoning

- [ ] <a id="topic-16-5-1"></a> **[16.5.1](#topic-16-5-1)** [Concise headline → reasoning/evidence → trade-off](QA-16.5.1-concise-headline-reasoning-evidence-trade-off.md#topic-16-5-1)
- [ ] <a id="topic-16-5-2"></a> **[16.5.2](#topic-16-5-2)** [Ask clarifying questions](QA-16.5.2-ask-clarifying-questions.md#topic-16-5-2)
- [ ] <a id="topic-16-5-3"></a> **[16.5.3](#topic-16-5-3)** [Think aloud](QA-16.5.3-think-aloud.md#topic-16-5-3)
- [ ] <a id="topic-16-5-4"></a> **[16.5.4](#topic-16-5-4)** [Recover from a blank](QA-16.5.4-recover-from-a-blank.md#topic-16-5-4)
- [ ] <a id="topic-16-5-5"></a> **[16.5.5](#topic-16-5-5)** [Distinguish what you know from what you would investigate](QA-16.5.5-distinguish-what-you-know-from-what-you-would-investigate.md#topic-16-5-5)
- [ ] <a id="topic-16-5-6"></a> **[16.5.6](#topic-16-5-6)** [Use recorded explanations and realistic mocks to identify conditions affecting fluency](QA-16.5.6-use-recorded-explanations-and-realistic-mocks-to-identify-conditions-affecting-fluency.md#topic-16-5-6)

<a id="topic-16-6"></a>

### 16.6 Ownership under ambiguity

- [ ] <a id="topic-16-6-1"></a> **[16.6.1](#topic-16-6-1)** [Decompose a feature](QA-16.6.1-decompose-a-feature.md#topic-16-6-1)
- [ ] <a id="topic-16-6-2"></a> **[16.6.2](#topic-16-6-2)** [Identify risky assumptions and dependencies](QA-16.6.2-identify-risky-assumptions-and-dependencies.md#topic-16-6-2)
- [ ] <a id="topic-16-6-3"></a> **[16.6.3](#topic-16-6-3)** [Estimate with uncertainty](QA-16.6.3-estimate-with-uncertainty.md#topic-16-6-3)
- [ ] <a id="topic-16-6-4"></a> **[16.6.4](#topic-16-6-4)** [Negotiate scope](QA-16.6.4-negotiate-scope.md#topic-16-6-4)
- [ ] <a id="topic-16-6-5"></a> **[16.6.5](#topic-16-6-5)** [Communicate incident status: impact, mitigation, and next update](QA-16.6.5-communicate-incident-status-impact-mitigation-and-next-update.md#topic-16-6-5)

<a id="topic-16-7"></a>

### 16.7 Feature-delivery drill in an unfamiliar repository

- [ ] <a id="topic-16-7-1"></a> **[16.7.1](#topic-16-7-1)** [Write a short design note](QA-16.7.1-write-a-short-design-note.md#topic-16-7-1)
- [ ] <a id="topic-16-7-2"></a> **[16.7.2](#topic-16-7-2)** [Implement the feature with targeted tests](QA-16.7.2-implement-the-feature-with-targeted-tests.md#topic-16-7-2)
- [ ] <a id="topic-16-7-3"></a> **[16.7.3](#topic-16-7-3)** [Explain migration and compatibility decisions](QA-16.7.3-explain-migration-and-compatibility-decisions.md#topic-16-7-3)
- [ ] <a id="topic-16-7-4"></a> **[16.7.4](#topic-16-7-4)** [Produce a reviewable diff](QA-16.7.4-produce-a-reviewable-diff.md#topic-16-7-4)
- [ ] <a id="topic-16-7-5"></a> **[16.7.5](#topic-16-7-5)** [Provide deployment and recovery instructions](QA-16.7.5-provide-deployment-and-recovery-instructions.md#topic-16-7-5)
- [ ] <a id="topic-16-7-6"></a> **[16.7.6](#topic-16-7-6)** [Explain the change to another engineer](QA-16.7.6-explain-the-change-to-another-engineer.md#topic-16-7-6)

<a id="chapter-17"></a>

## Chapter 17: Integrated Implementation and Recovery Exercises

Metadata: **P1**

*These connect the topics above. Extend existing suitable projects instead of building unrelated demos for every tool. Use reproducible environments and synthetic/anonymized data; never intentionally disrupt a live service for a drill.*

<a id="topic-17-1"></a>

### 17.1 Backend system: multi-tenant asynchronous processing

- [ ] <a id="topic-17-1-1"></a> **[17.1.1](#topic-17-1-1)** [Define a concrete domain (orders, bookings, notifications, or document jobs), business invariants, workload, API contract, state transitions, and service objectives](QA-17.1.1-define-the-freight-domain-and-contract.md#topic-17-1-1)
- [ ] <a id="topic-17-1-2"></a> **[17.1.2](#topic-17-1-2)** [Implement authentication/tenant authorization, relational schema/migrations, idempotent APIs, transactional job publication, workers, retries, deduplication, replay, and reconciliation](QA-17.1.2-implement-the-multi-tenant-worker.md#topic-17-1-2)
- [ ] <a id="topic-17-1-3"></a> **[17.1.3](#topic-17-1-3)** [Add real-database/worker integration tests, concurrency/failure tests, structured logs, metrics, traces, load tests, and a reproducible deployment](QA-17.1.3-test-and-observe-the-real-dependencies.md#topic-17-1-3)
- [ ] <a id="topic-17-1-4"></a> **[17.1.4](#topic-17-1-4)** [Crash after commit but before publish, and after a side effect but before ack; introduce a slow dependency, duplicate delivery, tenant-access attempt, and a schema change under traffic](QA-17.1.4-inject-failures-and-change-the-schema.md#topic-17-1-4)
- [ ] <a id="topic-17-1-5"></a> **[17.1.5](#topic-17-1-5)** [Mitigate and recover; execute rollback or roll-forward and restore a backup into a clean environment; verify invariants and quantify any loss/duplication within the stated guarantees](QA-17.1.5-recover-and-restore-into-a-clean-environment.md#topic-17-1-5)
- [ ] <a id="topic-17-1-6"></a> **[17.1.6](#topic-17-1-6)** [Keep architecture/decision notes, benchmark conditions/results, runbook, recovery evidence, and one postmortem](QA-17.1.6-keep-decisions-evidence-and-a-postmortem.md#topic-17-1-6)

<a id="topic-17-2"></a>

### 17.2 GenAI system: permission-aware retrieval plus durable actions

- [ ] <a id="topic-17-2-1"></a> **[17.2.1](#topic-17-2-1)** [Build document ingestion and a retrieval baseline with provenance/citations, incremental updates/deletions, tenant/document ACLs, and explicit unanswerable-question behavior](QA-17.2.1-build-permission-aware-document-retrieval.md#topic-17-2-1)
- [ ] <a id="topic-17-2-2"></a> **[17.2.2](#topic-17-2-2)** [Compare lexical/dense/hybrid retrieval and reranking on a versioned dataset; tune on development examples and report held-out retrieval, answer-quality, permission, latency, and cost results](QA-17.2.2-compare-and-evaluate-retrieval-strategies.md#topic-17-2-2)
- [ ] <a id="topic-17-2-3"></a> **[17.2.3](#topic-17-2-3)** [Add one justified tool workflow with typed state, validated/authorized tools, persisted execution, bounded retries/budgets, and approval for a consequential action](QA-17.2.3-build-an-approved-durable-tool-workflow.md#topic-17-2-3)
- [ ] <a id="topic-17-2-4"></a> **[17.2.4](#topic-17-2-4)** [Interrupt and resume execution; change document permissions; simulate stale indexes, provider outage, malformed tool arguments, malicious retrieved instructions, and partial streams](QA-17.2.4-interrupt-resume-and-test-degraded-inputs.md#topic-17-2-4)
- [ ] <a id="topic-17-2-5"></a> **[17.2.5](#topic-17-2-5)** [Demonstrate that revocation is enforced even before re-indexing completes, tool retries preserve defined side-effect guarantees, and caches/checkpoints/traces respect tenant boundaries](QA-17.2.5-verify-revocation-effects-and-tenant-isolation.md#topic-17-2-5)
- [ ] <a id="topic-17-2-6"></a> **[17.2.6](#topic-17-2-6)** [Compare the agent with a fixed workflow; publish failure analysis, trade-offs, limitations, operating instructions, and measured cost per successful task](QA-17.2.6-compare-adaptive-and-fixed-workflows.md#topic-17-2-6)

<a id="topic-17-3"></a>

### 17.3 Evidence shared across both exercises

- [ ] <a id="topic-17-3-1"></a> **[17.3.1](#topic-17-3-1)** [README with reproducible setup, pinned environment, architecture, threat model, API/schema contracts, and explicit assumptions](QA-17.3.1-publish-reproducible-setup-and-contracts.md#topic-17-3-1)
- [ ] <a id="topic-17-3-2"></a> **[17.3.2](#topic-17-3-2)** [CI plus meaningful tests/evaluations; design decisions and alternatives; deployment/recovery instructions; reproducible performance/quality reports with data provenance](QA-17.3.2-run-ci-and-publish-reproducible-evidence.md#topic-17-3-2)
- [ ] <a id="topic-17-3-3"></a> **[17.3.3](#topic-17-3-3)** [Explain the system without notes, change one requirement live, identify what breaks first at higher load, and defend what you would simplify or redesign](QA-17.3.3-defend-the-system-and-adapt-a-requirement.md#topic-17-3-3)
- [ ] <a id="topic-17-3-4"></a> **[17.3.4](#topic-17-3-4)** [Label demonstrations and simulated scale honestly; a local load test or prototype is evidence of that experiment, not production operating experience](QA-17.3.4-label-demonstrations-and-simulated-scale-honestly.md#topic-17-3-4)
