<a id="topic-8-12-11"></a>
# 8.12.11 Provider abstraction and request deadlines

Guide has 900 ms to return a route. Tokenization and evidence preparation already took 100 ms. A primary provider fails partway through its attempt. If the fallback gets a fresh 900 ms allowance, Guide’s abstract interface has lost the caller’s end-to-end constraint.

## 8.12.11.1 Put common semantics in the interface

A **provider adapter** translates an application request to one backend’s API and converts its response into a stable local type. For Guide the application supplies the route contract, bounded input, and remaining allowance. An adapter can return a typed route, an incomplete result, a refusal, or a failure classified by its cause. Preserve model revision and provider request ID for the trace when available. Keep authorization and the handling of any resulting draft operation in the application.

Adapter capabilities still differ. A backend may limit input and output separately, accept a schema subset, or allow only part of a stream to be cancelled. Declare those capabilities and select a compatible route. Include queue time and retries in the application deadline. A transport timeout might bound only one network phase, so the caller should still bound the overall attempt with a monotonic clock. Request cancellation stops local waiting and asks the provider to release work where supported. Verify what the backend does with requests already in flight.

## 8.12.11.2 Spend from the same remaining allowance

The fixture begins at 100 ms. The primary takes 400 ms and returns a transient error. At 500 ms the worker has 400 ms left to the original deadline. After holding back a 100 ms response margin, the alternate can have 300 ms. It completes after 180 ms, at 680 ms overall. A second case has an 800 ms deadline and a primary attempt that takes its full 500 ms cap. At 600 ms only 100 ms remain for another attempt after reserving the response margin. The 150 ms minimum prevents Guide from starting it.

```python
available = deadline_ms - clock.now_ms - response_margin_ms
if available < min_attempt_ms:
    break
return provider.route(clock, min(available, cap_ms))
```

Run [share_request_deadline.py](code/8.12.11/share_request_deadline.py) with Python 3.13. The fixture advances a supplied clock and models a provider that cooperates with the timeout. The routing operation is read-only. A downstream write timeout would need the reconciliation rules from [8.11.9](QA-8.11.9-compensation-and-reconciliation.md#topic-8-11-9).

```python file=share_request_deadline.py
from dataclasses import dataclass


@dataclass
class Clock:
    now_ms: int = 0


class TemporaryProviderError(Exception):
    pass


@dataclass
class Provider:
    name: str
    duration_ms: int
    fail: bool = False
    calls: int = 0

    def route(self, clock, timeout_ms):
        self.calls += 1
        if self.duration_ms > timeout_ms:
            clock.now_ms += timeout_ms
            raise TimeoutError(f"{self.name} exceeded attempt timeout")
        clock.now_ms += self.duration_ms
        if self.fail:
            raise TemporaryProviderError(self.name)
        return "lookup_policy"


def request_route(clock, deadline_ms, providers, *, response_margin_ms, min_attempt_ms, cap_ms):
    for provider in providers:
        available = deadline_ms - clock.now_ms - response_margin_ms
        if available < min_attempt_ms:
            break
        try:
            return provider.route(clock, min(available, cap_ms))
        except (TemporaryProviderError, TimeoutError):
            continue
    return "unavailable"


def main():
    clock = Clock(100)  # Admission and preparation have already consumed 100 ms.
    primary, fallback = Provider("primary", 400, True), Provider("alternate", 180)
    result = request_route(clock, 900, [primary, fallback],
                           response_margin_ms=100, min_attempt_ms=150, cap_ms=500)
    assert result == "lookup_policy" and clock.now_ms == 680

    second_clock = Clock(100)
    slow, unused = Provider("slow", 900), Provider("alternate", 180)
    result = request_route(second_clock, 800, [slow, unused],
                           response_margin_ms=100, min_attempt_ms=150, cap_ms=500)
    assert result == "unavailable" and second_clock.now_ms == 600 and unused.calls == 0
    print("alternate completed at", clock.now_ms, "ms")
    print("insufficient remaining time; alternate starts:", unused.calls)


if __name__ == "__main__":
    main()
```

For a distributed deadline, send a remaining timeout or use a protocol that propagates and adjusts deadlines. A monotonic timestamp is process-local. Use that clock for elapsed work and avoid passing its absolute reading to another host. If an SDK retries internally, account for those attempts under the same policy or disable overlapping retry loops.

## 8.12.11.3 Try a slow queue

The request sits in a queue for 350 ms before the adapter sees it. Which clock should determine the adapter’s remaining timeout?

**Worked answer.** Calculate remaining time against the deadline set at admission, after the queue delay. If that leaves too little time to produce a useful result, avoid sending the request simply because the adapter just started. Rate-limit responses create another delay that must also fit the same budget.

## Sources

- gRPC describes deadlines, propagation, and server-side cancellation. [Deadlines](https://grpc.io/docs/guides/deadlines/)
- AWS describes transport timeout pitfalls and how retry layers compound work. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- Python 3.13 documents the local monotonic clock used to measure elapsed time. [time.monotonic](https://docs.python.org/3.13/library/time.html#time.monotonic)

Verified on: 2026-12-29
