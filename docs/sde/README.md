# Learning Map v3: Backend + GenAI Engineering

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

# TIER A: DEPTH

## 1. DSA · baseline 0–1 · **P0/P1** (foundation: easy → medium; extend for target loops)

- 1.1 Foundations: Big-O time/space, amortized; Python toolkit (list/dict/set/deque/heapq/Counter/defaultdict, sorting with key, slicing)
- 1.2 Core patterns
  - [ ] Arrays/strings: two pointers, sliding window, prefix sums
  - [ ] Hashing: frequency maps, two-sum family, grouping
  - [ ] Stack/queue: monotonic stack, parentheses, BFS queue
  - [ ] Linked lists: reverse, cycle, merge
  - [ ] Trees: DFS/BFS, BST operations, depth/diameter
  - [ ] Graphs: BFS/DFS, components, topological sort
  - [ ] Binary search, including search on answer
  - [ ] Heaps and top-K
  - [ ] Recursion/backtracking: subsets, permutations
  - [ ] Intro DP: 1D, knapsack-lite, LIS
  - [ ] Greedy: intervals, scheduling
  - [ ] Bit manipulation: XOR tricks, masks
- 1.3 Data-structure design problems: LRU cache, LFU (concept), min-stack, rate limiter, iterator designs
- 1.4 Interview craft: restate, examples, approach, complexity, edge cases, test; think aloud; handle being stuck (see §16.5)
- 1.5 Machine-coding format: small system coded in 60–90 min (parking lot, splitwise, LRU)
- 1.6 Extend the toolkit: union-find, tries, shortest paths, broader DP (2D/state transitions), sorting internals, and selected Hard problems when target interviews require them; explain correctness rather than memorize templates

## 2. Python Core and Async · baseline 2 · **P1**

- 2.1 Language
  - [ ] Data model: mutable/immutable, references, copy vs deepcopy; list vs tuple; dict-key hash/equality rules, hashability, and collisions
  - [ ] Iterators, generators (`yield`), comprehensions; reading large files without loading them fully
  - [ ] Decorators, closures, `functools.wraps`; **write-from-scratch drills**: timing, retry, caching, argument-type checking against annotations (`inspect.signature`, `typing.get_type_hints`: confirm in docs while practicing)
  - [ ] Magic/dunder methods, dataclasses, `__slots__`; context managers
  - [ ] Typing, Protocol, Pydantic; exceptions; packaging
- 2.2 Runtime: GIL, memory/GC, threads vs processes vs asyncio (when each)
- 2.3 Async
  - [ ] Event loop, coroutines, tasks, `gather`, `TaskGroup`, timeouts, cancellation
  - [ ] Blocking calls in async and `run_in_executor`; async DB sessions; semaphores/queues/backpressure
  - [ ] SSE vs WebSocket vs polling vs plain HTTP: when to use each (you built SSE streaming)
- 2.4 Testing: pytest fixtures, parametrize, mocking, `pytest-asyncio`; unit vs integration
- 2.5 Production Python: project structure, dependency boundaries, reproducible environments, configuration, logging, resource cleanup, and sync/async client lifecycles; inspect framework/library source when behavior is unclear
- 2.6 Concurrency correctness: shared mutable state, locks, cancellation cleanup, bounded concurrency, timeout propagation, and task leaks; distinguish runtime/build-dependent GIL behavior from application guarantees
- 2.7 Drill: implement a bounded async ingestion worker; cancel it during processing and prove resources close and work can resume safely

## 3. SQL and Databases · baseline 0–1 · **P0** (biggest resume mismatch)

