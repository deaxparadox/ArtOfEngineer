<a id="topic-6-2-5"></a>
# 6.2.5 Flat error rate despite the symptom

Employees tell support that Guide answers begin normally and then stop mid-sentence. The dashboard shows exactly the same server-error rate as before. Someone suggests closing the incident because the errors are flat. Before agreeing, ask which event the chart calls an error and which event the employee expected to see.

This hypothetical variant follows Guide's streaming question route. A **stream** sends pieces of a response as they become available. Guide's application protocol includes a final `complete` event for a finished answer or a valid, reasoned insufficient-evidence response. The browser expects that event before it treats the question as successful. The initial HTTP response status and the final application outcome can be recorded at different times.

## 6.2.5.1 Read the counter as a question about a boundary

The dashboard counts HTTP statuses in the 500–599 range, called **5xx** responses, from the edge proxy. The proxy sits between the browser and Guide. It records the status that went to the browser. HTTP 200 means OK at the HTTP status boundary. In a streaming response, those headers can already have been sent before the body is complete. A connection can close with that status still in the access record. In a protocol such as HTTP/1.1, framing such as the final chunk or a declared content length can also let a client detect a truncated body. Guide's application event is an additional criterion. Even a stream whose HTTP framing closes cleanly can have failed to supply Guide's required final event.

Ask for the eligible attempts, the window, and whether the rate's numerator is HTTP status, application failure, or a count of exceptions. The two settled windows in this exercise each have 1,000 eligible arrivals. All receive response headers, so the denominator for the HTTP statistic happens to match the eligible-attempt denominator. One in each window receives HTTP 503, which means the service is temporarily unavailable. The other 999 start with HTTP 200.

| Evidence | Baseline | During the incident |
| --- | ---: | ---: |
| HTTP 5xx responses | 1 | 1 |
| Successful terminal responses | 999 | 949 |
| Successful terminal responses within 8 s | 999 | 941 |
| HTTP 200 streams interrupted before completion | 0 | 50 |
| HTTP 503 rejections | 1 | 1 |

The 5xx rate remains 0.1%. The actual successful completion rate falls from 99.9% to 94.9%, and the timely success rate falls to 94.1%, both measured over the incident window. Of the 949 successful attempts, eight finish late. Keep each of those outcomes visible. A successful-only latency percentile cannot explain the 50 interrupted attempts. [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) shows how to keep those attempts in the user-facing denominator while calculating successful-only timings separately.

## 6.2.5.2 Find where the answer stopped

