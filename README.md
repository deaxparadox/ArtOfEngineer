# ArtOfEngineer

A growing library of lessons on programming, backend systems, and generative AI.

Choose a subject below, expand a chapter, and open a lesson directly. This index lists available content; each full roadmap also includes topics planned for later.

| Subject | What you can explore | Lessons | Full roadmap |
| --- | --- | --- | --- |
| Backend | Databases, API design, system design, and object-oriented design | [Browse](#backend) | [Roadmap](docs/backend/README.md) |
| GenAI | Machine learning, deep learning, and text representation | [Browse](#genai) | [Roadmap](docs/gen_ai/README.md) |
| Python | Language foundations, intermediate Python, and engineering tools | [Browse](#python) | [Roadmap](docs/python/README.md) |
| Rust | Language goals, release channels, editions, and documentation | [Browse](#rust) | [Roadmap](docs/rust/README.md) |
| SDE | Problem solving, Python and async, SQL, and engineering preparation | [Browse](#sde) | [Roadmap](docs/sde/README.md) |

## Browse lessons

<a id="backend"></a>

<details>
<summary><h3>Backend</h3></summary>

<blockquote>

[Full Backend roadmap](docs/backend/README.md)


<details>
<summary><h4>Part 1: Database</h4></summary>
<blockquote>
<details>
<summary>Chapter 5: Database Fundamentals</summary>

- [5.1 Data, information, DBMS, and file vs database storage](docs/backend/p1c5.1-data-information.md)
- [5.2 Block, object, and file storage](docs/backend/p1c5.2-block-object-and-file-storage.md)

</details>
</blockquote>
</details>


<details>
  <summary><h4>Part 2: System Design, High-Level Design (HLD)</h4></summary>
  <blockquote>
  <details>
  <summary>Chapter 15: System Design Fundamentals</summary>

  - [High-level vs low-level design](docs/backend/p2c151.md)
  - [Functional vs non-functional requirements](docs/backend/p2c152.md)
  - [Scalability, availability, reliability, latency, and throughput](docs/backend/p2c153.md)
  - [SLI, SLO, SLA, and error budgets](docs/backend/p2c154.md)
  - [Back-of-the-envelope estimation](docs/backend/p2c155.md)
  - [A framework for approaching system design problems](docs/backend/p2c156.md)

  </details>

  <details>
  <summary>Chapter 16: API Design</summary>

  - [REST principles, resources, safe methods, and idempotency](docs/backend/p2c161.md)
  - [Versioning, pagination, filtering, sorting, and error formats](docs/backend/p2c162.md)
  - [OpenAPI and API-first design](docs/backend/p2c163.md)
  - [GraphQL, resolvers, batching, and the N+1 problem](docs/backend/p2c164.md)
  - [WebSockets and server-sent events](docs/backend/p2c166.md)
  - [Webhooks](docs/backend/p2c167.md)
  - [Idempotency keys, retries, and timeouts](docs/backend/p2c168.md)
  - [Backward compatibility and deprecation](docs/backend/p2c169.md)

  </details>

  <details>
  <summary>Chapter 17: Load Balancing, Proxies, and Traffic Management</summary>

  [Read the chapter](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md)

  - [Layer 4 vs Layer 7 load balancing](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#32-layer-4-versus-layer-7-in-motion)
  - [Load-balancing algorithms](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#33-algorithms-how-the-balancer-chooses)
  - [Health checks, sticky sessions, and session management](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#34-health-checks-and-keeping-bad-servers-out)
  - [Reverse proxies, API gateways, and service meshes](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#36-reverse-proxies-gateways-and-meshes-in-practice)
  - [CDNs and edge delivery](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#37-cdn-and-edge-delivery)
  - [Rate-limiting algorithms](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#38-rate-limiting-the-algorithms)
  - [Throttling, backpressure, and load shedding](docs/backend/p2c17-Load-Balancing-Proxies-and-Traffic-Management.md#39-throttling-backpressure-and-load-shedding)

  </details>

  <details>
  <summary>Chapter 18: Resilience Patterns</summary>

  [Read the chapter](docs/backend/p2c18-Resilience-Patterns.md)

  - [Timeouts](docs/backend/p2c18-Resilience-Patterns.md#1-the-opening-headache-and-timeouts)
  - [Retries, exponential backoff, and jitter](docs/backend/p2c18-Resilience-Patterns.md#2-retries-exponential-backoff-and-jitter)
  - [Circuit breakers and bulkheads](docs/backend/p2c18-Resilience-Patterns.md#3-circuit-breakers-and-bulkheads)
  - [Fallbacks and graceful degradation](docs/backend/p2c18-Resilience-Patterns.md#4-fallbacks-and-graceful-degradation)
  - [Redundancy, failover, and multi-region design](docs/backend/p2c18-Resilience-Patterns.md#5-redundancy-failover-multi-az-and-multi-region-design)
  - [Health checks and heartbeats](docs/backend/p2c18-Resilience-Patterns.md#6-health-checks-and-heartbeats)
  - [Idempotency and exactly-once illusions](docs/backend/p2c18-Resilience-Patterns.md#7-idempotency-and-the-exactly-once-illusion)
  - [Dead letter queues](docs/backend/p2c18-Resilience-Patterns.md#8-dead-letter-queues)
  - [Chaos and failure-mode thinking](docs/backend/p2c18-Resilience-Patterns.md#9-chaos-and-failure-mode-thinking)

  </details>

  <details>
  <summary>Chapter 19: Large-Scale Design Case Studies</summary>

  [Read the chapter](docs/backend/p2c19.md)

  - [URL shortener](docs/backend/p2c19.md#2-case-study-1-url-shortener)
  - [Rate limiter](docs/backend/p2c19.md#3-case-study-2-rate-limiter)
  - [Key-value store](docs/backend/p2c19.md#4-case-study-3-key-value-store)
  - [Chat and messaging](docs/backend/p2c19.md#5-case-study-4-chat-and-messaging-system)
  - [Notifications](docs/backend/p2c19.md#6-case-study-5-notification-system)
  - [News feed and timeline](docs/backend/p2c19.md#7-case-study-6-news-feed-and-timeline)
  - [Social graph](docs/backend/p2c19.md#8-case-study-7-social-graph)
  - [File storage and sharing](docs/backend/p2c19.md#9-case-study-8-file-storage-and-sharing)
  - [Video streaming](docs/backend/p2c19.md#10-case-study-9-video-streaming)
  - [Ride-hailing and location services](docs/backend/p2c19.md#11-case-study-10-ride-hailing-and-location-services)
  - [Search autocomplete](docs/backend/p2c19.md#12-case-study-11-search-autocomplete)
  - [Payments](docs/backend/p2c19.md#13-case-study-12-payment-system)
  - [Ticket and seat booking](docs/backend/p2c19.md#14-case-study-13-ticket-and-seat-booking)
  - [Web crawler](docs/backend/p2c19.md#15-case-study-14-web-crawler)
  - [Distributed ID generator](docs/backend/p2c19.md#16-case-study-15-distributed-id-generator)
  - [Distributed lock service](docs/backend/p2c19.md#17-case-study-16-distributed-lock-service)
  - [Systems with LLM and RAG components](docs/backend/p2c19.md#18-case-study-17-systems-with-llm-and-rag-components)

  </details>

  <details>
  <summary>Chapter 20: Advanced Distributed Systems Concepts</summary>

  [Read the chapter](docs/backend/P2c20.md)

  - [Time, clocks, and ordering](docs/backend/P2c20.md#2-time-clocks-and-ordering)
  - [Leases, fencing, and coordination services](docs/backend/P2c20.md#3-leases-fencing-and-coordination-services)
  - [Quorums, read repair, and anti-entropy](docs/backend/P2c20.md#4-quorums-read-repair-and-anti-entropy)
  - [Consistency vs availability](docs/backend/P2c20.md#5-consistency-versus-availability)
  - [Probabilistic data structures](docs/backend/P2c20.md#6-probabilistic-data-structures)
  - [CRDTs and conflict resolution](docs/backend/P2c20.md#7-crdts-and-conflict-resolution)
  - [Multi-region active-active design](docs/backend/P2c20.md#8-multi-region-active-active-design)

  </details>
  </blockquote>
  </details>

  <details>
  <summary><h4>Part 3: Low-Level Design (LLD)</h4></summary>
  <blockquote>
  <details>
  <summary>Chapter 21: Object-Oriented Design Foundations</summary>

  [Read the chapter](docs/backend/p2c21.md)

  - [Objects, classes, and encapsulation](docs/backend/p2c21.md#2-objects-classes-and-encapsulation)
  - [Constructors and keeping objects valid](docs/backend/p2c21.md#3-constructors-and-keeping-objects-valid)
  - [Abstraction, interfaces, and abstract types](docs/backend/p2c21.md#4-abstraction-interfaces-and-abstract-types)
  - [Polymorphism](docs/backend/p2c21.md#5-polymorphism)
  - [Inheritance and its limits](docs/backend/p2c21.md#6-inheritance-and-its-limits)
  - [Association, aggregation, and composition](docs/backend/p2c21.md#7-association-aggregation-and-composition)
  - [Procedural vs object-oriented thinking](docs/backend/p2c21.md#8-procedural-versus-object-oriented-thinking)

  </details>
  <details>
  <summary>Chapter 25: Concurrency in LLD</summary>

  [Chapter index](docs/backend/QA-25-concurrency-in-lld.md)

  - [25.1 Thread-safe classes and immutability](docs/backend/QA-25.1-thread-safe-classes-and-immutability.md)
  - [25.2 Locks, semaphores, and concurrent collections](docs/backend/QA-25.2-locks-semaphores-and-concurrent-collections.md)
  - [25.3 Races, deadlocks, livelocks, and starvation](docs/backend/QA-25.3-races-deadlocks-livelocks-and-starvation.md)
  - [25.4 Producer-consumer, reader-writer, and thread pools](docs/backend/QA-25.4-producer-consumer-reader-writer-and-thread-pools.md)
  - [25.5 Preventing double booking and lost updates](docs/backend/QA-25.5-preventing-double-booking-and-lost-updates.md)

  </details>
  <details>
  <summary>Chapter 26: Error Handling, Validation, and Logging in Code</summary>

  [Chapter index](docs/backend/QA-26-error-handling-validation-and-logging.md)

  - [26.1 Exceptions vs error values, failure propagation](docs/backend/QA-26.1-exceptions-error-values-and-failure-propagation.md)
  - [26.2 Input validation, invariants, defensive programming](docs/backend/QA-26.2-input-validation-invariants-and-defensive-programming.md)
  - [26.3 Logging levels, structured logging, correlation IDs](docs/backend/QA-26.3-logging-structured-logs-and-correlation-ids.md)
  - [26.4 Configuration management in code](docs/backend/QA-26.4-configuration-management-in-code.md)

  </details>
  </blockquote>
  </details>
  </blockquote>
</details>

---

<a id="genai"></a>

<details>
<summary><h3>GenAI</h3></summary>

<blockquote>

[Full GenAI roadmap](docs/gen_ai/README.md)

<details>
<summary>Chapter 3: Machine Learning Fundamentals</summary>

- [3.1 Supervised vs unsupervised learning](docs/gen_ai/p2c3.1-supervised-vs-unsupervised-learning.md)
- [3.2 Train, validation, and test splits](docs/gen_ai/p2c3.2-train-validation-and-test-splits.md)
- [3.3 Linear regression](docs/gen_ai/p2c3.3-linear-regression.md)
- [3.4 Logistic regression](docs/gen_ai/p2c3.4-logistic-regression.md)
- [3.5 Loss functions](docs/gen_ai/p2c3.5-loss-function.md)

</details>

<details>
<summary>Chapter 4: Deep Learning Fundamentals</summary>

[Read the chapter](docs/gen_ai/QA-Deep-Learning-Fundamentals.md)

- [4.1 Perceptrons and multilayer perceptrons](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#41-perceptron-and-multilayer-perceptron)
- [4.2 Activation functions](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#42-activation-functions)
- [4.3 Forward pass and backpropagation](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#43-forward-pass-and-backpropagation)
- [4.4 Weight initialization](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#44-weight-initialization)
- [4.5 Batch normalization and layer normalization](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#45-normalization-batch-norm-layer-norm)
- [4.6 Dropout](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#46-dropout)
- [4.7 PyTorch tensors, autograd, modules, and training loops](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#47-pytorch-tensors-autograd-nnmodule-training-loop)
- [4.8 Convolutional neural networks](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#48-convolutional-neural-networks)
- [4.9 RNN, LSTM, and GRU](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#49-rnn-lstm-gru)
- [4.10 Sequence-to-sequence models](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#410-sequence-to-sequence-models)
- [4.11 Word embeddings: word2vec and GloVe](docs/gen_ai/QA-Deep-Learning-Fundamentals.md#411-word-embeddings-word2vec-glove)

</details>

<details>
<summary>Chapter 5: Text Representation</summary>

[Read the chapter](docs/gen_ai/QA-Text-Representation.md)

- [5.1 Tokenization](docs/gen_ai/QA-Text-Representation.md#51-tokenization)
  - [5.1.1 Byte-Pair Encoding](docs/gen_ai/QA-Text-Representation.md#511-byte-pair-encoding-bpe)
  - [5.1.2 WordPiece](docs/gen_ai/QA-Text-Representation.md#512-wordpiece)
  - [5.1.3 Unigram and SentencePiece](docs/gen_ai/QA-Text-Representation.md#513-unigram-and-sentencepiece)
- [5.2 Vocabulary and special tokens](docs/gen_ai/QA-Text-Representation.md#52-vocabulary-and-special-tokens)
- [5.3 Token embeddings](docs/gen_ai/QA-Text-Representation.md#53-token-embeddings)

</details>

</blockquote>

</details>

---

<a id="python"></a>

<details>
<summary><h3>Python</h3></summary>

<blockquote>

[Full Python roadmap](docs/python/README.md)

#### Part 1: Python Basics

<details>
<summary>Chapter 1: First Program and Syntax</summary>

- [1.1 Your first program with print()](docs/python/p1c1.1-print.md)
- [1.2 Comments and docstrings](docs/python/p1c1.2-comments-and-docstrings.md)
- [1.3 Indentation rules](docs/python/p1c1.3-indentation-rules.md)
- [1.4 Statements, expressions, and line continuation](docs/python/p1c1.4-statements-expressions-and-line-continuation.md)
- [1.5 Identifiers and naming rules](docs/python/p1c1.5-identifiers-and-naming-rules.md)
- [1.6 Keywords and soft keywords](docs/python/p1c1.6-keywords-and-soft-keywords.md)
- [1.7 PEP 8 introduction](docs/python/p1c1.7-pep-8-introduction.md)

</details>

<details>
<summary>Chapter 2: Variables and Data Types</summary>

- [2.1 Variables, assignment, and swapping](docs/python/p1c2.1-variables-and-assignment.md)
- [2.2 Dynamic typing and `type()`](docs/python/p1c2.2-dynamic-typing-and-type.md)
- [2.3 Names, objects, identity, and equality](docs/python/p1c2.3-names-objects-identity-and-equality.md)
- [2.4 Mutable and immutable objects](docs/python/p1c2.4-mutable-and-immutable-objects.md)
- [2.5 Aliasing and shared objects](docs/python/p1c2.5-aliasing-and-shared-objects.md)
- [2.6 Numbers: `int`, `float`, and `complex`](docs/python/p1c2.6-integer-float-and-complex-numbers.md)
- [2.7 Booleans and `None`](docs/python/p1c2.7-booleans-and-none.md)
- [2.8 Type conversion and casting](docs/python/p1c2.8-type-conversion.md)
- [2.9 Floating-point precision issues](docs/python/p1c2.9-floating-point-precision.md)
- [2.10 `Decimal` and `Fraction` (introduction)](docs/python/p1c2.10-decimal-and-fraction-overview.md)
- [2.11 Constants by convention](docs/python/p1c2.11-constants-by-convention.md)

</details>

<details>
<summary>Chapter 3: Operators</summary>

- [3.1 Arithmetic operators](docs/python/p1c3.1-arithmetic-operators.md)
- [3.2 Comparisons and chained comparisons](docs/python/p1c3.2-comparisons-and-chained-comparisons.md)
- [3.3 Logical operators and short-circuiting](docs/python/p1c3.3-logical-operators-and-short-circuiting.md)
- [3.4 Bitwise operators](docs/python/p1c3.4-bitwise-operators.md)
- [3.5 Assignment and augmented assignment](docs/python/p1c3.5-assignment-and-augmented-assignment.md)
- [3.6 Identity and membership](docs/python/p1c3.6-identity-and-membership.md)
- [3.7 The walrus operator `:=`](docs/python/p1c3.7-walrus-assignment-expression.md)
- [3.8 Operator precedence](docs/python/p1c3.8-operator-precedence.md)
- [3.9 Truthiness and falsiness](docs/python/p1c3.9-truthiness-and-falsiness.md)

</details>

<details>
<summary>Chapter 4: Strings</summary>

- [4.1 Creating strings](docs/python/p1c4.1-creating-strings.md)
- [4.2 Escape sequences](docs/python/p1c4.2-escape-sequences.md)
- [4.3 String indexing and slicing](docs/python/p1c4.3-string-indexing-and-slicing.md)
- [4.4 String immutability](docs/python/p1c4.4-string-immutability.md)
- [4.5 Common string methods](docs/python/p1c4.5-common-string-methods.md)
- [4.6 String formatting](docs/python/p1c4.6-string-formatting.md)
- [4.7 Template strings](docs/python/p1c4.7-template-strings.md)
- [4.8 Unicode, encodings, and bytes](docs/python/p1c4.8-unicode-encoding-and-bytes.md)

</details>

<details>
<summary>Chapter 5: Input and Output</summary>

- [5.1 `input()`](docs/python/p1c5.1-input.md)
- [5.2 `print()` arguments](docs/python/p1c5.2-print-arguments.md)
- [5.3 Formatted output](docs/python/p1c5.3-formatted-output.md)

</details>

<details>
<summary>Chapter 6: Control Flow</summary>

- [6.1 `if`, `elif`, and `else`](docs/python/p1c6.1-if-elif-and-else.md)
- [6.2 Conditional expressions](docs/python/p1c6.2-conditional-expressions.md)
- [6.3 `while` loops](docs/python/p1c6.3-while-loops.md)
- [6.4 `for` loops](docs/python/p1c6.4-for-loops.md)
- [6.5 `range()`](docs/python/p1c6.5-range.md)
- [6.6 `break` and `continue`](docs/python/p1c6.6-break-and-continue.md)
- [6.7 Loop `else`](docs/python/p1c6.7-loop-else.md)
- [6.8 `pass`](docs/python/p1c6.8-pass.md)
- [6.9 Nested loops](docs/python/p1c6.9-nested-loops.md)
- [6.10 Changing a collection while looping over it](docs/python/p1c6.10-mutation-during-iteration.md)
- [6.11 `match` and `case`: structural pattern matching](docs/python/p1c6.11-structural-pattern-matching.md)

</details>

<details>
<summary>Chapter 7: Data Structures: Lists and Tuples</summary>

- [7.1 Lists](docs/python/p1c7.1-lists.md)
- [7.2 Tuples and unpacking](docs/python/p1c7.2-tuples-and-unpacking.md)
- [7.3 Named tuples](docs/python/p1c7.3-named-tuples-overview.md)
- [7.4 Nested structures and shared mutation](docs/python/p1c7.4-nested-structures-and-shared-mutation.md)

</details>

<details>
<summary>Chapter 8: Data Structures: Dictionaries, Sets, and Frozen Types</summary>

- [8.1 Dictionaries](docs/python/p1c8.1-dictionaries.md)
- [8.2 Sets](docs/python/p1c8.2-sets.md)
- [8.3 `frozenset`](docs/python/p1c8.3-frozenset.md)
- [8.4 `frozendict`](docs/python/p1c8.4-frozendict.md)
- [8.5 Hashability](docs/python/p1c8.5-hashability.md)
- [8.6 Choosing a data structure](docs/python/p1c8.6-choosing-data-structures.md)

</details>

<details>
<summary>Chapter 9: Comprehensions and Iteration</summary>

- [9.1 List, dictionary, and set comprehensions](docs/python/p1c9.1-comprehensions.md)
- [9.2 Generator expressions](docs/python/p1c9.2-generator-expressions.md)
- [9.3 Nested comprehensions and conditionals](docs/python/p1c9.3-nested-comprehensions-and-conditionals.md)
- [9.4 Unpacking inside comprehensions](docs/python/p1c9.4-unpacking-in-comprehensions.md)
- [9.5 enumerate, zip, reversed, and sorted](docs/python/p1c9.5-enumerate-zip-reversed-and-sorted.md)
- [9.6 Iterables and iterators](docs/python/p1c9.6-iterables-and-iterators.md)
- [9.7 Aggregations, map, and filter](docs/python/p1c9.7-aggregation-map-and-filter.md)

</details>

<details>
<summary>Chapter 10: Functions</summary>

- [10.1 Defining and calling functions](docs/python/p1c10.1-defining-and-calling-functions.md)
- [10.2 Parameters and arguments](docs/python/p1c10.2-parameters-and-arguments.md)
- [10.3 Argument passing: mutation and rebinding](docs/python/p1c10.3-argument-passing-mutation-and-rebinding.md)
- [10.4 Default values and the mutable default pitfall](docs/python/p1c10.4-default-values-and-mutable-defaults.md)
- [10.5 Keyword arguments](docs/python/p1c10.5-keyword-arguments.md)
- [10.6 Positional-only and keyword-only parameters](docs/python/p1c10.6-positional-only-and-keyword-only-parameters.md)
- [10.7 `*args`, `**kwargs`, and call unpacking](docs/python/p1c10.7-args-kwargs-and-call-unpacking.md)
- [10.8 Return values and multiple returns](docs/python/p1c10.8-return-values-and-multiple-returns.md)
- [10.9 Function docstrings](docs/python/p1c10.9-function-docstrings.md)
- [10.10 Scope: LEGB, global, and nonlocal](docs/python/p1c10.10-scope-global-and-nonlocal.md)
- [10.11 Lambda functions](docs/python/p1c10.11-lambda-functions.md)
- [10.12 First-class functions](docs/python/p1c10.12-first-class-functions.md)
- [10.13 Recursion and the recursion limit](docs/python/p1c10.13-recursion-and-recursion-limit.md)
- [10.14 Annotations introduction](docs/python/p1c10.14-annotations-introduction.md)
- [10.15 First testing exercise](docs/python/p1c10.15-first-testing-exercise.md)

</details>

<details>
<summary>Chapter 11: Modules and Packages</summary>

- [11.1 Import forms](docs/python/p1c11.1-import-forms.md)
- [11.2 The module search path](docs/python/p1c11.2-module-search-path.md)
- [11.3 The `__main__` guard](docs/python/p1c11.3-main-guard.md)
- [11.4 Writing your own modules](docs/python/p1c11.4-writing-modules.md)
- [11.5 Packages and `__init__`.py](docs/python/p1c11.5-packages-and-init.md)
- [11.6 Relative and absolute imports](docs/python/p1c11.6-relative-and-absolute-imports.md)
- [11.7 Import side effects, caching, cycles, and shadowing](docs/python/p1c11.7-import-side-effects-caching-and-cycles.md)
- [11.8 Namespace packages](docs/python/p1c11.8-namespace-packages.md)
- [11.9 Explicit lazy imports](docs/python/p1c11.9-lazy-imports.md)
- [11.10 Discovering the standard library](docs/python/p1c11.10-discovering-the-standard-library.md)

</details>

<details>
<summary>Chapter 12: File Handling</summary>

- [12.1 open() and file modes](docs/python/p1c12.1-open-and-file-modes.md)
- [12.2 Text and binary files](docs/python/p1c12.2-text-and-binary-files.md)
- [12.3 Resource cleanup with with](docs/python/p1c12.3-with-context-managers.md)
- [12.4 Reading and writing methods](docs/python/p1c12.4-reading-and-writing-methods.md)
- [12.5 File encodings and explicit UTF-8](docs/python/p1c12.5-file-encodings.md)
- [12.6 pathlib.Path overview](docs/python/p1c12.6-pathlib-overview.md)
- [12.7 os and os.path overview](docs/python/p1c12.7-os-and-os-path-overview.md)
- [12.8 CSV, JSON, and TOML overview](docs/python/p1c12.8-csv-json-and-toml-overview.md)
- [12.9 Temporary files overview](docs/python/p1c12.9-temporary-files-overview.md)

</details>

<details>
<summary>Chapter 13: Errors and Exceptions</summary>

- [13.1 Syntax errors and runtime exceptions](docs/python/p1c13.1-syntax-errors-and-exceptions.md)
- [13.2 try, except, else, and finally](docs/python/p1c13.2-try-except-else-finally.md)
- [13.3 Handling multiple exception types](docs/python/p1c13.3-multiple-exception-handlers.md)
- [13.4 raise and exception chaining](docs/python/p1c13.4-raise-and-exception-chaining.md)
- [13.5 The built-in exception hierarchy](docs/python/p1c13.5-exception-hierarchy.md)
- [13.6 Custom exceptions](docs/python/p1c13.6-custom-exceptions.md)
- [13.7 assert and internal invariants](docs/python/p1c13.7-assert.md)
- [13.8 Exception groups and except*](docs/python/p1c13.8-exception-groups-and-except-star.md)
- [13.9 Exception notes with add_note()](docs/python/p1c13.9-exception-notes.md)
- [13.10 Improved error messages across Python versions](docs/python/p1c13.10-improved-error-messages.md)
- [13.11 Reading tracebacks](docs/python/p1c13.11-reading-tracebacks.md)

</details>

<details>
<summary>Chapter 14: Debugging Basics</summary>

- [14.1 Print debugging](docs/python/p1c14.1-print-debugging.md)
- [14.2 pdb and breakpoint() overview](docs/python/p1c14.2-pdb-and-breakpoint.md)
- [14.3 Attaching pdb to a running process](docs/python/p1c14.3-pdb-process-attach-overview.md)
- [14.4 IDE debuggers overview](docs/python/p1c14.4-ide-debuggers.md)
- [14.5 Logging introduction](docs/python/p1c14.5-logging-overview.md)

</details>

#### Part 2: Intermediate Python

<details>
<summary>Chapter 15: Object-Oriented Programming</summary>

- [15.1 Classes and objects](docs/python/p2c15.1-classes-and-objects.md)
- [15.2 `__init__` and self](docs/python/p2c15.2-init-and-self.md)
- [15.3 Instance and class attributes](docs/python/p2c15.3-instance-and-class-attributes.md)
- [15.4 Instance, class, and static methods](docs/python/p2c15.4-instance-class-and-static-methods.md)
- [15.5 Encapsulation and naming conventions](docs/python/p2c15.5-encapsulation-and-name-mangling.md)
- [15.6 Properties, setters, and deleters](docs/python/p2c15.6-properties.md)
- [15.7 Inheritance and super()](docs/python/p2c15.7-inheritance-and-super.md)
- [15.8 Method resolution order and multiple inheritance](docs/python/p2c15.8-mro-and-multiple-inheritance.md)
- [15.9 Mixins](docs/python/p2c15.9-mixins.md)
- [15.10 Polymorphism and duck typing](docs/python/p2c15.10-polymorphism-and-duck-typing.md)
- [15.11 Abstract base classes overview](docs/python/p2c15.11-abstract-base-classes-overview.md)
- [15.12 Composition versus inheritance](docs/python/p2c15.12-composition-and-inheritance.md)
- [15.13 `__slots__`](docs/python/p2c15.13-slots.md)

</details>

<details>
<summary>Chapter 16: Special (Dunder) Methods</summary>

- [16.1 `__str__` versus `__repr__`](docs/python/p2c16.1-str-and-repr.md)
- [16.2 Comparison and arithmetic methods](docs/python/p2c16.2-comparison-and-arithmetic-methods.md)
- [16.3 Container protocols](docs/python/p2c16.3-container-protocols.md)
- [16.4 Callable objects with `__call__`](docs/python/p2c16.4-callable-objects.md)
- [16.5 `__enter__` and `__exit__`](docs/python/p2c16.5-enter-and-exit.md)
- [16.6 `__eq__` and `__hash__`](docs/python/p2c16.6-equality-and-hashing.md)
- [16.7 `__bool__` and truth testing](docs/python/p2c16.7-boolean-protocol.md)
- [16.8 `__format__`](docs/python/p2c16.8-format-protocol.md)
- [16.9 Attribute access methods](docs/python/p2c16.9-attribute-access-methods.md)
- [16.10 Operator overloading best practices](docs/python/p2c16.10-operator-overloading-design.md)

</details>

<details>
<summary>Chapter 17: Dataclasses and Modern Data Modeling</summary>

- [17.1 Data-model design and invariants](docs/python/p2c17.1-data-model-design.md)
- [17.2 Dataclasses overview](docs/python/p2c17.2-dataclasses-overview.md)
- [17.3 Choosing a record representation](docs/python/p2c17.3-record-model-comparison.md)
- [17.4 Enums and flags overview](docs/python/p2c17.4-enum-overview.md)
- [17.5 Sentinel values](docs/python/p2c17.5-sentinel-values.md)

</details>

<details>
<summary>Chapter 18: Iterators and Generators</summary>

- [18.1 The iterator protocol](docs/python/p2c18.1-iterator-protocol.md)
- [18.2 Generator functions and yield](docs/python/p2c18.2-generator-functions-and-yield.md)
- [18.3 Delegation with yield from](docs/python/p2c18.3-yield-from.md)
- [18.4 Generator send, throw, and close](docs/python/p2c18.4-generator-send-throw-and-close.md)
- [18.5 Lazy evaluation and memory efficiency](docs/python/p2c18.5-lazy-evaluation-and-memory.md)
- [18.6 itertools overview](docs/python/p2c18.6-itertools-overview.md)
- [18.7 Infinite sequences](docs/python/p2c18.7-infinite-sequences.md)

</details>

<details>
<summary>Chapter 19: Decorators and Closures</summary>

- [19.1 Closures and variable capture](docs/python/p2c19.1-closures-and-variable-capture.md)
- [19.2 Function decorators](docs/python/p2c19.2-function-decorators.md)
- [19.3 Preserving metadata with functools.wraps](docs/python/p2c19.3-preserving-metadata-with-wraps.md)
- [19.4 Decorators with arguments](docs/python/p2c19.4-decorators-with-arguments.md)
- [19.5 Class decorators](docs/python/p2c19.5-class-decorators.md)
- [19.6 Stacking decorators](docs/python/p2c19.6-stacking-decorators.md)
- [19.7 Decorating methods](docs/python/p2c19.7-decorating-methods.md)
- [19.8 functools overview](docs/python/p2c19.8-functools-overview.md)

</details>

<details>
<summary>Chapter 20: Context Managers</summary>

- [20.1 with statement internals](docs/python/p2c20.1-with-statement-internals.md)
- [20.2 Class-based context managers](docs/python/p2c20.2-class-based-context-managers.md)
- [20.3 contextlib overview](docs/python/p2c20.3-contextlib-overview.md)
- [20.4 Parenthesized multiple contexts](docs/python/p2c20.4-parenthesized-multiple-contexts.md)
- [20.5 Async context managers introduction](docs/python/p2c20.5-async-context-manager-introduction.md)

</details>

<details>
<summary>Chapter 21: Type Hints (Static Typing)</summary>

- [21.1 Why type hints and what happens at runtime](docs/python/p2c21.1-why-type-hints.md)
- [21.2 Basic annotations](docs/python/p2c21.2-basic-annotations.md)
- [21.3 Common typing vocabulary](docs/python/p2c21.3-typing-vocabulary.md)
- [21.4 Built-in generics and union types](docs/python/p2c21.4-built-in-generics-and-unions.md)
- [21.5 Generics, TypeVar, ParamSpec, and TypeVarTuple](docs/python/p2c21.5-generics-typevar-paramspec-and-typevartuple.md)
- [21.6 Protocols and structural typing](docs/python/p2c21.6-protocols.md)
- [21.7 TypedDict, Required, and NotRequired](docs/python/p2c21.7-typeddict-required-and-notrequired.md)
- [21.8 Self, override, TypeGuard, and TypeIs](docs/python/p2c21.8-self-override-and-type-narrowing.md)
- [21.9 Modern generic and type alias syntax](docs/python/p2c21.9-modern-generics-and-type-aliases.md)
- [21.10 TypeForm](docs/python/p2c21.10-typeform.md)
- [21.11 Deferred annotations and annotationlib](docs/python/p2c21.11-deferred-annotations-and-annotationlib.md)
- [21.12 mypy and pyright overview](docs/python/p2c21.12-type-checker-overview.md)
- [21.13 A gradual typing strategy](docs/python/p2c21.13-gradual-typing-strategy.md)

</details>

<details>
<summary>Chapter 22: Standard Library Essentials</summary>

- [22.1 Filesystem and process utilities](docs/python/p2c22.1-filesystem-and-process-utilities.md)
- [22.2 Dates, times, and time zones](docs/python/p2c22.2-dates-times-and-time-zones.md)
- [22.3 Numbers, statistics, and randomness](docs/python/p2c22.3-numbers-statistics-and-randomness.md)
- [22.4 collections overview](docs/python/p2c22.4-collections-overview.md)
- [22.5 Heaps, bisection, arrays, and queues](docs/python/p2c22.5-heaps-bisection-arrays-and-queues.md)
- [22.6 Regular expressions overview](docs/python/p2c22.6-regular-expressions-overview.md)
- [22.7 Serialization and local storage overview](docs/python/p2c22.7-serialization-and-storage-overview.md)
- [22.8 CLI, logging, subprocess, and text helpers](docs/python/p2c22.8-cli-logging-subprocess-and-text.md)
- [22.9 Identifiers, hashes, HMAC, and Base64](docs/python/p2c22.9-identifiers-hashes-hmac-and-base64.md)
- [22.10 Networking and email overview](docs/python/p2c22.10-networking-and-email-overview.md)
- [22.11 Archives and compression overview](docs/python/p2c22.11-archives-and-compression.md)
- [22.12 Temporary resources, in-memory I/O, and binary structures](docs/python/p2c22.12-temporary-io-and-struct.md)
- [22.13 Graph, operator, copy, and inspection helpers](docs/python/p2c22.13-graph-operator-copy-and-inspection-helpers.md)
- [22.14 Standard-library CLI presentation](docs/python/p2c22.14-standard-library-cli-output.md)

</details>

<details>
<summary>Chapter 23: Environments and Dependencies</summary>

- [23.1 Why virtual environments](docs/python/p2c23.1-why-virtual-environments.md)
- [23.2 venv overview](docs/python/p2c23.2-venv-overview.md)
- [23.3 Reproducible dependency workflows](docs/python/p2c23.3-dependency-workflows.md)
- [23.4 pip overview](docs/python/p2c23.4-pip-overview.md)
- [23.5 uv overview](docs/python/p2c23.5-uv-overview.md)
- [23.6 pipx overview](docs/python/p2c23.6-pipx-overview.md)
- [23.7 pyproject.toml](docs/python/p2c23.7-pyproject-toml.md)
- [23.8 Dependency groups](docs/python/p2c23.8-dependency-groups.md)
- [23.9 Inline script metadata](docs/python/p2c23.9-inline-script-metadata.md)
- [23.10 Lock files](docs/python/p2c23.10-lock-files.md)
- [23.11 Version specifiers](docs/python/p2c23.11-version-specifiers.md)
- [23.12 PyPI overview](docs/python/p2c23.12-pypi-overview.md)

</details>

<details>
<summary>Chapter 24: Code Quality Tooling</summary>

- [24.1 PEP 8 and PEP 257 in practice](docs/python/p2c24.1-style-and-docstring-conventions.md)
- [24.2 Formatters and linters overview](docs/python/p2c24.2-formatters-and-linters-overview.md)
- [24.3 Static checking in the quality workflow](docs/python/p2c24.3-static-checking-in-the-quality-workflow.md)
- [24.4 pre-commit overview](docs/python/p2c24.4-pre-commit-overview.md)
- [24.5 Docstring conventions for public contracts](docs/python/p2c24.5-documenting-public-contracts.md)
- [24.6 Code review habits](docs/python/p2c24.6-code-review-habits.md)

</details>

<details>
<summary>Chapter 25: Testing</summary>

- [25.1 Why test, and test types](docs/python/p2c25.1-testing-purpose-and-levels.md)
- [25.2 unittest overview](docs/python/p2c25.2-unittest-overview.md)
- [25.3 Test design: isolation, cases, and useful assertions](docs/python/p2c25.3-test-design.md)
- [25.4 pytest overview](docs/python/p2c25.4-pytest-overview.md)
- [25.5 Mocking at deliberate boundaries](docs/python/p2c25.5-mocking-boundaries.md)
- [25.6 Coverage overview](docs/python/p2c25.6-coverage-overview.md)
- [25.7 Property-based testing overview](docs/python/p2c25.7-property-based-testing-overview.md)
- [25.8 Test-driven development](docs/python/p2c25.8-test-driven-development.md)
- [25.9 Testing exceptions, files, time, and network boundaries](docs/python/p2c25.9-testing-files-time-and-network-boundaries.md)
- [25.10 Continuous integration for tests](docs/python/p2c25.10-continuous-integration-for-tests.md)

</details>

<details>
<summary>Chapter 26: Working with Data Formats and the Web (Intro)</summary>

- [26.1 HTTP basics for Python programs](docs/python/p2c26.1-http-basics.md)
- [26.2 requests and httpx overview](docs/python/p2c26.2-requests-and-httpx-overview.md)
- [26.3 Consuming a REST API deliberately](docs/python/p2c26.3-rest-api-consumption.md)
- [26.4 JSON exchange overview](docs/python/p2c26.4-json-exchange-overview.md)
- [26.5 Web scraping overview](docs/python/p2c26.5-web-scraping-overview.md)
- [26.6 Environment variables and .env files](docs/python/p2c26.6-environment-variables-and-dotenv.md)
- [26.7 Configuration introduction](docs/python/p2c26.7-configuration-introduction.md)

</details>

<details>
<summary>Chapter 27: Databases</summary>

- [27.1 SQL fundamentals](docs/python/p2c27.1-sql-fundamentals.md)
- [27.2 sqlite3 overview](docs/python/p2c27.2-sqlite3-overview.md)
- [27.3 Parameterized queries and SQL injection](docs/python/p2c27.3-parameterized-queries.md)
- [27.4 PostgreSQL and MySQL drivers overview](docs/python/p2c27.4-postgresql-and-mysql-drivers.md)
- [27.5 SQLAlchemy overview](docs/python/p2c27.5-sqlalchemy-overview.md)
- [27.6 Database migrations and Alembic overview](docs/python/p2c27.6-database-migrations-overview.md)
- [27.7 Transactions and rollback](docs/python/p2c27.7-transactions.md)
- [27.8 NoSQL overview](docs/python/p2c27.8-nosql-overview.md)

</details>

</blockquote>

</details>

---

<a id="rust"></a>

<details>
<summary><h3>Rust</h3></summary>

<blockquote>

[Full Rust roadmap](docs/rust/README.md)

<details>
<summary>Chapter 1: What Rust Is, and Why It Exists</summary>

[Read the chapter](docs/rust/QA-1-what-rust-is-and-why-it-exists.md)

- [1.1 Safety, speed, and concurrency](docs/rust/QA-1.1-the-three-goals-safety-speed-concurrency.md)
- [1.2 No garbage collector: benefits and costs](docs/rust/QA-1.2-no-garbage-collector-what-it-buys-and-costs.md)
- [1.3 Zero-cost abstractions](docs/rust/QA-1.3-zero-cost-abstractions.md)
- [1.4 Who Rust and this roadmap are for](docs/rust/QA-1.4-who-rust-is-for-and-who-this-roadmap-is-for.md)
- [1.5 Stability without stagnation](docs/rust/QA-1.5-stability-without-stagnation.md)
- [1.6 Stable, beta, and nightly channels](docs/rust/QA-1.6-release-channels-stable-beta-nightly.md)
- [1.7 The release train](docs/rust/QA-1.7-the-release-train.md)
- [1.8 Editions](docs/rust/QA-1.8-editions.md)
- [1.9 Interoperability between editions](docs/rust/QA-1.9-how-crates-from-different-editions-interoperate.md)
- [1.10 The Rust Project](docs/rust/QA-1.10-the-rust-project.md)
- [1.11 A map of the official documentation](docs/rust/QA-1.11-a-map-of-the-official-documentation.md)
  - [1.11.1 Learning resources](docs/rust/QA-1.11.1-learning-resources.md)
  - [1.11.2 Lookup resources](docs/rust/QA-1.11.2-lookup-resources.md)
  - [1.11.3 Tool manuals](docs/rust/QA-1.11.3-tool-manuals.md)
  - [1.11.4 Deep-dive guides](docs/rust/QA-1.11.4-deep-dive-guides.md)

</details>

</blockquote>

</details>

---

<a id="sde"></a>

<details>
<summary><h3>SDE</h3></summary>

<blockquote>

[Full SDE roadmap](docs/sde/README.md)

<details>
<summary>Chapter 1: DSA</summary>

**1.1 Foundations**

- [Read 1.1 Foundations](docs/sde/QA-1.1-foundations.md)
- [1.1.1 Big-O time and space complexity](docs/sde/QA-1.1-foundations.md#topic-1-1-1)
- [1.1.2 Amortized complexity](docs/sde/QA-1.1-foundations.md#topic-1-1-2)
- [1.1.3 Python list, dict, set, and deque](docs/sde/QA-1.1-foundations.md#topic-1-1-3)
- [1.1.4 Python heapq, Counter, and defaultdict](docs/sde/QA-1.1-foundations.md#topic-1-1-4)
- [1.1.5 Sorting with a key function and slicing](docs/sde/QA-1.1-foundations.md#topic-1-1-5)

**1.2 Core patterns**

- [1.2.1 Arrays/strings: two pointers, sliding window, prefix sums](docs/sde/QA-1.2.1-arrays-and-strings.md#topic-1-2-1)
- [1.2.2 Hashing: frequency maps, two-sum family, grouping](docs/sde/QA-1.2.2-hashing.md#topic-1-2-2)
- [1.2.3 Stack/queue: monotonic stack, parentheses, BFS queue](docs/sde/QA-1.2.3-stacks-and-queues.md#topic-1-2-3)
- [1.2.4 Linked lists: reverse, cycle, merge](docs/sde/QA-1.2.4-linked-lists.md#topic-1-2-4)
- [1.2.5 Trees: DFS/BFS, BST operations, depth/diameter](docs/sde/QA-1.2.5-trees.md#topic-1-2-5)
- [1.2.6 Graphs: BFS/DFS, components, topological sort](docs/sde/QA-1.2.6-graphs.md#topic-1-2-6)
- [1.2.7 Binary search, including search on answer](docs/sde/QA-1.2.7-binary-search.md#topic-1-2-7)
- [1.2.8 Heaps and top-K](docs/sde/QA-1.2.8-heaps-and-top-k.md#topic-1-2-8)
- [1.2.9 Recursion/backtracking: subsets, permutations](docs/sde/QA-1.2.9-recursion-and-backtracking.md#topic-1-2-9)
- [1.2.10 Intro DP: 1D, knapsack-lite, LIS](docs/sde/QA-1.2.10-intro-dynamic-programming.md#topic-1-2-10)
- [1.2.11 Greedy: intervals, scheduling](docs/sde/QA-1.2.11-greedy-intervals-and-scheduling.md#topic-1-2-11)
- [1.2.12 Bit manipulation: XOR tricks, masks](docs/sde/QA-1.2.12-bit-manipulation.md#topic-1-2-12)

**1.3 Data-structure design problems**

- [1.3.1 LRU cache](docs/sde/QA-1.3.1-lru-cache.md#topic-1-3-1)
- [1.3.2 LFU cache (concept)](docs/sde/QA-1.3.2-lfu-cache.md#topic-1-3-2)
- [1.3.3 Min-stack](docs/sde/QA-1.3.3-min-stack.md#topic-1-3-3)
- [1.3.4 Rate limiter](docs/sde/QA-1.3.4-rate-limiter.md#topic-1-3-4)
- [1.3.5 Iterator designs](docs/sde/QA-1.3.5-iterator-designs.md#topic-1-3-5)

**1.4 Interview craft**

- [1.4.1 Restate the problem and clarify requirements](docs/sde/QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1)
- [1.4.2 Work through examples and choose an approach](docs/sde/QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2)
- [1.4.3 Explain correctness, complexity, and edge cases](docs/sde/QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3)
- [1.4.4 Code, test, and think aloud](docs/sde/QA-1.4.4-code-test-and-think-aloud.md#topic-1-4-4)
- [1.4.5 Handle being stuck](docs/sde/QA-1.4.5-handle-being-stuck.md#topic-1-4-5)

**1.5 Machine coding**

- [1.5.1 Code a small system in 60–90 minutes](docs/sde/QA-1.5.1-code-a-small-system-in-60-90-minutes.md#topic-1-5-1)
- [1.5.2 Parking-lot implementation](docs/sde/QA-1.5.2-parking-lot-implementation.md#topic-1-5-2)
- [1.5.3 Splitwise implementation](docs/sde/QA-1.5.3-splitwise-implementation.md#topic-1-5-3)
- [1.5.4 LRU-cache implementation](docs/sde/QA-1.5.4-lru-cache-implementation.md#topic-1-5-4)

**1.6 Extended toolkit**

- [1.6.1 Union-find](docs/sde/QA-1.6.1-union-find.md#topic-1-6-1)
- [1.6.2 Tries](docs/sde/QA-1.6.2-tries.md#topic-1-6-2)
- [1.6.3 Shortest paths](docs/sde/QA-1.6.3-shortest-paths.md#topic-1-6-3)
- [1.6.4 Broader DP: 2D problems and state transitions](docs/sde/QA-1.6.4-broader-dynamic-programming.md#topic-1-6-4)
- [1.6.5 Sorting internals](docs/sde/QA-1.6.5-sorting-internals.md#topic-1-6-5)
- [1.6.6 Selected Hard problems when target interviews require them; explain correctness rather than memorize templates](docs/sde/QA-1.6.6-selected-hard-problems.md#topic-1-6-6)

</details>

<details>
<summary>Chapter 2: Python Core and Async</summary>

**2.1 Python language**

- [2.1.1 Mutability, immutability, and references](docs/sde/QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1)
- [2.1.2 Shallow copy vs deepcopy](docs/sde/QA-2.1.2-shallow-copy-vs-deepcopy.md#topic-2-1-2)
- [2.1.3 List vs tuple](docs/sde/QA-2.1.3-list-vs-tuple.md#topic-2-1-3)
- [2.1.4 Dict-key hash/equality rules, hashability, and collisions](docs/sde/QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4)
- [2.1.5 Iterators and generators (`yield`)](docs/sde/QA-2.1.5-iterators-and-generators.md#topic-2-1-5)
- [2.1.6 Comprehensions](docs/sde/QA-2.1.6-comprehensions.md#topic-2-1-6)
- [2.1.7 Read large files without loading them fully](docs/sde/QA-2.1.7-read-large-files-without-loading-them-fully.md#topic-2-1-7)
- [2.1.8 Decorators and closures](docs/sde/QA-2.1.8-decorators-and-closures.md#topic-2-1-8)
- [2.1.9 Preserve decorator metadata with `functools.wraps`](docs/sde/QA-2.1.9-preserve-decorator-metadata-with-functools-wraps.md#topic-2-1-9)
- [2.1.10 Write timing, retry, and caching decorators from scratch](docs/sde/QA-2.1.10-timing-retry-and-caching-decorators.md#topic-2-1-10)
- [2.1.11 Argument-type-checking decorator](docs/sde/QA-2.1.11-argument-type-checking-decorator.md#topic-2-1-11)
- [2.1.12 Magic/dunder methods](docs/sde/QA-2.1.12-magic-and-dunder-methods.md#topic-2-1-12)
- [2.1.13 Dataclasses and `__slots__`](docs/sde/QA-2.1.13-dataclasses-and-slots.md#topic-2-1-13)
- [2.1.14 Context managers](docs/sde/QA-2.1.14-context-managers.md#topic-2-1-14)
- [2.1.15 Typing and Protocol](docs/sde/QA-2.1.15-typing-and-protocol.md#topic-2-1-15)
- [2.1.16 Pydantic](docs/sde/QA-2.1.16-pydantic.md#topic-2-1-16)
- [2.1.17 Exceptions](docs/sde/QA-2.1.17-exceptions.md#topic-2-1-17)
- [2.1.18 Packaging](docs/sde/QA-2.1.18-packaging.md#topic-2-1-18)

**2.2 Python runtime**

- [2.2.1 GIL](docs/sde/QA-2.2.1-gil.md#topic-2-2-1)
- [2.2.2 Memory management and garbage collection](docs/sde/QA-2.2.2-memory-management-and-garbage-collection.md#topic-2-2-2)
- [2.2.3 Threads vs processes vs asyncio: when to use each](docs/sde/QA-2.2.3-threads-processes-and-asyncio.md#topic-2-2-3)

**2.3 Async programming**

- [2.3.1 Event loop and coroutines](docs/sde/QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1)
- [2.3.2 Tasks, `gather`, and `TaskGroup`](docs/sde/QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2)
- [2.3.3 Timeouts and cancellation](docs/sde/QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3)
- [2.3.4 Blocking calls in async code and `run_in_executor`](docs/sde/QA-2.3.4-blocking-calls-and-run-in-executor.md#topic-2-3-4)
- [2.3.5 Async database sessions](docs/sde/QA-2.3.5-async-database-sessions.md#topic-2-3-5)
- [2.3.6 Semaphores, queues, and backpressure](docs/sde/QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6)
- [2.3.7 SSE vs WebSocket vs polling vs plain HTTP](docs/sde/QA-2.3.7-sse-websocket-polling-and-http.md#topic-2-3-7)

**2.4 Python testing tools**

- [2.4.1 pytest fixtures](docs/sde/QA-2.4.1-pytest-fixtures.md#topic-2-4-1)
- [2.4.2 Parametrized tests](docs/sde/QA-2.4.2-parametrized-tests.md#topic-2-4-2)
- [2.4.3 Mocking](docs/sde/QA-2.4.3-mocking.md#topic-2-4-3)
- [2.4.4 pytest-asyncio](docs/sde/QA-2.4.4-pytest-asyncio.md#topic-2-4-4)
- [2.4.5 Unit vs integration tests](docs/sde/QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5)

**2.5 Production Python**

- [2.5.1 Project structure and dependency boundaries](docs/sde/QA-2.5.1-project-structure-and-dependency-boundaries.md#topic-2-5-1)
- [2.5.2 Reproducible environments](docs/sde/QA-2.5.2-reproducible-environments.md#topic-2-5-2)
- [2.5.3 Configuration and logging](docs/sde/QA-2.5.3-configuration-and-logging.md#topic-2-5-3)
- [2.5.4 Resource cleanup](docs/sde/QA-2.5.4-resource-cleanup.md#topic-2-5-4)
- [2.5.5 Sync and async client lifecycles](docs/sde/QA-2.5.5-sync-and-async-client-lifecycles.md#topic-2-5-5)
- [2.5.6 Inspect framework and library source when behavior is unclear](docs/sde/QA-2.5.6-inspect-framework-and-library-source.md#topic-2-5-6)

**2.6 Concurrency correctness**

- [2.6.1 Shared mutable state and locks](docs/sde/QA-2.6.1-shared-mutable-state-and-locks.md#topic-2-6-1)
- [2.6.2 Cancellation cleanup and timeout propagation](docs/sde/QA-2.6.2-cancellation-cleanup-and-timeout-propagation.md#topic-2-6-2)
- [2.6.3 Bounded concurrency and task leaks](docs/sde/QA-2.6.3-bounded-concurrency-and-task-leaks.md#topic-2-6-3)
- [2.6.4 Runtime/build-dependent GIL behavior vs application guarantees](docs/sde/QA-2.6.4-runtime-build-dependent-gil-behavior.md#topic-2-6-4)

**2.7 Drill**

- [2.7.1 Implement a bounded async ingestion worker](docs/sde/QA-2.7.1-bounded-async-ingestion-worker.md#topic-2-7-1)
- [2.7.2 Cancellation cleanup and safe resumption](docs/sde/QA-2.7.2-cancellation-cleanup-and-safe-resumption.md#topic-2-7-2)

</details>

<details>
<summary>Chapter 3: SQL and Databases</summary>

**3.1 SQL queries**

- [3.1.1 SELECT and WHERE](docs/sde/QA-3.1.1-select-and-where.md#topic-3-1-1)
- [3.1.2 GROUP BY and HAVING](docs/sde/QA-3.1.2-group-by-and-having.md#topic-3-1-2)
- [3.1.3 JOIN types, self-joins, and anti-joins](docs/sde/QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3)
- [3.1.4 Subqueries and CTEs, including recursive CTEs](docs/sde/QA-3.1.4-subqueries-and-ctes-including-recursive-ctes.md#topic-3-1-4)
- [3.1.5 Window functions](docs/sde/QA-3.1.5-window-functions.md#topic-3-1-5)
- [3.1.6 NULL semantics](docs/sde/QA-3.1.6-null-semantics.md#topic-3-1-6)
- [3.1.7 Set operations](docs/sde/QA-3.1.7-set-operations.md#topic-3-1-7)

**3.2 Data modelling**

- [3.2.1 Keys and constraints](docs/sde/QA-3.2.1-keys-and-constraints.md#topic-3-2-1)
- [3.2.2 Normalization from 1NF-3NF and when to denormalize](docs/sde/QA-3.2.2-normalization-1nf-3nf-and-denormalization.md#topic-3-2-2)
- [3.2.3 Many-to-many relationships](docs/sde/QA-3.2.3-many-to-many-relationships.md#topic-3-2-3)
- [3.2.4 Multi-tenancy: tenant_id, schema-per-tenant, and RLS](docs/sde/QA-3.2.4-multi-tenancy-tenant-id-schema-per-tenant-and-rls.md#topic-3-2-4)
- [3.2.5 Soft deletes and audit columns](docs/sde/QA-3.2.5-soft-deletes-and-audit-columns.md#topic-3-2-5)

**3.3 Database performance**

- [3.3.1 B-tree indexes](docs/sde/QA-3.3.1-b-tree-indexes.md#topic-3-3-1)
- [3.3.2 Composite indexes and leftmost-prefix behavior](docs/sde/QA-3.3.2-composite-indexes-and-leftmost-prefix-behavior.md#topic-3-3-2)

</details>

</blockquote>

</details>

<!-- Maintain this index alongside the subject roadmaps as lessons are added or moved. Link only to existing content and preserve each collection's own numbering. -->
