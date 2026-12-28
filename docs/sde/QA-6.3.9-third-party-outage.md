<a id="topic-6-3-9"></a>
# 6.3.9 Third-party outage

Guide can still find authorized policy passages, but answer generation starts timing out. The model provider's status page is quiet. Some API handlers retry the call twice. Users' browsers also retry their requests. Which check distinguishes a provider problem from a local connectivity problem, and what can Guide do now?

## 6.3.9.1 Locate the failure and count attempts at each boundary

For one failing request, separate connection setup, provider response time, and Guide's own wait before sending. Compare a known lightweight request from the affected deployment with one from an independent environment authorized for that account. Check scope by provider account, model, and region, using local observations and the provider's service evidence. If only one Guide deployment cannot establish connections, investigate its network or configuration. In this fixture, two independent authorized environments connect but time out after request submission. Provider attempts per user question also rise, and local workers begin filling. The supplier failure and local amplification need separate mitigation.

## 6.3.9.2 Contain the extra work while retaining a safe product path

Restrict retries to one layer with a finite deadline and a **retry budget**, a limit on extra attempts over time. Use backoff and jitter, meaning delays with randomized variation, when repeated attempts can help. A **circuit breaker** temporarily stops normal calls to an unhealthy dependency while admitting limited recovery probes. Guide can return a clearly labeled set of links to currently authorized sources while leaving generated answers temporarily unavailable. Count degraded results separately from full answers. If supporting another model or region, verify data handling, capacity, and output quality before rerouting customer requests.

Once probes and real completions recover, increase traffic gradually and watch attempts per question, worker occupancy, and full-answer success. [5.4.5](QA-5.4.5-retries-with-backoff-and-jitter.md#topic-5-4-5) and [5.4.7](QA-5.4.7-circuit-breaker.md#topic-5-4-7) develop the retry and breaker mechanisms.

## 6.3.9.3 Try it when the provider times out after a write

The dependency creates an external record instead of generating text. What does the timeout permit you to conclude?

**Worked answer.** It establishes that Guide did not receive a timely reply. The external effect can still exist. Resolve the prior operation using its stable identity and the dependency's documented idempotency or reconciliation mechanism before issuing another write.

## Sources

- AWS Builders' Library. Layered retries, retry amplification, deadlines, and jitter. [Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter)
- Google. Retry budgets, constrained queues, and graceful degradation during cascading failures. [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)

Verified on: 2026-12-28
