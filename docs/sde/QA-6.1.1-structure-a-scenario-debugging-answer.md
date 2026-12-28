<a id="topic-6-1-1"></a>
# 6.1.1 Structure a scenario debugging answer

At 10:12, a support engineer posts, “Guide is hanging on policy questions.” Guide answers employees' questions using their organization's published manuals. The first dashboard you open says the question service is responsive. A second tab shows that a release began seven minutes ago. You have neither the source code nor a diagnosis. What would you ask first, and what would you do with the answer?

This is a hypothetical incident. The times, request counts, and recoveries below are supplied evidence for the exercise. Times of day use Coordinated Universal Time (UTC) so responders in different locations can align their observations. Treat each new observation as something an interviewer could reveal after you say what you would check.

## 6.1.1.1 Find out what the employee lost

“Hanging” describes an experience with an ambiguous outcome. Ask whether the employee eventually receives a complete answer, receives only the first part of a streamed answer, or gets a timeout. For Guide, measure elapsed time from a valid question attempt arriving at the application boundary through the final response. A legitimate “I couldn't find enough evidence” response can be a successful terminal response. A stream that starts and then times out is a failed attempt. The [Guide reliability lesson](QA-5.7.4-reliability-and-slos.md#topic-5-7-4) defines two service level objectives, or SLOs. Over 30 days, 99.9% of eligible attempts should succeed and 95% should succeed within eight seconds. A ten-minute incident window can expose a local regression while the compliance calculation still uses 30 days.

Use the user's lost outcome to classify the problem. **Availability** concerns whether the operation succeeds at all. **Latency** concerns how long it takes. **Cost** concerns how much resource or money each operation consumes. **Quality** concerns whether what comes back is useful and correct. These dimensions can move independently. A quick, confidently unsupported answer is a quality problem. A correct answer at nine seconds misses Guide's latency target. A deadline that ends the stream before completion also creates an availability failure. Rising spend per successful answer belongs in the cost investigation even if the user-facing request metrics look steady.

Here, the affected employees report that some questions eventually complete after a long wait and some time out. Start with latency and track failed completions alongside it. This gives you a result to restore and a reason to inspect the population underneath the overall dashboard.

## 6.1.1.2 Establish the boundary and align clocks

Ask who is affected, which operation is failing, and when the change first appears in request data. In this case, split by region, question operation, and actual feature exposure. Guide has introduced a **reranker**, a stage that scores the retrieved passages again so Guide can choose which to give the answer model. The application deploy began at 10:05 UTC and a **feature flag**, a runtime setting that selects a code path, enabled reranking for a subset of users in one region. Both paths use the same application build, retrieval service, and answer model. Uploads run through a different path and show no corresponding shift in their own completion measure.

At 10:12, you can make a first assessment from earlier arrivals that have reached a terminal outcome. To make the following comparison, pick a request window by arrival time and count it once its last arrivals have reached a terminal outcome. Guide's exercise deadline ends attempts by 12 seconds. For the 10:05 to 10:15 UTC arrival window, these are the eventual counts for eligible questions in the affected region.

| Actual question path | Attempts | Successful within 8 s | Later success | Timeout |
| --- | ---: | ---: | ---: | ---: |
| Reranking enabled | 100 | 92 | 6 | 2 |
| Original path | 900 | 900 | 0 | 0 |

The enabled path delivers timely success to 92 of 100 attempts. The region delivers it to 992 of 1,000. An aggregate can look healthy because nine out of ten attempts use the original path. Two timed-out employees remain in the denominator even if a latency chart only includes requests that successfully complete.

Now line up the first abnormal outcomes with changes in code, configuration, traffic, and dependencies. Use the time the setting took effect and request exposure records. The timestamp at which someone clicked Deploy is weaker evidence. In an interview, ask for this timeline and comparison before treating the most recent release as the cause. The flag targeted particular users, so version, tenant traffic, and workload mix can still be entangled.

## 6.1.1.3 Choose a first check that changes the next action

