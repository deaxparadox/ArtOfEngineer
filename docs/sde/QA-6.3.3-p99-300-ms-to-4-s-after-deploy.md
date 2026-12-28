<a id="topic-6-3-3"></a>
# 6.3.3 p99 rises from 300 ms to 4 seconds after deploy

Guide’s policy-search endpoint is normally quick. A deployment begins at 11:00 UTC, and the regional p99 moves from 300 milliseconds to four seconds. Here **p99** is the 99th-percentile threshold of measured response times. Support reports some searches stalling while most still feel normal. Which observation would justify acting on the deployment?

## 6.3.3.1 Compare exposure before blaming a component

Compare request counts, timeout counts, and the latency distribution for equivalent search requests on both versions in the same region and interval. Use actual version exposure and keep the operation and measurement boundary fixed. The [percentiles lesson](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) shows why pooling dissimilar traffic can obscure the problem. Compare end-to-end timings with traces that cover slow requests. Look for the earliest stage where the groups diverge.

In this exercise, only the new build’s requests with the optional citation-preview feature show the long tail. A representative search spends 250 ms on retrieval, then 3.5 seconds waiting on a preview lookup before rendering. An unchanged retrieval time weakens a database-search regression as the explanation for this particular trace. If both versions slowed inside retrieval, shared database contention or a traffic change would deserve the first investigation.

## 6.3.3.2 Remove the delay without removing the answer

Pause the rollout. Guide’s existing flag disables the preview while keeping the policy results and their authoritative links. Verify flag propagation, then compare the affected cohort’s p99, timely successes, and failures at similar request volume. Look for the disappearance of the preview wait in traces. The team later confirms that preview tasks wait behind bulk imports in a shared pool. Put optional previews behind a bounded wait and isolate their capacity if replay at representative burst levels supports the change. Add rollout checks by feature exposure and test search behavior while bulk work fills its pool.

## 6.3.3.3 Try it with both versions slow

What changes if preview waits rose on the new build but the original build also slowed in retrieval?

**Worked answer.** Keep two hypotheses live. A preview delay explains some exposed requests, while shared storage or capacity can affect both builds. Disable the optional preview if justified, then look for which population improves and whether retrieval remains slow. A partial recovery is evidence about one contributor.

## Sources

- Google. Representative release comparisons and shared dependencies between rollout groups. [Canarying Releases](https://sre.google/workbook/canarying-releases/)
- Google. Why tail latency and volume help reveal saturation. [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)

Verified on: 2026-12-28
