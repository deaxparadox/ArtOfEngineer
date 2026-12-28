<a id="topic-6-8-5"></a>
# 6.8.5 Practice a 90-second spoken script: debug a slow API

An interviewer says, “Guide's question API got slow this morning. The error chart is flat. How would you debug it?” You have enough time to explain a first observation, a decision that follows from it, and how you would know a mitigation worked. Start from the user's wait. The slow-lookup drill in [6.8.3](QA-6.8.3-break-things-in-the-exercise-environment.md#topic-6-8-3) gives you a concrete case to carry through the answer.

## 6.8.5.1 Spoken answer

> I’d establish which users and routes are slow, when it started, and what changed. I’d compare the time users wait for first useful content and for the full result. I’d look at the 95th percentile and the fraction of eligible attempts that finish successfully before the deadline. A flat HTTP error chart can miss a stream that stops after its headers.
>
> My first check would compare a slow request with a healthy one of the same type. I’d use their traces to see whether the extra time is spent waiting for a worker, fetching policy, running the model, or delivering the answer. If the lookup span grows while worker wait stays low, I’d check the database query, connection wait, and recent changes on that path.
>
> If the extra delay tracks a recent setting and I can reproduce it, I’d roll back that setting in the affected scope. Then I’d repeat the client probe and check that real users complete on time again at comparable traffic. I’d record the change, the evidence, and a regression test for the boundary that failed.

## 6.8.5.2 Rehearse the decision, then change the symptom

Read the answer aloud at a conversational pace. The 95th percentile, or p95, marks the point near the slow end of the measured durations that about 95% are at or below. When you say “same type,” identify one attribute that makes the comparison useful, such as route, deployment, or whether the request needed retrieval. Give the trace finding a consequence. If the first check delays your decision rather than narrowing it, shorten the setup. [6.1.2](QA-6.1.2-rule-out-questions.md#topic-6-1-2) develops this kind of branching check.

**Try it.** The interviewer says the first useful content arrives on time but the completed answer is late. Your sample traces show that lookup and time to first model output are stable. What changes in the spoken answer?

**Worked answer.** Switch the first branch to the interval after the first output. Compare provider output progress and writes to the edge with what the browser receives. If useful output continues upstream and delivery stalls after it, inspect buffering and connection-close evidence. Verify with a client reading through the final event. [6.8.6](QA-6.8.6-spoken-script-monitor-a-service.md#topic-6-8-6) asks you to design the ongoing monitoring for this path.

## Sources

- [Google SRE, Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/) develops evidence-driven diagnosis and testing hypotheses.
- [Google SRE, Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) explains user symptoms and the use of latency distributions.
- [OpenAI Latency Optimization](https://developers.openai.com/api/docs/guides/latency-optimization) distinguishes time to first token from end-to-end latency.

Verified on: 2026-12-28