- 3.1 SQL: SELECT/WHERE/GROUP BY/HAVING; JOINs (all types, self, anti-join); subqueries and CTEs (incl. recursive); window functions; NULL semantics; set operations
- 3.2 Modelling: keys, constraints, normalization (1NF–3NF) and when to denormalize; many-to-many; multi-tenancy (tenant_id, schema-per-tenant, RLS); soft delete and audit columns
- 3.3 Performance: B-tree/composite/partial/covering indexes; leftmost-prefix; EXPLAIN ANALYZE; N+1 (causes, detection, fixes); keyset vs offset pagination; connection pooling
- 3.4 Transactions: ACID, isolation levels, row locks, SELECT FOR UPDATE, deadlocks, optimistic locking, unique constraints for race prevention
- 3.5 Migrations: safe add/backfill/NOT NULL/rename, zero-downtime, phased migrations (your business→location-scoped migration), Alembic/Django internals
- 3.6 Other stores: Redis (types, TTL, caching, locks, pub/sub); Redis vs Postgres for caching; SQL vs NoSQL; Supabase (what it is and is not)
- 3.7 Analytics SQL (also feeds §9): dedupe with ROW_NUMBER, nth highest, top-N per group, gaps-and-islands, running totals, cohorts
- 3.8 Database internals: pages and storage layout; B-tree behavior; planner statistics, selectivity and join strategies; MVCC snapshots, vacuum/bloat, WAL and crash recovery; inspect actual plans and transaction interleavings
- 3.9 Replication and recovery: synchronous vs asynchronous replication, lag, read-after-write expectations, failover, backups and point-in-time recovery; distinguish replication from a recoverable backup
- 3.10 Partitioning and scale: partition pruning, hot partitions, shard-key choice, cross-shard operations, rebalancing, and connection budgets across API/worker replicas
- 3.11 Drills: reproduce a lost-update or write-skew case; compare isolation/locking fixes; optimize a query on realistically sized/skewed data; rehearse a backfill under writes; restore a backup and verify business invariants

## 4. Backend and Web Engineering · baseline 2 (practical) · **P1**

- 4.1 HTTP/REST: methods, status codes, idempotency, headers, CORS; API design (versioning, pagination, errors); REST vs GraphQL vs gRPC; networking basics (TCP, DNS, TLS, HTTP/1.1 vs 2)
- 4.2 Frameworks
  - [ ] FastAPI: DI, Pydantic, lifespan, middleware, background tasks vs Celery
  - [ ] Django/DRF: ORM, serializers, middleware, signals, Channels, multiple settings files
  - [ ] FastAPI vs Django: argue both sides
  - [ ] WSGI vs ASGI; Gunicorn/uvicorn; what "pre-fork" means; running FastAPI under Gunicorn
- 4.3 Auth and security: sessions vs JWT, refresh tokens, OAuth2, RBAC, multi-tenant authorization, OWASP top issues, rate limiting and abuse prevention
- 4.4 Async processing: Celery (tasks, retries, idempotency, beat vs cron), RabbitMQ (ack, redelivery, DLQ), Redis queues, Kafka (concept), Kafka vs RabbitMQ/Celery
- 4.5 Caching: cache-aside, TTL, invalidation, stampede
- 4.6 Integrations: webhooks (retries, signatures, duplicate handling), Twilio/LiveKit architecture (your Staffmind work)
- 4.7 API and domain correctness: explicit invariants, state transitions, idempotency-key scope/expiry, request fingerprints, optimistic concurrency, schema compatibility, and consistent error contracts
- 4.8 End-to-end async delivery: transactional outbox/inbox, consumer deduplication, retry ownership across layers, poison messages, replay, and reconciliation; explain why a queue guarantee does not make an external side effect exactly once
- 4.9 Security in implementation: object-level and tenant authorization; cookie/session security, CSRF, XSS, SQL injection, SSRF, file-upload validation, webhook replay, token expiry/revocation, secret rotation, least privilege, and sensitive-log redaction
- 4.10 Drills: concurrently retry an order request; crash a worker after an external side effect; replay a signed webhook; attempt cross-tenant reads/writes. Define expected outcomes and prove them with integration tests (§14)

## 5. System Design (HLD + LLD) · baseline 2 · **P1** (rewritten)

- 5.1 Framework
  - [ ] Clarify functional and non-functional requirements → estimate scale → define API → data model → HLD → deep dive → bottlenecks → trade-offs → **"now it breaks" phase**
  - [ ] Ask clarifying questions before drawing anything
- 5.2 Back-of-envelope estimation
  - [ ] DAU → read/write QPS, peak factor, storage per year, bandwidth, cache size
  - [ ] Latency and size reference numbers; powers of two
- 5.3 Building blocks, as trade-offs (not definitions)
  - [ ] Load balancers (L4/L7, algorithms), reverse proxy, API gateway
  - [ ] Caching layers, eviction, invalidation, CDN
  - [ ] Replication, sharding/partitioning, indexing, consistency models, CAP
  - [ ] Queues and streams (RabbitMQ vs Kafka vs SQS); ordering; ack/redelivery; DLQ
  - [ ] Real-time transports (polling, SSE, WebSocket)
  - [ ] Blob storage, search (inverted index concept), rate-limit algorithms (token bucket, leaky bucket, sliding window)
  - [ ] ID generation, consistent hashing, Bloom filter, distributed locks
