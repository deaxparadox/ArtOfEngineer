<a id="topic-6-1-2"></a>
# 6.1.2 Rule-out questions

In [Guide's slow-answer incident](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1), eight of 100 attempts on the new question path miss the eight-second target. Two time out. All 900 attempts on the original path succeed within the target. An interviewer asks what you would inspect. “I'd check the logs, traces, database, and model provider” names several places to look, but leaves you with the same decision as before. Which observation would send you to the dispatcher, and which would send you to the model provider?

## 6.1.2.1 Write down what each cause predicts

Guide first retrieves relevant passages, optionally reranks them, then asks its answer model to generate the response. Both paths use the same provider, but the new path can change what reaches it. Three explanations are initially plausible. The new stage might hold questions before generation. The provider might slow down on both paths. The provider might also take longer only on the enabled path because it receives different inputs.

Separate the time before generation starts from the time between generation starting and the terminal response. In this exercise, generation start means the application begins the outbound provider call, and the latter interval includes provider response and application work through completion. A **rule-out question** asks for an observation that makes a specific explanation unable to account for the measured symptom, or at least less plausible when the observation is incomplete. State each answer you expect and how your next action changes.

| First place extra time appears | Explanation to test next |
| --- | --- |
| Before generation, concentrated in the enabled path | Locate the wait between retrieval and model call. Inspect rerank admission and execution. |
| After the model call starts, on both paths | Compare timings around the shared provider call, including what happens after it returns. Inspect shared dependencies where time actually grew. |
| After the model call starts, on the enabled path | Compare input length, selected passages, provider account, and model settings on similar questions. |

Compare the same operation, region, and interval. Check which flag value each request actually used. A **cohort** is a group of observations treated as a unit for comparison, such as eligible questions that experienced the enabled path. Different tenants, payload sizes, or traffic rates can create a difference between cohorts even when the feature itself behaves as intended. If the two paths show extra time in several stages, quantify each contribution and investigate more than one cause. A branch in the investigation is a choice about what to test next.

In the supplied evidence for Guide, the representative slow success has already spent 7.6 seconds before the model call starts. A comparable original-path request starts the call at 0.7 seconds. Most of the difference has already accumulated at the batching boundary. The provider cannot account for that earlier elapsed time in this request. It could still contribute to another request, or affect an upstream resource through some other dependency. The comparison constrains the claim to the stage and requests that were actually observed.

## 6.1.2.2 Make the next check discriminate between mechanisms

The rerank stage has two ways to make a question wait. The dispatcher can hold the job while it builds a batch, or it can have a batch ready while all execution slots are occupied. Both increase time between submitting a job and starting it. Overall worker utilization and an undifferentiated queue-depth graph can look similar over a ten-minute interval.

Ask for the dispatcher events for a single affected job, along with its lane's ready-worker count and its dispatch reason. A **lane** here is a tenant's group of jobs eligible to batch together. A ready worker must be able to execute that tenant's job, given routing and capacity rules. An idle worker in another region is irrelevant. Use the matching job or batch identifier and, where possible, elapsed times recorded by the same dispatcher. Comparing wall-clock timestamps from two hosts without knowing their clock agreement can make a handoff appear earlier or later than it was. The [logical-clocks lesson](QA-5.10.7-physical-vs-logical-clocks.md#topic-5-10-7) develops that distinction.

Here are the supplied events for the nine-second request. Times are relative to that request's arrival. The dispatcher records an eligible slot available throughout the batch wait.

```text
0.7 s   submitted, partial batch starts forming
7.2 s   flush timer fires, partial batch becomes ready
7.2 s   ready batch dispatched to an eligible worker
7.6 s   rerank result returns, model call starts
9.0 s   final answer reaches the application boundary
```

From 0.7 to 7.2 seconds, the batch is still forming. At the recorded resolution, the batch is dispatched as soon as it becomes ready. If all execution slots had been exhausted, you would expect a ready batch to wait until a suitable worker freed up. That did not happen here. The data directs you to the waiting rule and the active timeout value. Check other affected requests the same way before extending the finding to the whole cohort.

Suppose the dispatcher shows the opposite. A full batch is ready at 0.8 seconds and waits until 7.2, when the first eligible slot frees up. The same end-to-end delay now calls for a capacity investigation. Examine how many requests arrived, how long existing batches held slots, and whether routing concentrated traffic in one lane. A short flush timer would have little effect on this already full batch.

## 6.1.2.3 Verify that the evidence could have shown the failure

An interviewer says there are no traces with a rerank error. Before using that to clear the stage, ask whether timeouts and slow requests are retained and whether the trace records the wait before execution. A **span** is the record of one operation within a trace, usually with a start and end. A worker execution span can be fast and successful while the question spent six seconds waiting for that span to begin. Some timed-out questions might never get an execution span at all.

Compare the instrumented counts with the known 100 enabled attempts, including the two timeouts. Sampling retains only some traces. A decision made when a request begins cannot use its eventual timeout outcome. Sampling that considers spans after they are collected can favor slow or failed traces, if those spans arrive in time and the system is configured to retain them. Those traces help explain mechanisms. The eligible attempt counts are the basis for the impact rate.

If the execution spans are all you have, use request completion records, dispatcher queue-age metrics, and correlated enqueue and dispatch logs to look for the missing interval. If those cannot cover the affected jobs, say what remains unknown and run a bounded comparison with the missing events recorded. For example, replay the same arrivals and input mix twice in isolation, changing just the flush timeout. Look for the wait before dispatch to shrink while execution time stays comparable. If the change leaves the delay intact, return to the other explanations. Before calling a production mitigation effective, check the real user outcome separately. [6.1.1](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1) shows the flag change and that recovery check.

## 6.1.2.4 Try it when the data contradicts your leading guess

The chart you first see says rerank workers usually have spare capacity, but two affected tenants consistently wait for a ready batch to start. The chart aggregates workers across regions. Their traces show normal execution time after the batch starts. What observation would determine whether adding workers in a given region could help?

**Worked answer.** Ask whether the ready batch had an eligible worker slot in its own routing group during the wait. Match that slot information to the dispatch interval rather than taking the global utilization at face value. If every eligible slot was occupied, investigate regional or tenant-specific capacity and test whether redistributing or adding eligible capacity reduces the wait. If eligible slots were free, inspect why the dispatcher did not assign them. Normal execution time after dispatch leaves both explanations open. Once you know which users and stages were slow, the next question is how much of the population experienced that delay.

## Sources

- Google, *Site Reliability Engineering*, Chapter 12 (2016). Using predicted observations and controlled changes to test competing explanations. [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/#theory)
- Google, *The Site Reliability Workbook*, Chapter 16 (2018). Comparable rollout populations, attribution, and shared failure domains. [Canarying Releases](https://sre.google/workbook/canarying-releases/)
- OpenTelemetry documentation. Span timing, events, and asynchronous associations between spans. [Traces](https://opentelemetry.io/docs/concepts/signals/traces/#spans)
- OpenTelemetry documentation. How early and late sampling decisions affect retained traces. [Sampling](https://opentelemetry.io/docs/concepts/sampling/)

Verified on: 2026-12-28