Pick a recently affected attempt whose identifier appears in the browser, proxy, and application records. Ask whether the browser received the final application event and, if it did not, whether the application emitted it and the proxy forwarded it. Inspect stage or byte-progress timings at the first boundary that failed. Repeat with unaffected requests from the same route and compare client version, proxy configuration, and question type. This is a [rule-out check](QA-6.1.2-rule-out-questions.md#topic-6-1-2) because its possible answers send you to different owners.

| Observed boundary | Next check |
| --- | --- |
| Browser receives the final event but displays a partial answer | Check event parsing, client state, and rendering. |
| Application keeps producing output but the affected connection closes | Check application flush timings and proxy close reason. |
| Application stops getting provider output before local closure | Check the upstream model stream and what the deadline or cancellation did. |
| Browser receives a complete but misleading answer | Examine the cited sources and the model output against the question. This is a quality symptom. |

Here the application writes its first answer content at one second. Provider output continues to arrive at the application, but a new output-buffering policy holds subsequent pieces before writing them to the proxy. The proxy records no upstream response bytes for four seconds after the first content and closes the affected streams at about five seconds after arrival. The browser reports interruption with the earlier 200 status still recorded. A proxy timeout that limits the interval between successive reads behaves differently from an overall request deadline. NGINX's `proxy_read_timeout` is a documented example of that distinction.

Check which setting changed and reproduce with the same output-arrival pattern. In the supplied evidence, restoring the earlier flush behavior lets the same test stream deliver its pieces and its final event through the same proxy. A scoped return to that behavior addresses the observed wait without increasing the endpoint's deadline. Verify with a real client probe and the full affected cohort's counts after the change. Look for fewer interruptions, recovery in timely completion, stable request volume, and normal resource use. Continue to watch HTTP statuses for pre-stream failures. Pair that chart with terminal outcomes and the elapsed times to first content and full completion. The first-content timing can stay healthy throughout this incident.

## 6.2.5.3 Reconcile the two event sources in code

The fixture gives you a status record and a terminal record keyed by attempt ID. Use the status map as the cohort ledger only because every eligible arrival in this fixture emitted headers. In production, build the cohort at eligible arrival and join those statuses to it. Otherwise an attempt that ends before headers can disappear. Count one terminal outcome per attempt, using a reconciled record when multiple observers report the same conclusion. Keep the observation boundary consistent, and keep identifiers in records or traces used for investigation.

This partial fragment walks the fixture's cohort. A missing terminal record belongs in its own bucket. The `get` call returns `None` for an absent key, and `continue` moves to the next attempt without incrementing any known outcome. `Counter` is a mapping of tally names to counts, with zero for a name it has not counted yet.

```python
for attempt_id in status_by_attempt:
    terminal = terminal_by_attempt.get(attempt_id)
    if terminal is None:
        outcomes["unknown"] += 1
        continue
    outcomes[terminal.kind] += 1
    if terminal.kind == "complete" and terminal.elapsed_ms <= TARGET_MS:
        on_time += 1
```

Follow attempts 941 and 949 in the incident fixture. Both start with HTTP 200. Attempt 941 completes at 9,000 milliseconds, so it adds to `complete` and skips `on_time`. Attempt 949 is interrupted at 5,000 milliseconds, so it adds to `interrupted`. Its short elapsed time cannot turn it into a timely success. Request 999 responds with 503 and contributes to both the HTTP 5xx counter and the application rejection count. The same attempt ID ties each pair of observations together.

From `docs/sde`, run `python code/6.2.5/reconcile_stream_outcomes.py` with Python 3.13. The assertions reproduce both windows and a third case with missing terminal records. The fixture processes synthetic status and outcome records. It does not open an HTTP connection, exercise a proxy, or estimate the reported rates for a deployed service. [reconcile_stream_outcomes.py](code/6.2.5/reconcile_stream_outcomes.py)

```python file=reconcile_stream_outcomes.py
"""Compare Guide's synthetic HTTP statuses and client-visible outcomes."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

TARGET_MS = 8_000


@dataclass(frozen=True)
class Terminal:
    kind: Literal["complete", "interrupted", "rejected"]
    elapsed_ms: int


@dataclass(frozen=True)
class Counts:
    attempts: int
    header_5xx: int
    complete: int
    on_time: int
    interrupted: int
    rejected: int
    unknown: int


def summarize(status_by_attempt: dict[int, int], terminal_by_attempt: dict[int, Terminal]) -> Counts:
    if terminal_by_attempt.keys() - status_by_attempt.keys():
        raise ValueError("terminal record outside the selected arrival cohort")

    outcomes: Counter[str] = Counter()
    on_time = 0
    for attempt_id in status_by_attempt:
        terminal = terminal_by_attempt.get(attempt_id)
        if terminal is None:
            outcomes["unknown"] += 1
            continue
        outcomes[terminal.kind] += 1
        if terminal.kind == "complete" and terminal.elapsed_ms <= TARGET_MS:
            on_time += 1

    return Counts(
        attempts=len(status_by_attempt),
        header_5xx=sum(500 <= status < 600 for status in status_by_attempt.values()),
        complete=outcomes["complete"],
        on_time=on_time,
        interrupted=outcomes["interrupted"],
        rejected=outcomes["rejected"],
        unknown=outcomes["unknown"],
    )


def main() -> None:
    statuses = {attempt_id: 200 for attempt_id in range(999)}
    statuses[999] = 503
    baseline = {attempt_id: Terminal("complete", 2_000) for attempt_id in range(999)}
    baseline[999] = Terminal("rejected", 100)

    incident = baseline.copy()
    for attempt_id in range(941, 949):
        incident[attempt_id] = Terminal("complete", 9_000)
    for attempt_id in range(949, 999):
        incident[attempt_id] = Terminal("interrupted", 5_000)

    missing_events = {key: event for key, event in incident.items() if event.kind != "interrupted"}
    expected = {
        "Baseline": (baseline, Counts(1000, 1, 999, 999, 0, 1, 0)),
        "Incident": (incident, Counts(1000, 1, 949, 941, 50, 1, 0)),
        "Missing events": (missing_events, Counts(1000, 1, 949, 941, 0, 1, 50)),
    }
    for label, (events, expected_counts) in expected.items():
        counts = summarize(statuses, events)
        assert counts == expected_counts
        print(
            f"{label}: HTTP 5xx {counts.header_5xx}/{counts.attempts}, "
            f"complete {counts.complete}, on time {counts.on_time}, "
            f"interrupted {counts.interrupted}, unknown {counts.unknown}"
        )


if __name__ == "__main__":
    main()
```

## 6.2.5.4 Try it when terminal events are missing

Keep the same header records, but suppose you cannot find any of the 50 interrupted outcomes. A telemetry collector had a gap. You still have the 949 confirmed successful terminals and the one confirmed 503 rejection. What can you report from the records, and what would distinguish missing telemetry from missing answers?

**Worked answer.** Report one 5xx in 1,000, 949 confirmed successes, and 50 unknown terminal outcomes. The records bound the actual success rate between 94.9% and 99.9%. The upper bound assumes every unknown attempt succeeded. The lower bound assumes none succeeded. Dividing by the 950 attempts with known outcomes would silently condition your result on which records survived. Check the client completion signals and proxy termination reasons for those attempt IDs, and use an end-to-end probe to test current behavior. Keep the incident open if user reports and independent evidence still indicate harm or if your recovery evidence is inadequate.

Choose a measure that can observe the thing the user says broke. A flat chart tells you how to narrow the investigation once you know exactly what its numerator counts.

## Sources

- IETF, RFC 9110 (2022), section 15.3.1. Semantics of HTTP 200 and its response content. [HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.1)
- IETF, RFC 9112 (2022), section 8. How HTTP/1.1 clients recognize incomplete responses. [HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html#section-8)
- NGINX reference. The read-timeout setting applies between successive reads from the upstream response. [ngx_http_proxy_module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_read_timeout)
- Google, *Site Reliability Engineering*, Chapter 6 (2016). User-visible errors that require evidence beyond HTTP status and server-side monitoring. [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)

Verified on: 2026-12-28