- 5.4 Reliability patterns
  - [ ] Idempotent consumers and idempotency keys; deduplication; webhook duplicate handling
  - [ ] Outbox pattern; enqueue-before-commit race; closing the gap between job success and ack
  - [ ] Retries with backoff and jitter, timeouts, circuit breaker, saga/compensation (concept)
  - [ ] Concurrency control: unique constraints, row locks, optimistic locking (concurrent registrations)
  - [ ] Monolith → microservices migration (strangler pattern, shared-data dependencies)
- 5.5 Design catalogue
  - Tier 1 (first): URL shortener · rate limiter · notification service (email/SMS with retries and dedupe) · file upload + processing pipeline · job scheduler/task queue · chat / real-time updates
  - Tier 2: payments/wallet/fund transfer (ledger, idempotency) · booking system (double booking, seat locking) · e-commerce order flow · multi-tenant SaaS · news feed · autocomplete · unique-ID service · event/analytics ingestion
  - Tier 3 (AI/data): enterprise assistant (RAG + security + hallucination controls) · high-volume chatbot (1M requests; consistent answers; caching) · document-intelligence pipeline · voice-agent platform · agent workflow engine · end-to-end data pipeline
- 5.6 Low-level design and OOP
  - [ ] SOLID, composition vs inheritance; Strategy/Factory/Observer/State
  - [ ] Thread-safety basics; code-from-scratch drills: parking lot, LRU cache, rate limiter, splitwise ledger, BookMyShow LLD
- 5.7 Non-functional lenses (every design ends with these): security and multi-tenancy, observability, cost, reliability/SLOs
- 5.8 Defending your own systems: draw Staffmind, Founder's Lab, StructureIQ from memory; scale 10x; list failure modes; say what you'd change
- 5.9 Practice protocol: 45 min timed; speak aloud; draw on paper/Excalidraw; record; compare with a reference; weekly mock
- 5.10 Distributed-systems depth
  - [ ] Linearizability vs serializability; eventual, causal, and session consistency; replication/quorum trade-offs and network-partition behavior
  - [ ] Leader election and consensus fundamentals; distinguish leader election from safety of subsequent writes; trace a small consensus log example without requiring a production consensus implementation
  - [ ] Physical vs logical clocks, ordering scope, duplicate/out-of-order events, leases and fencing tokens; why a distributed lock alone cannot make every side effect safe
  - [ ] Trace commit/publish/consume/ack crash boundaries; define which guarantees hold at each boundary and how reconciliation repairs uncertain outcomes
- 5.11 Architectural judgment: define business invariants and consistency boundaries; start with the smallest design that satisfies requirements; justify every queue/cache/service split with a requirement or measurement; write a migration path when constraints change
- 5.12 Scenario precision: give scale a time unit, peak factor, payload distribution, concurrency, and read/write mix; replace vague scale claims such as "1M requests" with explicit assumptions in each exercise

## 6. Scenario Debugging, Observability, Cost and Evaluation · **P0** (your most-faced interview format)

*Code-level API debugging is already strong; this section is about **diagnosing out loud from a symptom with no code**.*

- 6.1 Answer shape (use for every scenario)
  - [ ] Classify (availability / latency / cost / quality) → scope (who, what, since when) → what changed → a first check that splits the problem → ranked hypotheses → mitigate (rollback, flag, scale) → verify → root-cause fix → prevent (tests, alerts, runbook) → communicate
  - [ ] Rule-out questions: each check eliminates a class of cause
  - [ ] Measure percentiles (p50/p95/p99), not averages
