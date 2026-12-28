<a id="topic-6-3-10"></a>
# 6.3.10 Cache stampede

At 09:00, the cached display metadata for Acme's most-used manual expires. Guide sees 120 cache misses for the same revision in one second and 119 closely matching database reads before the first result refills the cache. This is a **cache stampede**, the repeated origin work triggered when concurrent requests miss the same cached value.

## 6.3.10.1 Test for repeated work on the same key

Compare misses by protected key scope and expiration time with origin calls and refill start and end times. If many calls overlap for the same key, combine them or limit fills. If the calls address 120 distinct cold keys, combining requests for each key will not remove 120 legitimate fills. Examine cache eviction, scheduled invalidation, and a deployment that changed key format before assuming natural expiry caused the event.

## 6.3.10.2 Bound how many callers may refill

Keep duplicate reads from burying the database. **Request coalescing** lets one caller fill a key and gives other callers the result when it is ready. Require a shared mechanism if the guarantee spans replicas. Bound how long followers wait and specify what happens if the leader fails. Give unrelated keys different expiration times to reduce synchronized misses. Where product policy permits slightly old display metadata, serve it briefly while one refresh runs. Perform a current authorization and revision eligibility check independently, and never use stale access decisions to serve revoked content.

Verify by making many simultaneous reads immediately after one expiration, then repeating with a failed refill and with a concurrent revision update. Expect few origin calls for the first case, bounded waits for the second, and no promotion of an outdated revision in the third. [5.3.4](QA-5.3.4-caching-layers-eviction-and-invalidation.md#topic-5-3-4) includes a runnable cache race and explains revision-aware refill.

## 6.3.10.3 Try it across replicas

Twelve API processes each use a local mutex per key and the origin still sees twelve concurrent fills. Did the lock fail?

**Worked answer.** Each mutex can serialize work inside its own process. The observed twelve fills fit that scope. Check whether twelve fills already meet the origin budget before paying for coordination across machines.

## Sources

- IETF, RFC 9111 (2022). HTTP cache request collapsing and constraints on which requests can share a response. [HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html#section-4)
- Google. Bounding queued work and serving degraded results only where appropriate. [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)

Verified on: 2026-12-28
