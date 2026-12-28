<a id="topic-6-5-5"></a>
# 6.5.5 RED vs USE

Guide gets slower over lunch. The team adds two API replicas and watches CPU usage fall. The queue for model generation keeps growing, and employees wait as long as before. The replicas share the same 16 model slots, a limit on how many provider calls can run at once. To understand what the extra replicas bought, we need to measure the service employees use and the resources it depends on.

## 6.5.5.1 Start with the service boundary

**RED** stands for rate, errors, and duration. Rate measures completed attempts per unit time for this view. Errors tells you which of those attempts failed. Duration describes how long they took. Guide uses eligible terminal outcomes, including overload refusals and interrupted streams. The metric population must stay consistent with [6.2.5](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5), where the initial HTTP status and the final outcome can disagree.

Use the same calculation twice, for Guide and for the provider calls made on its behalf. In an illustrative minute, Guide records 600 terminal attempts and 60 failures. That is 10 terminal attempts per second with a 10% failure fraction. During the same minute it starts 960 model calls, some of them retries. Model demand is 16 call starts per second. To calculate the provider's RED error fraction, count its failed finishes and all its finishes at the same boundary. A burst of starts can land in a different window from the finishes. A provider retry adds load even when the corresponding Guide attempt eventually succeeds.

For duration, compare the successful completion distribution with failure duration. If Guide starts rejecting immediately when the queue is full, the aggregate mean can fall as service gets worse. A latency chart split by terminal outcome makes this interpretation visible.

## 6.5.5.2 Ask what the work is waiting for

**USE** stands for utilization, saturation, and errors. Apply it to a bounded resource. Utilization describes how busy or occupied it is. Saturation describes excess work trying to use it, often visible in a queue. Errors are resource-specific failures. For Guide's shared generation allowance, occupied slots divided by 16 measures occupancy at a point in time. The age of the oldest queued job and the distribution of waits to acquire a slot show what happens to work beyond that allowance. Admission timeouts tell us how often work gives up waiting for this resource.

| Question | Service view with RED | Resource view with USE |
| --- | --- | --- |
| How much work is moving? | Guide attempts finishing per second | Model slots occupied out of 16 |
| Where is pain visible? | Failed terminal outcomes and slower full answers | Jobs queued and time spent waiting for a slot |
| What failed here? | Interrupted stream or refusal | Admission timeout at the slot pool |

The same views help further down the path. A database query service has a request rate, errors, and duration. Its connection pool is a resource with occupancy, checkout wait, and acquisition errors. Define the boundary before interpreting a name like “timeout.” A caller reporting a database timeout and the pool recording an acquisition timeout answer different questions.

## 6.5.5.3 Test what adding capacity would change

All 16 model slots remain occupied across repeated observations. Oldest queue age rises from 150 milliseconds to 1.2 seconds, while duration *after slot acquisition* stays near its baseline. More API replicas leave that shared constraint in place. Check why work is arriving at the pool faster than it can leave. Compare eligible arrival rate, retries, and the time each call occupies a slot. Segment by deployment version, or replay the same workload with the prior retry policy, to see whether retry amplification explains the additional demand.

If bounded retry reduction lowers pool wait and Guide's timely completion recovers at comparable arrival volume, the two views support the mechanism together. If the pool clears and the customer symptom remains, move to the next stage on the slow path. A busy resource can be working as designed, and an unbusy one can still report errors.

## 6.5.5.4 Try it with two full pools

Two otherwise identical pools both show 16 of 16 slots in use. In one, waiters typically acquire a slot within 20 milliseconds. In the other, the oldest queued job stays above two seconds and the admission deadline is reached repeatedly. Which observation changes the operational decision?

Full occupancy tells you both pools are using all 16 slots at those observations. The second pool has sustained waiting and repeated timeouts, evidence that demand is pressing past what it can serve within the deadline. Check the terminal outcomes on its Guide route to measure user impact. The saturation difference motivates the extra signal in [6.5.6](QA-6.5.6-golden-signals.md#topic-6-5-6).

## Sources

- [The RED Method](https://grafana.com/blog/the-red-method-how-to-instrument-your-services/#the-red-method) records Tom Wilkie's explanation of rate, errors, and duration for services.
- [The USE Method](https://www.brendangregg.com/usemethod.html) defines utilization, saturation, and errors for resources and discusses software limits.
- [Prometheus Instrumentation](https://prometheus.io/docs/practices/instrumentation/#online-serving-systems) explains how event boundaries affect request, error, and latency counts.

Verified on: 2026-12-28