- 6.2 Twist drills: after each answer, change one fact (destructive migration, 3 a.m., no rollback possible, flat error rate) and answer again
- 6.3 Scenario card bank (card = symptom, first check, hypotheses, mitigation, fix, prevention)
  - Backend/system: emails queued but not delivered · same email twice · p99 300 ms → 4 s after deploy · enqueue-before-commit · webhook retries · DB CPU 96% · pool exhaustion · memory growth · third-party outage · cache stampede · deadlocks · migration locking a table · ack gap · concurrent registration race · Celery beat running twice · disk/log growth · safe rollback
  - AI: RAG right chunks, wrong answer · RAG missing information · agent loops · planner agent makes cost 10x · hallucination in production · LLM latency spike · prompt-injection incident · eval regression after prompt/model change · 429 rate limits · context overflow · stale vector index · inconsistent answers to similar questions · tool-call/schema failures
  - Your own: the 3-day rescue (9 root causes), N+1, 167-page memory failure, hallucinated variants
- 6.4 RAG/agent debugging template
  - [ ] Look at the retrieved chunks first; split retrieval vs generation
  - [ ] Low context recall → retrieval (chunking, top-k, reranking, filters, stale index, multi-hop)
  - [ ] Recall fine, faithfulness low → generation (context position, noise, conflicting chunks, weak grounding prompt, model priors)
  - [ ] Both fine → check the reference answer or the judge; human review
  - [ ] Add the failing case to a regression set
- 6.5 Observability: logs/metrics/traces and correlation; structured logging; histograms and percentiles; **cardinality cost**; RED vs USE; golden signals; tracing and sampling; OpenTelemetry; SLI/SLO/error budget; burn-rate alerts; runbooks; health checks; Python stack (logging/structlog, Prometheus, OTel, Sentry, Grafana/Loki)
- 6.6 Evaluation: offline vs online; retrieval metrics (context recall/precision, MRR); generation metrics (faithfulness, completeness, relevance); agent metrics (task success, tool accuracy, steps); LLM-as-judge limits (calibrate against humans; one automated score can miss many failures); gating prompt/model changes; drift
- 6.7 Cost: backend (compute, DB, egress, log/metric volume, rightsizing, caching) and LLM (measure tokens in/out per call → cost per workflow; prompt caching, model routing, context trimming, reranking, semantic caching, batch APIs, agent step/token caps; trade-offs; check live pricing)
- 6.8 Drills: instrument one FastAPI/Django app and one RAG/LangGraph app; break things on purpose; public postmortems repo (4 entries); 90-second spoken scripts for "debug a slow API", "how would you monitor X", "cut LLM cost", "evaluate this RAG app"
- 6.9 Evaluation as experimentation
  - [ ] Define user tasks and failure categories; construct representative, versioned datasets with answerable, unanswerable, conflicting, stale, adversarial, and permission-sensitive examples
  - [ ] Separate development/tuning and held-out sets; prevent source/answer leakage; document annotation rules, disagreements, and dataset limitations
  - [ ] Compare a baseline and one controlled change; inspect per-category errors, sample size, variability, and confidence intervals rather than only an aggregate score
  - [ ] Calibrate automated judges against human labels; test judge bias and disagreement; define quality/security/cost/latency release gates and rollback conditions
  - [ ] Evaluate retrieval, generation, tool selection, tool arguments, side effects, and whole-task success separately; connect production feedback to reviewed regression cases
- 6.10 Operational drills: model-provider outage, partial stream failure, retry storm, growing queue age, permission/index mismatch, and poisoned source content; mitigate within defined service budgets and verify recovery
- 6.11 Cost accounting: include ingestion/re-indexing, embeddings, rerankers, failed/retried calls, tools, storage and idle capacity; report cost per successful task alongside quality and tail latency

## 7. Your Projects: Stories and Metrics · **P0**

- 7.1 Metrics ledger (one table): claim · exact number · how measured · baseline · your role · evidence · answer if challenged
  - [ ] 9 root causes (list all) · 11 s → 2.1 s · 50+ migrations / 30+ tables · 167 pages vs \~50 · hallucinated variants → schema + allowlist
  - [ ] **Add the numbers interviewers asked for:** which model and why (OpenAI vs local), cost per prompt/page, whether two models were used
