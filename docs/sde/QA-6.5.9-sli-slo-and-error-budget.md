<a id="topic-6-5-9"></a>
# 6.5.9 SLI, SLO, and error budget

At Guide's reliability review, one engineer reports 99.94% successful questions. Another says the service missed its target. Both read the same outcome ledger. The disagreement starts with what each person means by “successful.”

## 6.5.9.1 Write the measurement so the same attempt is classified the same way

A **service level indicator (SLI)** is a defined measure of the delivered service. A **service level objective (SLO)** specifies the target and the evaluation window for that measure. A **service level agreement (SLA)** is an agreement that can attach contractual commitments and consequences to service performance. Guide's two internal SLOs from [5.7.4](QA-5.7.4-reliability-and-slos.md#topic-5-7-4) use the same rolling 30-day window and the same eligible population. The window moves as time advances.

An eligible attempt is a valid, authorized question in the agreed workload. Count it before Guide decides whether it has capacity to accept work. A local overload refusal is bad for this SLI, and an authorization rejection for a caller outside the population is recorded elsewhere. Count an eligible attempt once, even if the model is retried. At the client-visible boundary, a usable result includes the required application completion event and may be a genuinely supported insufficient-evidence response. A model outage dressed up as insufficient evidence remains a failure under this definition.

The first indicator counts successful terminal responses. Its target is 99.9%. The second counts successful terminal responses within eight seconds of eligible arrival, inclusive. Its target is 95%. A successful 12-second stream spends budget for the second objective. An interrupted stream spends budget for both. Write the criteria at this level so the person implementing instrumentation knows how to classify each case. Answer accuracy and source permissions also require their own evidence and controls.

## 6.5.9.2 Read two budgets from one set of outcomes

Suppose a completed illustrative 30-day view contains 200,000 eligible attempts. Of these, 120 fail and 10,100 succeed after eight seconds. The remaining 189,780 succeed in time. The **error budget** comes from the allowed bad fraction, `1 - target`. Multiplying that fraction by the attempts in this window gives the number of bad outcomes the objective could accommodate at this volume.

| Objective | Good / eligible | Actual bad | Allowed bad | Remaining |
| --- | ---: | ---: | ---: | ---: |
| 99.9% successful terminal | 199,880 / 200,000 = 99.94% | 120 | 200 | 80 |
| 95% successful within 8 s | 189,780 / 200,000 = 94.89% | 10,220 | 10,000 | -220 |

The 99.94% figure is correct for terminal availability. The timely success objective is already 220 events beyond its allowance at this window's volume. Investigate the late-success path, which accounts for most of the timely bad events. Restoring availability alone would still leave 10,100 late successes in this window. An example budget policy might pause risky latency changes while the team improves slot waits, then use recovery evidence to review the decision. Neither row of the table excuses a source access violation.

The remainder can change when old events leave the rolling window and new attempts arrive. A busy hour and a quiet hour spend different numbers of events for the same failure fraction. Plan from counts and request mix. A budget measured in allowed failed requests cannot be converted into an outage duration without a traffic assumption or a separate time-based objective.

## 6.5.9.3 Specify where the indicator is measured

An edge observer can count refusals and application completion at the last boundary the service controls. A successful edge write may still fail to reach the browser. If the product promise is client receipt, record that receipt where possible and account for gaps such as a browser that leaves before it can report. Name the edge indicator as an edge measurement and compare against client reports and independent full-stream probes. A probe can illuminate coverage; it is a sample of test requests, not the ledger of every user attempt.

Keep a settled-cohort rule for reports based on arrivals. At the end of an observation window, some requests may still be running. With a bounded terminal deadline, wait for the cohort to settle or show unresolved outcomes explicitly. Also distinguish a quiet period, a collection outage, and actual zero failures. With zero eligible observations the ratio is undefined. When results go missing while arrivals continue, reconcile the two sources before interpreting the SLI. Counting only terminal reports could drop precisely the requests affected by a process crash.

## 6.5.9.4 Try it when the easy fix moves the wrong number

Guide speeds up 250 of the late successes so that they finish within eight seconds. Assume no other change to the same cohort. What changes in each objective?

There are still 199,880 terminal successes, so the availability budget remains 80 events. The timely success count grows to 190,030. Its bad count falls to 9,970, leaving 30 events before breaching at this volume. A slow improvement can matter even when the availability number stays flat. [6.5.10](QA-6.5.10-burn-rate-alerts.md#topic-6-5-10) uses recent rates of budget consumption to decide when an incident calls for immediate action.

## Sources

- [Google SRE Workbook, Implementing SLOs](https://sre.google/workbook/implementing-slos/) develops good-event ratios, indicator specifications, measurement placement, and error budget policy.
- [Google SRE, Service Level Objectives](https://sre.google/sre-book/service-level-objectives/#service-level-terminology-2ksJcd) defines SLIs, SLOs, and SLAs.

Verified on: 2026-12-28
