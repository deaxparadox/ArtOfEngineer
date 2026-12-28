<a id="topic-6-5-6"></a>
# 6.5.6 Golden signals

Ten minutes before Guide starts rejecting questions, the dashboard looks almost normal. The browser still gets complete answers. Traffic is steady. Meanwhile, the queue to acquire a model slot is growing older. By the time errors show up, the team has lost a chance to investigate what was already changing inside the service.

## 6.5.6.1 Put the user symptom and the capacity signal on one timeline

Google's four **golden signals** for monitoring are latency, traffic, errors, and saturation. [6.5.5](QA-6.5.5-red-vs-use.md#topic-6-5-5) measures a service's rate, errors, and duration and then checks each resource. The golden signals bring a measure of impending constraint into the same service view as user experience. Define the signals for the workload Guide actually handles.

| Signal | What Guide measures | What a change can tell you |
| --- | --- | --- |
| Latency | Time to first useful content and to terminal completion, with outcomes kept visible | The wait before an answer and the wait to finish can grow independently |
| Traffic | Eligible arrivals per second and model call starts per second | Demand from employees can stay steady while internal work grows |
| Errors | Failed terminal attempts as a share of eligible attempts in a settled cohort | A stream that begins successfully may still fail delivery |
| Saturation | Age of requests awaiting a model slot and occupancy against the shared limit | The queue can grow before people reach their deadlines |

A **settled cohort** is a group of arrivals for which all outcomes have been resolved by the time we analyze it. Give each latency panel an explicit population. A timing chart for successful completions excludes failed attempts by definition. Put failure timing alongside it. Otherwise a flood of fast refusals can look like an improvement.

## 6.5.6.2 Read the order in which the values change

These are three hypothetical two-minute arrival cohorts. The queue figures are representative observations taken during the corresponding windows, and final outcomes are reconciled afterward.

| Evidence | Normal | Pressure building | Failures visible |
| --- | ---: | ---: | ---: |
| Eligible arrivals | 1,200 | 1,200 | 1,200 |
| Model calls started in each window | 1,320 | 1,680 | 1,720 |
| Age of oldest queued attempt | 0.1 s | 0.8 s | 1.9 s |
| Successful terminal responses in 8 s or less | 1,158 | 1,155 | 1,000 |
| Successful terminal responses after 8 s | 41 | 44 | 140 |
| Failures | 1 | 1 | 60 |

Demand at the edge stays at ten arrivals per second. During the middle window, Guide starts more calls for a similar arrival load. The oldest waiter has already been waiting eight times as long as during the first window, while the failure count remains one. That is a reason to inspect retries, call mix, and slot hold times. It does not establish which one changed. When failures finally rise, the timely success fraction is down to `1,000 / 1,200`, about 83.3%. The chronological evidence suggests looking first at why the model path was accumulating work.

## 6.5.6.3 Decide what should trigger a response

**Black-box monitoring** measures what an outside caller sees. Guide can periodically ask a known question through the same ingress, read the stream to its final event, and time both milestones. The probe checks one path and can also reveal a collection gap if the service's own counters go quiet. **White-box monitoring** inspects internals, such as the oldest queued attempt and the number of occupied model slots. Break representative user outcomes down by a small set of operationally meaningful dimensions, such as region, so a widespread failure on a small route stays visible.

Give the on-call team separate actions for pressure and user harm. Rising queue age and sustained occupancy prompt an inspection of the model path. An urgent notification should indicate a user symptom or an imminent problem with a specific action. A capacity threshold is more meaningful if on-call can explain what it predicts and has time to act. The four signals cover operational behavior. To discover that timely complete answers cite the wrong access policy, use the content evaluation in [6.4](README.md#topic-6-4).

## 6.5.6.4 Try it when the symptom moves downstream

Guide's first useful content still arrives in one second, eligible arrivals and slot waits are normal, and the final event starts arriving late. Where should the responder look first?

The delay develops after the first content but before completion. Inspect provider progress after its first output and the downstream delivery path, using a full-stream client probe and representative traces. If model output is timely but the edge sees gaps in writes, check stream buffering and flush behavior as in [6.2.5](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5). A trace can answer that question if the slow executions were retained. [6.5.7](QA-6.5.7-tracing-and-sampling.md#topic-6-5-7) examines how that decision is made.

## Sources

- [Google SRE, Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden-signals) describes the four signals and why failed and successful latency need separate visibility.
- [Google SRE, Black-Box Versus White-Box](https://sre.google/sre-book/monitoring-distributed-systems/#black-box-versus-white-box-q8sJuw) explains how external symptoms and internal evidence support different monitoring decisions.
- [Prometheus Instrumentation](https://prometheus.io/docs/practices/instrumentation/#online-serving-systems) discusses request, latency, and error measurements on both sides of a service boundary.

Verified on: 2026-12-28