- 7.2 Per project (Staffmind, Founder's Lab, StructureIQ, VoiceOpsAI, rescue): 60-sec / 3-min / deep-dive; architecture from memory; decisions + rejected alternatives; what you'd change
  - [ ] Confirm project names and which are on the resume (VoiceOpsAI, StructureIQ vs "StructuredIQ")
- 7.3 Behavioural bank: introduce yourself; service vs product company; team structure; why leaving; why this company; strengths/weaknesses; conflict; failure; ownership; deadline pressure
- 7.4 "Current CTC" and salary talking points (honest, forward-looking)
- 7.5 Ownership evidence: one design proposal, a meaningful code-review example, a compatibility/migration decision, an incident/recovery account, and an example of simplifying scope while preserving requirements
- 7.6 Keep evidence honest: separate personal experiments from production work, team outcomes from your contribution, and estimates from measurements; anonymize private systems and use synthetic data in public demonstrations

---

## 8. AI / LLM Engineering · baseline 2 · **P0/P1** · Tier A depth

*GenAI is a core target discipline. Required depth includes implementation, measurement, failure investigation, and security; resume claims receive particular scrutiny.*

- 8.1 LLM basics: tokens, context window, temperature/top-p, embeddings, hallucination, structured output, function/tool calling, cost/latency
- 8.2 RAG: ingestion and chunk strategies; mixed content (tables, images, audio) and keeping chunks semantically coherent; embeddings and cosine similarity; vector stores (pgvector vs Pinecone; "SQL vs NoSQL vector DB"); hybrid search; reranking; query rewriting; 10M+ document index architecture (partitioning, tiered/hierarchical indexes); RAG vs fine-tuning vs long context; when not to use RAG
- 8.3 Agents and orchestration: workflow vs agent; ReAct/plan-and-execute/router; LangGraph (state, checkpointing, human-in-the-loop, streaming); tool design; guardrails; loop and budget limits; multi-provider/agent routing and fallback
- 8.4 MCP (concept): what it is; MCP vs plain HTTP calls vs agent tools; how the agent picks a tool (from tool descriptions in context); security (tool poisoning as indirect prompt injection, allowlists, version pinning, isolating privileged tools from tools that read untrusted content)
- 8.5 Memory in agents: short-term vs long-term types and where each is used (verify taxonomy at study time)
- 8.6 Prompting and safety: prompting techniques; prompt injection and prevention; PII; output validation; consistent answers at scale (caching, determinism); regulated domains (e.g., healthcare) as concept; agent payments flow (concept)
- 8.7 Real-time voice: STT → LLM → TTS latency budget, interruptions (your Staffmind/LiveKit work)
- 8.8 Take-home readiness: small agent/RAG app in 1–2 days with tests, README, evals
- 8.9 Model and mathematical foundations
  - [ ] Vectors/tensors, dot products, norms, probability, conditional probability, entropy/cross-entropy, gradients, and basic statistical estimation; connect each to retrieval, model training, or evaluation
  - [ ] Train/validation/test splits, leakage, overfitting, precision/recall, supervised learning, and optimization; implement a small baseline and interpret its failures
  - [ ] Tokenization; transformer attention, positional information, prefill vs decode, KV cache; pretraining vs instruction tuning vs preference optimization; explain mechanisms and limitations
  - [ ] Implement cosine similarity and a small attention example; use a tensor library to inspect shapes, gradients, and a simple training loop
- 8.10 Retrieval and index internals
  - [ ] Lexical retrieval/BM25 vs dense retrieval; hybrid fusion; bi-encoder vs cross-encoder; embedding normalization and similarity choice
  - [ ] Exact vs approximate nearest-neighbor search; HNSW/IVF concepts; recall, memory, build/update cost, and metadata-filter interactions; benchmark against exact retrieval on a sample
  - [ ] Stable document/chunk IDs, provenance and citations, incremental ingestion, deduplication, deletions, ACL changes, index freshness, and embedding-version migration with rollback
  - [ ] Evaluate chunking, query rewriting, top-k, and reranking through controlled comparisons; use query categories and per-tenant permission tests
- 8.11 Durable agent execution
  - [ ] Typed/versioned state, checkpoint boundaries, deterministic application logic around nondeterministic model outputs, resumability, cancellation, and time/step/token budgets
  - [ ] Tool contracts, argument validation, authorization in application code, idempotent side effects, compensation, and reconciliation after uncertain outcomes
  - [ ] Approval binding to the exact proposed action; resume after interruption without silently changing the approved arguments; isolate parallel tool failures and control shared state
  - [ ] Trace and replay execution with sensitive-data handling; define terminal success/failure states; compare the agent against a simpler fixed workflow
- 8.12 Adaptation and inference
  - [ ] Prompting vs retrieval vs supervised fine-tuning; dataset quality, task fit, evaluation, and maintenance cost; LoRA/QLoRA and quantization concepts
  - [ ] Run a small fine-tuning experiment on a suitable accessible model; compare held-out task performance, failure cases, latency, and cost against the base-model baseline
  - [ ] GPU/CPU memory budgets, weights vs KV-cache memory, precision, batching, throughput vs latency, and concurrency; profile a small local model when resources permit and document hardware limits
  - [ ] Provider abstraction, request deadlines, rate limits, backoff, model/version changes, schema compatibility, and quality-aware fallback; verify assumptions for the chosen provider/runtime
- 8.13 GenAI security and data lifecycle
  - [ ] Treat retrieved documents and tool results as untrusted input; separate instructions from data and enforce permissions independently of model behavior
  - [ ] Tenant isolation across retrieval, caches, checkpoints, memory, traces, and tools; cache keys must include relevant authorization and version scope
  - [ ] Memory write policy, provenance, user correction/deletion, retention, and poisoning resistance; propagate revocations/deletions through derived data
  - [ ] Test cross-tenant leakage, prompt injection, malicious tool responses, unsafe tool arguments, and sensitive-output/log leakage; document residual limitations
- 8.14 Voice and multimodal depth for claimed work: streaming STT/LLM/TTS, endpointing, interruption/cancellation, partial transcripts, session recovery, and latency/error budgets; image/page preprocessing, structured extraction, provenance, and human review
- 8.15 Required evidence: build the GenAI system in §17.2; defend model/retrieval/orchestration choices using versioned experiments, failure cases, and operational measurements
- *Evaluation, cost and debugging for AI live in §6.*

---

# SUPPORTING DOMAINS (depth stated per section)

## 9. Data Engineering (breadth) · **P2** (many "Python Developer" postings are pipeline-flavoured)

- [ ] Lifecycle; OLTP vs OLAP; batch vs streaming; ETL vs ELT; lake/warehouse/lakehouse; medallion
- [ ] Modelling: star/snowflake, facts/dimensions, grain, SCD types
- [ ] Python for data: pandas, generators, file formats (CSV/JSON vs Parquet/Avro), validation (Pydantic, pandera concept)
- [ ] Spark concepts: driver/executor, lazy evaluation, shuffle, partitioning, broadcast joins, skew, small files
- [ ] Airflow: DAGs, idempotent tasks, retries, backfills; dbt (concept)
- [ ] Reliability: late-arriving data, exactly-once vs at-least-once, schema evolution, data-quality checks, CDC (concept)
- [ ] Kafka basics; cloud data stack equivalents (AWS/Azure/GCP)
- [ ] Optional small evidence project: source → Parquet → transform → warehouse with Airflow, tests, README

## 10. Document AI / OCR · **P1/P2** (depth for StructureIQ claims; breadth for unfamiliar engines)

- [ ] Three approaches: classical OCR + rules; OCR + layout + LLM structuring; vision-language model direct
- [ ] Preprocessing (deskew, denoise, DPI); engines (Tesseract, PaddleOCR, cloud services); tables and key-field extraction
- [ ] Metrics: CER/WER, layout IoU, table TEDS; why generative parsers break classic metrics
- [ ] Confidence scoring and human review; cost per page; engine choice by budget/accuracy/latency; large-document handling (lazy loading, queues)

## 11. Cloud and DevOps · **P1/P2** (Tier A delivery depth in one stack; breadth across alternatives)

- [ ] Docker (images, layers, compose, multi-stage); why containers
- [ ] AWS essentials (EC2, S3, RDS, IAM, CloudWatch); Azure equivalents (blob storage, container services: verify service names at study time)
- [ ] Nginx/reverse proxy, TLS; Gunicorn/uvicorn; CI/CD basics; Linux and Git fluency
- [ ] Monitoring stack: Prometheus, Grafana, Loki; where logs are stored
- [ ] Reproducible CI: lint/type checks, meaningful tests, migration checks, dependency/image scanning, artifact versioning, and promotion between environments
- [ ] Configuration/secrets lifecycle, least-privilege service identities, networking boundaries, deployment permissions, and infrastructure-as-code fundamentals
- [ ] Rolling/canary or blue-green deployment, feature flags, backward compatibility across mixed versions, readiness vs liveness, graceful shutdown and queue draining; rehearse rollback and roll-forward
- [ ] Backup retention and restore; recovery point/time objectives (RPO/RTO); restore into a clean environment and verify application-level consistency
- [ ] Container resource requests/limits, cgroups, OOM behavior, persistent storage, and autoscaling signals; Kubernetes deployment/service/probe/rollout fundamentals, with hands-on depth when the target environment requires it
- [ ] Deliver the §17 systems on one coherent stack; document service boundaries, deployment, runbooks, recovery, and measured cost. Paid infrastructure is optional; a reproducible local environment can demonstrate failure/recovery behavior

## 12. Frontend (lite) · **P2** (React and Next.js are on your resume)

- [ ] JavaScript: var/let/const, closures, callbacks, promises, async/await, event loop
- [ ] React: state vs props, hooks, `useState`, `useEffect`, `useMemo`/`useCallback`, fetching data from a server
- [ ] Next.js rendering basics; calling backend APIs; Tailwind (basic)

---

# ENGINEERING FOUNDATIONS AND OWNERSHIP — TIER A DEPTH

## 13. Operating Systems, Linux and Networking · **P1**

- 13.1 Processes and concurrency: process/thread lifecycle, scheduling, context switches, race conditions, mutexes/semaphores, deadlock conditions, and inter-process communication
- 13.2 Memory and I/O: stack/heap, virtual memory, paging, RSS vs allocated memory, OOM, file descriptors, sockets, buffered I/O, blocking/nonblocking I/O, and readiness multiplexing
- 13.3 Linux operation: permissions, signals, process termination, resource limits, disk/inode exhaustion, and container namespaces/cgroups; use `ps`, `top`, `free`, `df`, `du`, `lsof`, and `ss` as hypotheses require
- 13.4 Networking depth: DNS caching/TTL, TCP establishment/retransmission/flow control, connection reuse, TLS handshake/certificates, proxies, HTTP multiplexing, and layered timeouts; distinguish connection, read, and total-request deadlines
- 13.5 Drills: investigate a refused connection, DNS failure, exhausted descriptor limit, slow downstream, OOM kill, and shutdown during a request; use `curl`, process/socket inspection, logs and traces to narrow the cause

## 14. Testing and Correctness Engineering · **P1**

- 14.1 Test design: choose unit, integration, API, contract, end-to-end, and load tests by the risk being checked; define observable behavior and avoid tests that only mirror implementation
- 14.2 Real dependencies: database-backed tests with migrations/constraints/transactions, queue-worker integration, authorization matrices, deterministic setup/cleanup, and isolated parallel execution
- 14.3 Failure/concurrency tests: duplicate requests, competing writes, delayed/out-of-order events, crash boundaries, cancellation, partial failure, dependency outages, and replay
- 14.4 Mocking boundaries: distinguish stubs/mocks/fakes; use real dependencies where semantics matter; detect flaky timing assumptions and test cleanup/resource leaks
- 14.5 Property-based/state-machine testing: express invariants such as no negative inventory, no duplicate charge, and balanced ledger entries; generate operation sequences and explain counterexamples
- 14.6 GenAI test layers: deterministic orchestration/authorization/schema checks, provider contract tests, dataset-based quality evaluation, and adversarial tests; track stochastic variability separately from application correctness
- 14.7 Drills: prove concurrent retries create one logical order; expose a tenant-authorization bug; verify a worker crash does not lose accepted work or silently duplicate an external action; state unresolved external guarantees explicitly

## 15. Performance and Capacity Engineering · **P1**

- 15.1 Measurement: define workload, payload distribution, concurrency, arrival rate, warm/cold state, environment, and service objective before benchmarking; distinguish throughput, response time, and queue wait
- 15.2 Profiling: CPU vs wall-clock time, allocation/memory growth, event-loop blocking, database plans, connection pools, downstream spans, and serialization overhead; profile before optimizing
- 15.3 Load behavior: Little's law under its assumptions, utilization and queueing, saturation, bottleneck migration, retry amplification, coordinated omission, and overload protection
- 15.4 Capacity controls: bounded queues/concurrency, backpressure, admission control, per-tenant fairness/quotas, load shedding, and autoscaling limits; show behavior when dependencies cannot keep up
- 15.5 GenAI performance: time to first token, inter-token latency, total task latency, retrieval/reranker/tool time, token throughput, concurrent sessions, and cancellation waste; evaluate quality and cost with performance
- 15.6 Drill: publish a reproducible baseline, locate one bottleneck, make one justified change, and compare throughput, p95/p99, error rate, resource use, quality, and cost; identify the next saturation point

## 16. Engineering Ownership, Codebases and Communication · **P0/P1**

- 16.1 Unfamiliar codebase: set up an existing project, trace a request/job through its layers, inspect history and tests, reproduce a bug, and make a narrow compatibility-preserving fix
- 16.2 Maintainable design: cohesive modules, domain boundaries, dependency direction, explicit interfaces, error handling, and incremental refactoring; distinguish useful abstraction from speculative generality
- 16.3 Design proposals: clarify the user problem, requirements/invariants, assumptions, options, decision, rollout/migration, observability, cost, risks, and unresolved questions; explain why a simpler option is sufficient or insufficient
- 16.4 Collaboration: readable PRs, substantive code review, API/schema contracts, version compatibility, Git conflicts/reverts/bisect, dependency upgrades, and communicating blockers early
- 16.5 Speaking and interview reasoning: concise headline → reasoning/evidence → trade-off; ask clarifying questions, think aloud, recover from a blank, and distinguish what you know from what you would investigate; use recorded explanations and realistic mocks to identify conditions affecting fluency
- 16.6 Ownership under ambiguity: decompose a feature, identify risky assumptions/dependencies, estimate with uncertainty, negotiate scope, and communicate incident status with impact, mitigation, and next update
- 16.7 Drill: deliver a feature in an unfamiliar repository with a short design note, targeted tests, migration/compatibility reasoning, reviewable diff, deployment/recovery instructions, and an explanation for another engineer

## 17. Integrated Implementation and Recovery Exercises · **P1**

*These connect the topics above. Extend existing suitable projects instead of building unrelated demos for every tool. Use reproducible environments and synthetic/anonymized data; never intentionally disrupt a live service for a drill.*

### 17.1 Backend system: multi-tenant asynchronous processing

- [ ] Define a concrete domain (orders, bookings, notifications, or document jobs), business invariants, workload, API contract, state transitions, and service objectives
- [ ] Implement authentication/tenant authorization, relational schema/migrations, idempotent APIs, transactional job publication, workers, retries, deduplication, replay, and reconciliation
- [ ] Add real-database/worker integration tests, concurrency/failure tests, structured logs, metrics, traces, load tests, and a reproducible deployment
- [ ] Crash after commit but before publish, and after a side effect but before ack; introduce a slow dependency, duplicate delivery, tenant-access attempt, and a schema change under traffic
- [ ] Mitigate and recover; execute rollback or roll-forward and restore a backup into a clean environment; verify invariants and quantify any loss/duplication within the stated guarantees
- [ ] Keep architecture/decision notes, benchmark conditions/results, runbook, recovery evidence, and one postmortem

### 17.2 GenAI system: permission-aware retrieval plus durable actions

- [ ] Build document ingestion and a retrieval baseline with provenance/citations, incremental updates/deletions, tenant/document ACLs, and explicit unanswerable-question behavior
- [ ] Compare lexical/dense/hybrid retrieval and reranking on a versioned dataset; tune on development examples and report held-out retrieval, answer-quality, permission, latency, and cost results
- [ ] Add one justified tool workflow with typed state, validated/authorized tools, persisted execution, bounded retries/budgets, and approval for a consequential action
- [ ] Interrupt and resume execution; change document permissions; simulate stale indexes, provider outage, malformed tool arguments, malicious retrieved instructions, and partial streams
- [ ] Demonstrate that revocation is enforced even before re-indexing completes, tool retries preserve defined side-effect guarantees, and caches/checkpoints/traces respect tenant boundaries
- [ ] Compare the agent with a fixed workflow; publish failure analysis, trade-offs, limitations, operating instructions, and measured cost per successful task

### 17.3 Evidence shared across both exercises

- [ ] README with reproducible setup, pinned environment, architecture, threat model, API/schema contracts, and explicit assumptions
- [ ] CI plus meaningful tests/evaluations; design decisions and alternatives; deployment/recovery instructions; reproducible performance/quality reports with data provenance
- [ ] Explain the system without notes, change one requirement live, identify what breaks first at higher load, and defend what you would simplify or redesign
- [ ] Label demonstrations and simulated scale honestly; a local load test or prototype is evidence of that experiment, not production operating experience

