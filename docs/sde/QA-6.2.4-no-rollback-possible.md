<a id="topic-6-2-4"></a>
# 6.2.4 No rollback possible

Guide is again delivering late policy answers. You say you would move traffic to the last known good version. The interviewer changes one fact. The old version reads an index that was retired at cutover, and it cannot read the replacement. The old image is still in the registry, but the new index already contains published revisions the retired path never saw. The current database still holds the authoritative manuals and publication state. What can you restore now, using the system you still have?

This is a variant of [6.1.1](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1). In that incident the feature flag could select a working original route. Here that route depended on the retired index. Availability of an old binary and availability of a usable old serving path are different facts.

## 6.2.4.1 Locate the incompatibility and keep the working state

Ask for the first incompatible dependency between the old version and current state. Is the index missing, is the stored representation unreadable, or is the old copy stale? Each defeats a restart in a different way. In this drill the index has been retired and the old reader understands only its format. Even if an old index snapshot can be restored, verify which documents were published or revoked after the snapshot before allowing that copy to serve. A health check that reads one old document would tell you very little about current correctness.

Keep the authoritative current state. Pause additional rollout changes, identify the affected region and tenants, and trace the current request path. Here, retrieval from the replacement index and the authoritative access check finish in their usual time. The rerank dispatcher sometimes waits 6.5 seconds to fill a batch while known eligible workers are idle. This is the rule-out comparison from [6.1.2](QA-6.1.2-rule-out-questions.md#topic-6-1-2). Adding workers would leave that timer in the way. A **roll-forward** deploys a compatible fix on the current architecture, preserving the state that architecture already accepted.

## 6.2.4.2 Find a reversible control inside the current architecture

Use the smallest available control that removes the measured delay and preserves users' access to the right documents. Suppose the dispatcher has an independently configurable **flush timeout**, the maximum wait to form a partial batch when fewer jobs than expected have arrived. A tested shorter timeout is a candidate. It keeps reranking in use, although smaller batches may do less work per unit of compute. Start with a small affected cohort, verify that the timeout actually propagated, and measure eligible completions, timeouts, queue age, and reranker capacity. If workers fill up as batches shrink, there is a new bottleneck. If this configuration change fails, restore the previous setting or isolate the affected cohort under the incident plan. That reversal concerns a setting on the supported path.

Now suppose the setting is baked into the running version. The application team can patch the current dispatcher or add a bounded alternative inside the new reader. Before taking the alternative, check the order of authority and computation. In this variant, the access check independently validates each candidate revision against the current authoritative store before any text goes to the model. The reranker only reorders the passages that survived. With an explicit product decision, the patch can reuse the base order of already authorized passages when reranking would exhaust its allotted time. A response still needs enough cited evidence to qualify as a valid answer. Otherwise send the product's honest insufficient-evidence response where appropriate, or report that the operation is temporarily unavailable. Count unavailability as a missed eligible attempt.

```text
Current index -> verify current access -> eligible passages
                       eligible passages -> rerank -> answer
                       eligible passages -> base order -> answer
```

This is **graceful degradation**, serving a supported result with reduced capability or relevance when full work cannot finish. It needs an explicit time budget. If a request can wait 6.5 seconds for reranking before beginning fallback and generation usually takes two more, the fallback starts too late to meet an eight-second goal on even that simple trace. Choose its trigger from the available request budget and allow time for generation and sending the response. A measured latency distribution can guide that choice. It cannot guarantee completion for every request. Also ensure that work abandoned by the request releases its rerank slot or queued job as intended. A fast response can hide background work that continues to overload the system.

If no safe partial service can be deployed quickly, use an existing admission limit to keep queues bounded, pause nonessential competing work where it shares the constrained resource, and make refusals explicit. **Admission control** decides whether new work can enter a system given its remaining capacity. Limiting arrivals can protect successful completions during overload. It cannot remove a batching timer, and denied eligible attempts remain visible in your recovery numbers.

## 6.2.4.3 Verify both the speed and the contract

Ship the smallest compatible change to a limited population with an observation window and clear stop criteria. For the base-order option, test a known permitted question and a restricted or revoked document in a controlled environment first. On live traffic, compare timely success, the remaining queue, answer support and citation quality, and the share of requests using the alternate path. Track both the patch and the fallback choice per attempt so you can tell which population actually received the mitigation. A lower completion time paired with unsupported answers is a trade that should fail the quality gate in this exercise.

Tell stakeholders which capability was reduced and what remains available. Keep the stable current version, the temporary control, and the long-term fix distinct in the incident record. In this case the durable change is a bounded rerank wait with regression tests for sparse and bursty arrivals. For the next index cutover, define how long a current, verified old route remains available and what recovery controls exist after it is retired. [6.2.2](QA-6.2.2-destructive-migration.md#topic-6-2-2) and the [migration-path lesson](QA-5.11.4-migration-path-when-constraints-change.md#topic-5-11-4) address the data side of that decision.

## 6.2.4.4 Try it when the slow stage also enforces access

Change one fact. The rerank service is also the only component that discards passages from revoked revisions. Retrieval has the new index but no authoritative revision check. Can you deploy the base-order alternative during the incident? What is the fastest change you would consider?

**Worked answer.** The alternative can expose revoked passages to the model and to employees. First check whether the separately controlled flush timeout can be reduced while keeping the access check in place. If that control is unavailable, keep the affected operation restricted and patch the current path to enforce authoritative access before any bypass. Check revoked, permitted, and cross-tenant cases before treating it as a serving option. While that work is pending, communicate the affected capability and measure refusals and completions separately.

The old version is useful only with the dependencies and current state it needs. When they are gone, choose a forward action whose own effects you can contain and verify.

## Sources

- AWS Builders' Library. Verifying compatibility between versions before a rollout so rollback remains viable. [Ensuring rollback safety during deployments](https://builder.aws.com/content/3F04j2yRAAMBuPSPs50xwXZqg01/ensuring-rollback-safety-during-deployments)
- Google, *Site Reliability Engineering*, Chapter 22 (2016). Bounded queues, shedding excess work, and supported degraded responses. [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/#load-shedding-and-graceful-degradation)
- Google, *The Site Reliability Workbook*, Chapter 16 (2018). Limited release exposure, selection of quality and reliability signals, and comparisons with a control. [Canarying Releases](https://sre.google/workbook/canarying-releases/)

Verified on: 2026-12-28