Ask whether comparable enabled and original-path questions begin to diverge **before the answer model starts**, using traces that cover the affected attempts. A **trace** records the stages one operation passes through and how long they take. Compare questions from the same region and interval with similar tenant load and input sizes. Include slow and timed-out attempts where instrumentation allows it. The [observability lesson](QA-5.7.2-observability.md#topic-5-7-2) explains why metrics establish the population-level symptom while traces help locate an individual delay.

```text
Question -> retrieve passages -> rerank -> answer model
                             \----------> answer model
                                original path
```

The branch matters. If comparable slow requests already spend their excess time before the model starts and the wait appears at rerank admission, investigate the newly introduced path. **Admission wait** is elapsed time after the job is submitted and before execution starts. If both paths reach the model on schedule and both then slow down, inspect the shared model provider and its account limits. If only the enabled path slows down inside generation, compare the model inputs produced by each path. Reranking can change the passages sent to the model and therefore the amount of work it receives.

The interviewer reveals that one representative nine-second completion spent 0.2 seconds in application setup, 0.5 in retrieval, 6.5 waiting for a rerank batch to start, 0.4 executing reranking, and 1.4 in answer generation through completion. In comparable original-path traces, retrieval and generation are similar. Across captured slow enabled-path attempts, the excess usually starts in the batching wait. That makes the batching policy the first thing to check.

1. A batching policy holds requests too long before starting work. Look for queued jobs waiting on their flush timer while workers are ready. Flushing means dispatching a batch even when it has room for more jobs.
2. Rerank workers have reached their capacity. Look for a growing pending queue while every execution slot is busy and for waits that track worker availability.
3. The model provider or a shared upstream service slowed the whole route. A shared slowdown should leave evidence in comparable traffic using both paths. A later provider span also cannot account for time already spent before that span begins.

This ranking follows the observations. A long pre-start wait can come from batch formation or a lack of execution slots. Choose the quickest signal that tells those explanations apart. The next lesson develops that decision in detail.

## 6.1.1.4 Reduce user harm, then test the proposed explanation

Pause the rollout. In this scenario the original path still meets its established quality checks, both paths use compatible data, and the flag can be disabled without canceling active questions. Route new questions through the original path while letting in-flight work finish or reach its existing deadline. That is a **mitigation**, a change that reduces immediate harm. A binary **rollback** restores a previous deployed application version. It is an option when the flag cannot isolate the suspect change and the older version can safely read existing state. **Scaling** adds capacity. Scaling the rerank pool would address a shortage of execution slots. It cannot shorten a timer that prevents jobs from reaching idle workers.

Record when the flag change actually reaches each serving replica. Inspect the same user-facing measures for the affected region and formerly exposed users, tracking post-change arrivals separately from in-flight work. In the next ten-minute arrival window, the formerly exposed users make 100 attempts. All 100 use the original path and finish successfully within eight seconds. Overall eligible traffic stays near its earlier level, the timeout count returns to its baseline in the observed windows, and existing answer-quality checks show no immediate regression. That supports calling the observed impact mitigated. Continue watching the affected group because one clean window leaves uncertainty about recurring or rarer failures.

The switch shows that the original path restores service under the observed load. To find the cause, inspect the recorded configuration and replay the failing traffic shape. The batching dispatcher waits for either a full batch or a timer. The new configuration sets that timer to 6.5 seconds. Quiet tenant dispatch lanes often fail to fill a batch before it fires. Worker-start events show available execution slots while those jobs wait. A controlled replay sends the same arrivals through the dispatcher twice, holding batch size and worker capacity fixed. The long wait recurs with the release setting and disappears in the replay when the timer is capped at 50 milliseconds. The replay supports the mechanism under that fixture. The cap still needs validation for throughput, cost, and answer quality before the feature returns.

A durable fix gives the dispatcher a bounded partial-batch wait and validates the configuration against that bound, using explicit time units at the boundary. Add a regression test that sends a single eligible job while a worker is free and checks that a partial batch starts within the configured scheduling budget in the test harness. Also test the full-batch path under bursty traffic. Before widening rollout, compare timely success and reranker resource use against original-path traffic. Add an alert based on user impact with batch wait as diagnostic context. Update the **runbook**, the responder's written procedure, with the query for actual flag exposure, the safe disable procedure, and the recovery checks.

## 6.1.1.5 Say what you know while the incident is active

Give responders an owner and an update time early. A small incident may have one person coordinating and investigating. When several people are involved, give one person responsibility for the response and another responsibility for keeping stakeholders informed. Keep an incident record with timestamps, evidence, and actions. A change can produce a misleading recovery story if nobody remembers which regions received it or when.

Here's what the on-call lead could tell stakeholders while mitigation is in progress.

> Since 10:05 UTC, some employees in one region have received slow answers or timed out. In the 10:05–10:15 arrival window, 8 of 100 attempts on the new question path missed the eight-second goal, including two timeouts. We are routing new questions back to the original path and checking completion for affected users. The on-call lead owns the response. Next update at 10:30 UTC.

For an interview, give the same reasoning aloud with an explicit branch. “I would compare the exposed and original paths at the point where the answer model starts. A delay before that point on the exposed path sends me to the reranker and its queue. If both paths slow down after starting the model, I'd check the shared provider first.” As evidence arrives, change your ranking. After recovery, communicate the actual cause, the remaining validation, and who owns the preventive work.

## 6.1.1.6 Try it with a different first observation

Keep the rollout and complaint. The first comparison now shows that both groups start generation on schedule and both slow down inside the model call. Provider request volume also rises around 10:05. What would you check next, and when would you still turn off reranking?

**Worked answer.** Find out whether the slowdown follows a provider account, model, or region and whether it tracks provider latency or admission limits. Compare provider attempts and input size per eligible question before and after the change. A reranker could send longer inputs or produce a traffic pattern that increases pressure on a shared dependency, so both paths can suffer even when only one path changed. If exposure increases shared load and disabling it safely reduces that pressure, turn it off and verify recovery in both groups. If both paths show comparable inputs and request rates and the evidence points to a provider-wide issue, pick a mitigation that addresses that bottleneck. The deployment timestamp remains a lead until the predicted changes appear in the evidence.

The first check earns its place when either result tells you where to look next.

## Sources

- Google, *Site Reliability Engineering*, Chapter 12 (2016). Hypothesis testing, controlled changes, and restoring service while diagnosis continues. [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)
- Google, *The Site Reliability Workbook*, Chapter 9 (2018). Incident ownership, a working record, and stakeholder updates. [Incident Response](https://sre.google/workbook/incident-response/)
- Google, *The Site Reliability Workbook*, Chapter 16 (2018). Comparing a partial rollout with a control group and using deployment controls. [Canarying Releases](https://sre.google/workbook/canarying-releases/)

Verified on: 2026-12-28
