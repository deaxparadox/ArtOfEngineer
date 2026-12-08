# Learning Map v2: SDE Role (Python Backend + AI-flavoured)

# TIER A: DEPTH

## 1. DSA · baseline 0–1 · **P0/P1** (scope: easy → medium; no LeetCode Hard)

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
- 1.4 Interview craft: restate, examples, approach, complexity, edge cases, test; think aloud; handle being stuck (see §13)
- 1.5 Machine-coding format: small system coded in 60–90 min (parking lot, splitwise, LRU)

## 2. Python Core and Async · baseline 2 · **P1**

- 2.1 Language
  - [ ] Data model: mutable/immutable, references, copy vs deepcopy; list vs tuple; why dict keys are unique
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

## 3. SQL and Databases · baseline 0–1 · **P0** (biggest resume mismatch)

- 3.1 SQL: SELECT/WHERE/GROUP BY/HAVING; JOINs (all types, self, anti-join); subqueries and CTEs (incl. recursive); window functions; NULL semantics; set operations
- 3.2 Modelling: keys, constraints, normalization (1NF–3NF) and when to denormalize; many-to-many; multi-tenancy (tenant_id, schema-per-tenant, RLS); soft delete and audit columns
- 3.3 Performance: B-tree/composite/partial/covering indexes; leftmost-prefix; EXPLAIN ANALYZE; N+1 (causes, detection, fixes); keyset vs offset pagination; connection pooling
- 3.4 Transactions: ACID, isolation levels, row locks, SELECT FOR UPDATE, deadlocks, optimistic locking, unique constraints for race prevention
- 3.5 Migrations: safe add/backfill/NOT NULL/rename, zero-downtime, phased migrations (your business→location-scoped migration), Alembic/Django internals
- 3.6 Other stores: Redis (types, TTL, caching, locks, pub/sub); Redis vs Postgres for caching; SQL vs NoSQL; Supabase (what it is and is not)
- 3.7 Analytics SQL (also feeds §9): dedupe with ROW_NUMBER, nth highest, top-N per group, gaps-and-islands, running totals, cohorts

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

## 7. Your Projects: Stories and Metrics · **P0**

- 7.1 Metrics ledger (one table): claim · exact number · how measured · baseline · your role · evidence · answer if challenged
  - [ ] 9 root causes (list all) · 11 s → 2.1 s · 50+ migrations / 30+ tables · 167 pages vs \~50 · hallucinated variants → schema + allowlist
  - [ ] **Add the numbers interviewers asked for:** which model and why (OpenAI vs local), cost per prompt/page, whether two models were used
- 7.2 Per project (Staffmind, Founder's Lab, StructureIQ, VoiceOpsAI, rescue): 60-sec / 3-min / deep-dive; architecture from memory; decisions + rejected alternatives; what you'd change
  - [ ] Confirm project names and which are on the resume (VoiceOpsAI, StructureIQ vs "StructuredIQ")
- 7.3 Behavioural bank: introduce yourself; service vs product company; team structure; why leaving; why this company; strengths/weaknesses; conflict; failure; ownership; deadline pressure
- 7.4 "Current CTC" and salary talking points (honest, forward-looking)

---

# TIER B: BREADTH (concept level, one-minute trade-off answers)

## 8. AI / LLM Engineering · baseline 2 · **P1** (depth only on what your resume claims: RAG, LangGraph, function calling, streaming, vision pipeline)

- 8.1 LLM basics: tokens, context window, temperature/top-p, embeddings, hallucination, structured output, function/tool calling, cost/latency
- 8.2 RAG: ingestion and chunk strategies; mixed content (tables, images, audio) and keeping chunks semantically coherent; embeddings and cosine similarity; vector stores (pgvector vs Pinecone; "SQL vs NoSQL vector DB"); hybrid search; reranking; query rewriting; 10M+ document index architecture (partitioning, tiered/hierarchical indexes); RAG vs fine-tuning vs long context; when not to use RAG
- 8.3 Agents and orchestration: workflow vs agent; ReAct/plan-and-execute/router; LangGraph (state, checkpointing, human-in-the-loop, streaming); tool design; guardrails; loop and budget limits; multi-provider/agent routing and fallback
- 8.4 MCP (concept): what it is; MCP vs plain HTTP calls vs agent tools; how the agent picks a tool (from tool descriptions in context); security (tool poisoning as indirect prompt injection, allowlists, version pinning, isolating privileged tools from tools that read untrusted content)
- 8.5 Memory in agents: short-term vs long-term types and where each is used (verify taxonomy at study time)
- 8.6 Prompting and safety: prompting techniques; prompt injection and prevention; PII; output validation; consistent answers at scale (caching, determinism); regulated domains (e.g., healthcare) as concept; agent payments flow (concept)
- 8.7 Real-time voice: STT → LLM → TTS latency budget, interruptions (your Staffmind/LiveKit work)
- 8.8 Take-home readiness: small agent/RAG app in 1–2 days with tests, README, evals
- *Evaluation, cost and debugging for AI live in §6.*

## 9. Data Engineering (breadth) · **P2** (many "Python Developer" postings are pipeline-flavoured)

- [ ] Lifecycle; OLTP vs OLAP; batch vs streaming; ETL vs ELT; lake/warehouse/lakehouse; medallion
- [ ] Modelling: star/snowflake, facts/dimensions, grain, SCD types
- [ ] Python for data: pandas, generators, file formats (CSV/JSON vs Parquet/Avro), validation (Pydantic, pandera concept)
- [ ] Spark concepts: driver/executor, lazy evaluation, shuffle, partitioning, broadcast joins, skew, small files
- [ ] Airflow: DAGs, idempotent tasks, retries, backfills; dbt (concept)
- [ ] Reliability: late-arriving data, exactly-once vs at-least-once, schema evolution, data-quality checks, CDC (concept)
- [ ] Kafka basics; cloud data stack equivalents (AWS/Azure/GCP)
- [ ] Optional small evidence project: source → Parquet → transform → warehouse with Airflow, tests, README

## 10. Document AI / OCR (breadth, tied to StructureIQ) · **P2**

- [ ] Three approaches: classical OCR + rules; OCR + layout + LLM structuring; vision-language model direct
- [ ] Preprocessing (deskew, denoise, DPI); engines (Tesseract, PaddleOCR, cloud services); tables and key-field extraction
- [ ] Metrics: CER/WER, layout IoU, table TEDS; why generative parsers break classic metrics
- [ ] Confidence scoring and human review; cost per page; engine choice by budget/accuracy/latency; large-document handling (lazy loading, queues)

## 11. Cloud and DevOps · **P1/P2**

- [ ] Docker (images, layers, compose, multi-stage); why containers
- [ ] AWS essentials (EC2, S3, RDS, IAM, CloudWatch); Azure equivalents (blob storage, container services: verify service names at study time)
- [ ] Nginx/reverse proxy, TLS; Gunicorn/uvicorn; CI/CD basics; Linux and Git fluency
- [ ] Monitoring stack: Prometheus, Grafana, Loki; where logs are stored

## 12. Frontend (lite) · **P2** (React and Next.js are on your resume)

- [ ] JavaScript: var/let/const, closures, callbacks, promises, async/await, event loop
- [ ] React: state vs props, hooks, `useState`, `useEffect`, `useMemo`/`useCallback`, fetching data from a server
- [ ] Next.js rendering basics; calling backend APIs; Tailwind (basic)

