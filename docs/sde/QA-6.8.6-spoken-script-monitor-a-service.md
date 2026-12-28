<a id="topic-6-8-6"></a>
# 6.8.6 Practice a 90-second spoken script: how would you monitor X

An interviewer asks, “How would you monitor our service?” Make “our service” concrete. Use Guide's policy-answering route, where a user needs a legitimate terminal answer and can be left waiting even after text starts to appear. The targets below come from Guide's hypothetical objectives in [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9).

## 6.8.6.1 Spoken answer

> I’d start with what the user needs. For Guide, I’d count valid, authorized question attempts before overload admission, then record whether each receives a successful terminal response. My objectives are 99.9 percent terminal success and 95 percent successful within eight seconds, both over a rolling 30 days. An overload refusal or an interrupted stream stays in the denominator.
>
> I’d chart eligible traffic, terminal failures, and latency to first content and full completion. For diagnosis I’d add model slot occupancy and oldest queue age. I’d break these down by route and region and use a trace ID in individual logs to investigate one attempt. A probe outside the service would read a known answer through the final event so it could detect an outage the application never saw.
>
> I’d page when failure is consuming the error budget quickly over both a sustained and a recent window. The page should name the owning team and link to the first checks and a mitigation in the runbook. I’d review answer quality on a separate sample against current authorized policy. A stream can complete quickly and still give the wrong rule.

## 6.8.6.2 Rehearse how you would use the measurements

An error budget is the bad fraction allowed by a service objective. **Burn rate** compares recent bad outcomes with that allowance. The paired windows in [6.5.10](QA-6.5.10-burn-rate-alerts.md#topic-6-5-10) distinguish sustained impact from a recent recovery. In the spoken answer, name the user event, one internal diagnostic, and one action. Listing four signal names without an event boundary leaves the interviewer unable to tell whether all incoming attempts were represented.

**Try it.** Every instance reports healthy and the request counter stops moving. How do you distinguish quiet traffic from a telemetry outage?

**Worked answer.** Compare the application signal with independent arrival evidence and an outside probe. If the probe fails and application data is missing, inspect the delivery path and collection health. If the probe succeeds, check whether the actual ingress counts fell to zero or the terminal records were lost. An empty denominator gives no success fraction. [6.8.7](QA-6.8.7-spoken-script-cut-llm-cost.md#topic-6-8-7) uses the same request boundary for cost accounting.

## Sources

- [Google SRE, Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/) describes latency, traffic, errors, saturation, and the use of probes.
- [Google SRE Workbook, Implementing SLOs](https://sre.google/workbook/implementing-slos/) explains good-event ratios and where to measure them.
- [Google SRE Workbook, Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) discusses burn rates and paired time windows.

Verified on: 2026-12-28
