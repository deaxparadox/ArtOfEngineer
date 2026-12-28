<a id="topic-6-10-1"></a>
# 6.10.1 Model-provider outage

Contractors at Acme can still open Guide and search the access handbook. When they ask who approves Saturday access, the page waits and eventually shows an error. The application is accepting requests and the lookup still finds the shift-supervisor rule in `W9`. The next step, asking a model to turn that evidence into an answer, is where the requests stop making progress.

Use the [6.8.3 exercise environment](QA-6.8.3-break-things-in-the-exercise-environment.md#topic-6-8-3) as the setting for this and the following drills. Each starts with its own known-good fixture. Here the injected fault belongs to the model dependency, so lookup stays healthy. Rehearse on a local stub, using no live provider, production traffic, or user data.

## 6.10.1.1 Locate the first failed boundary

Take one affected read-only request and follow its trace. Look for the last completed step, the duration of the model call, its error category, and the remaining request time when it began. Compare it with a healthy request to the same route and a request using a different model deployment or service path. Compare provider errors by model, region, and account where those distinctions are available. A cross-request rise in upstream errors supports a dependency incident. One tenant's authentication failures amid successful calls elsewhere point toward project configuration. A provider status notice can help corroborate a diagnosis when its affected service and time match the traces.

A **timeout** is the limit on how long Guide waits for an operation. A timed-out caller may have stopped waiting while the dependency is still working. Record timeouts distinctly from known upstream responses. An upstream HTTP 503 means the service reports temporary unavailability. An HTTP 429 signals a rate limit, although a provider can also use it for exhausted quota. Consult the error details before sending more work. Configuration and quota failures can persist until the account or application configuration changes. Only retry transient failures where the operation and budget permit it.

For this drill, the initial response to the user has yet to start. Guide can still return an explicit HTTP 503 for a temporary failure of the read-only answer path. A generic statement like “No approval rule exists” would falsely attribute the outage to the policy. Log the typed dependency error and keep the eligible attempt visible in the service objectives from [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9).

## 6.10.1.2 Spend the remaining time once

Guide aims to finish eligible questions within eight seconds under its timely-success objective. For this drill, it also sets the individual read-only request deadline at eight seconds. The per-call timer should fit inside the time available to that request, allowing time for any approved fallback and for writing the terminal response. In the local fixture, 2,450 milliseconds remain after lookup. Set aside 150 milliseconds for the reply and cap the primary call at 700. If it times out, 1,600 milliseconds remain for an alternate call. If the same incident hits a request with only 1,300 milliseconds left, the remainder after the reserve and primary attempt is 450. The fallback needs at least 650 milliseconds to justify admitting it in this exercise. Guide should stop while it can still send a clear failure.

An alternate route is useful only where it has separate available capacity, fits the caller's data-handling rules, and has been evaluated on the relevant task. Run it on the same authorized policy evidence and keep its traffic bounded. A route that calls the same failing deployment can double the work with no added capacity. An approved canonical extract can serve a limited read-only response when its source is current and the caller can read it. Draft creation has a different contract. Once a write may have reached its owner, reconcile its state before trying again.

Here is the key fragment from the exercise. `min` chooses the smaller of the remaining model work budget and the primary timeout cap. `waited_ms` records the actual simulated time spent, so a fast failure consumes less than a timeout.

```python
result, waited_ms = primary.call(min(work_ms, PRIMARY_CAP_MS))
```

Once Guide classifies the failure, subtract that wait from `work_ms`. Admission to fallback now depends on both authorization and time. Its own timeout uses `left_ms` and preserves the response reserve. At the exact 650-millisecond threshold the fallback can run. At 649 it is skipped. The threshold is an admission rule, and the actual attempt can still fail.

## 6.10.1.3 Rehearse short and long failures

Run `python code/6.10.1/provider_outage.py` with Python 3.13. Each `Provider` has a scripted outcome and service duration. `call` returns the planned outcome if it fits the allotted time and simulates a timeout otherwise. The result tuple contains the application status, selected route or failure reason, and simulated dependency wait. The clock and providers are local fixtures. The send reserve is modeled budget, and the script does not measure network latency or cancellation. [provider_outage.py](code/6.10.1/provider_outage.py)

```python file=provider_outage.py
"""Rehearse Guide's read-only pre-stream outage policy with simulated clocks."""

from dataclasses import dataclass


SEND_RESERVE_MS = 150
PRIMARY_CAP_MS = 700
FALLBACK_MIN_MS = 650


@dataclass(frozen=True)
class Provider:
    result: str
    service_ms: int

    def call(self, timeout_ms):
        if self.service_ms > timeout_ms:
            return "timeout", timeout_ms
        return self.result, self.service_ms


def answer(remaining_ms, primary, fallback, *, fallback_allowed):
    work_ms = remaining_ms - SEND_RESERVE_MS
    if work_ms <= 0:
        return 503, "deadline", 0

    result, waited_ms = primary.call(min(work_ms, PRIMARY_CAP_MS))
    if result == "ok":
        return 200, "primary", waited_ms
    if result == "bad_config":
        return 500, "configuration", waited_ms

    left_ms = work_ms - waited_ms
    if not fallback_allowed or left_ms < FALLBACK_MIN_MS:
        return 503, "unavailable", waited_ms

    result, fallback_ms = fallback.call(left_ms)
    waited_ms += fallback_ms
    if result == "ok":
        return 200, "fallback", waited_ms
    if result == "bad_config":
        return 500, "configuration", waited_ms
    return 503, "unavailable", waited_ms


def main():
    healthy = Provider("ok", 420)
    slow = Provider("ok", 3_000)
    unavailable = Provider("unavailable", 80)
    fallback = Provider("ok", 600)
    bad_config = Provider("bad_config", 60)

    assert answer(2_450, healthy, fallback, fallback_allowed=True) == (200, "primary", 420)
    assert answer(2_450, unavailable, fallback, fallback_allowed=True) == (200, "fallback", 680)
    recovered = answer(2_450, slow, fallback, fallback_allowed=True)
    assert recovered == (200, "fallback", 1_300)
    short = answer(1_300, slow, fallback, fallback_allowed=True)
    assert short == (503, "unavailable", 700)
    assert answer(150, healthy, fallback, fallback_allowed=True) == (503, "deadline", 0)
    assert answer(2_450, unavailable, fallback, fallback_allowed=False) == (503, "unavailable", 80)
    assert answer(2_450, bad_config, fallback, fallback_allowed=True) == (500, "configuration", 60)
    assert answer(2_450, slow, slow, fallback_allowed=True) == (503, "unavailable", 2_300)
    print(f"Primary timeout with fallback: {recovered}")
    print(f"Primary timeout with insufficient budget: {short}")


if __name__ == "__main__":
    main()
```

The Python 3.13 run reports `(200, 'fallback', 1300)` when there is room for the approved fallback and `(503, 'unavailable', 700)` when the primary timeout leaves too little time. A quick upstream 503 uses 80 milliseconds, then the fallback uses 600. The checks also cover a configuration error, forbidden fallback, deadline exhaustion, and an alternate call that itself times out. Use a monotonic clock, which measures elapsed time without wall-clock adjustments, when implementing an actual request deadline. Confirm separately whether cancellation reaches the dependency and when it releases local capacity.

## 6.10.1.4 Try the recovery while the alternate is busy

The provider's status changes to operational. Guide is serving the fallback at its configured capacity, and some tenants are still seeing model timeouts. Do you send all traffic back immediately?

**Worked answer.** Send limited probes along the original route under normal deadlines and current authorization. Include a case that requires `W9` and verify a terminal, supported answer as well as the model response. Watch errors, latency, request volume, and fallback pressure by route as a small share of traffic returns. Increase the share only after those signals stay within the incident's recovery criteria. If an automatic **circuit breaker** has temporarily stopped normal calls after failures, use its controlled probe phase before reopening. Getting a response from the dependency is only the first test. Next, follow what happens when a response starts and then fails.

## Sources

- [Error codes](https://developers.openai.com/api/docs/guides/error-codes). OpenAI's first-party descriptions of provider errors, including authentication, rate limits, quota, and temporary overload.
- [RFC 9110 HTTP Semantics, section 15.6.4](https://www.rfc-editor.org/rfc/rfc9110.html#name-503-service-unavailable). Defines HTTP 503 and optional retry guidance.
- [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Marc Brooker, 2019. Explains timeouts, retry amplification, side effects, and circuit breakers.
- [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). The Google SRE book describes load shedding, graceful degradation, and careful recovery from overload.

Verified on: 2026-12-28
