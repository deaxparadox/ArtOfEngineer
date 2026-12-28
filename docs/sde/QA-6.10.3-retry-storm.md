<a id="topic-6-10-3"></a>
# 6.10.3 Retry storm

Guide still receives ten Saturday questions in the test burst, but the provider now sees many more than ten calls. The browser resends a failed request once. The gateway tries a failed backend call up to three times. The model client also makes up to two attempts. Each team thought it had added a modest safety net. During an outage the layers exercise their full limits together, precisely when the provider can do the least work.

## 6.10.3.1 Count originals and starts separately

A **retry storm** is an overload that repeated attempts help sustain. The first failure creates retries. Those retries compete with new work, raising wait times, which can create another wave of timeouts. Before changing limits, count distinct original workflows, calls started at the failing dependency, each start's reason, and completion status. Group the records by the same workflow cohort or align time windows with enough margin for later attempts. Near an incident boundary, a retry in the current minute can belong to an original in the previous minute.

In the drill, ten originals can cause up to twelve starts each if every layer uses its full allowance. For one browser attempt, the gateway can invoke the backend three times, each with two model calls. The outer retry doubles six into twelve. The upper bound across the ten originals is 120 starts. The counts are **total attempts**, including the first call at each layer. Calling two total attempts “two retries” would imply three starts and give a different bound. In production, early successes, call deadlines, and a route that fails before reaching the model reduce this ceiling. Reconcile it with the trace rather than assuming it was reached.

Check dependency concurrency and latency against the provider starts per original. If arrivals are flat, starts per original climb, and queue wait rises, retries are a plausible amplifier. The initial trigger could still be a provider, network, or capacity problem. Compare read-only requests without retries, and inspect the configured retry points in the application, SDK, proxy, and client. Look for canceled or timed-out work that still occupies capacity even after an attempt leaves the user's view.

## 6.10.3.2 Put retries under one admission decision

Choose one layer that knows the deadline and can distinguish a retryable failure from permanent rejection. In this exercise it is the application. It sees the original intent and can keep a single attempt count. Allow brief retries for eligible read-only calls within that deadline and provider retry guidance. Respect a `Retry-After` minimum wait when supplied for the applicable response. Skip the retry if that wait would leave too little time. If a draft write is ambiguous, reconcile the original operation with the writer before repeating. An **idempotent** retry has the same intended effect as carrying out the operation once. For a create call that could make a second draft, Guide's writer can enforce this with a durable operation ID and a stored outcome. [5.5.7](QA-5.5.7-payments-wallet-and-fund-transfer.md#topic-5-5-7) shows why storage participates in that guarantee.

**Backoff** delays later attempts, often by increasing the available wait window with each retry up to a cap. If ten callers all fail together and each waits exactly 100 milliseconds, all ten start again together. **Jitter** spreads those starts by sampling a different wait inside the window. Randomizing the wait changes when the attempts arrive. A **retry budget** limits how many arrive. Guide's fixture allots four retry tokens in a single window, with the original calls outside that allotment. An actual per-process or shared token bucket, a replenishing supply of permits, should enforce an aggregate downstream limit across instances and separately bound concurrent work.

This fragment runs the admission check in the order the delayed attempts would become ready. The clock starts at the common initial failure, and both the deadline and delays are relative to that point. The loop stops at the first candidate that cannot fit because every later one has an equal or larger delay. The `attempt_ms` allowance is reserved for the retry and its completion path in this fixture.

```python
for delay_ms in sorted(delays_ms):
    if delay_ms + attempt_ms > deadline_ms:
        break
    if tokens == 0:
        break
    admitted.append(delay_ms)
    tokens -= 1
```

With a deadline 105 milliseconds after failure and 25 milliseconds reserved for the attempt, a start at 80 is still eligible and a start at 81 is too late. If both fit and the last token was spent at 80, the second still cannot run. Keeping these limits distinct gives operators a way to tell whether they need more time for the individual operation or less aggregate pressure on the provider.

## 6.10.3.3 Compare schedules in an isolated drill

Run `python code/6.10.3/retry_storm.py` with Python 3.13. `prod` multiplies the configured layer limits. `Random(42)` fixes the fixture's random sequence, and `randrange(100)` picks an integer delay from 0 through 99 milliseconds. `Counter` groups planned starts by `delay_ms // width_ms`, the integer index of each 25-millisecond time bucket. The fixture has one retry round and all ten original failures at the same time. It simulates starts without sending traffic or inferring the throughput of a real provider. [retry_storm.py](code/6.10.3/retry_storm.py)

```python file=retry_storm.py
"""Count nested attempts and rehearse a bounded retry schedule locally."""

from collections import Counter
from math import prod
from random import Random


def admit_retries(delays_ms, *, tokens, deadline_ms, attempt_ms):
    admitted = []
    for delay_ms in sorted(delays_ms):
        if delay_ms + attempt_ms > deadline_ms:
            break
        if tokens == 0:
            break
        admitted.append(delay_ms)
        tokens -= 1
    return admitted


def peak_starts(delays_ms, width_ms=25):
    buckets = Counter(delay_ms // width_ms for delay_ms in delays_ms)
    return max(buckets.values(), default=0)


def main():
    originals = 10
    nested = originals * prod((2, 3, 2))
    fixed = [100] * originals
    rng = Random(42)
    jittered = [rng.randrange(100) for _ in range(originals)]
    admitted = admit_retries(jittered, tokens=4, deadline_ms=105, attempt_ms=25)

    assert nested == 120
    assert len(fixed) == len(jittered) == 10
    assert peak_starts(fixed) == 10
    assert peak_starts(jittered) == 4
    assert admitted == [3, 13, 14, 17]
    assert admit_retries([80, 81], tokens=4, deadline_ms=105, attempt_ms=25) == [80]
    assert admit_retries([0], tokens=0, deadline_ms=105, attempt_ms=25) == []
    print(f"Nested ceiling: {nested} starts for {originals} originals")
    print(f"Peak starts per 25 ms: fixed={peak_starts(fixed)}, "
          f"jitter={peak_starts(jittered)}")
    print(f"Budgeted schedule: {admitted} ms, {originals + len(admitted)} starts total")


if __name__ == "__main__":
    main()
```

The Python 3.13.11 run put ten fixed-delay starts in one bucket. Jitter put at most four into any one bucket but still scheduled ten retries. The separate budgeted policy admitted four starts at 3, 13, 14, and 17 milliseconds, making fourteen total original and retry starts. In this seed, all four admitted retries still sit in the first bucket. If the dependency needs a stricter per-interval limit, enforce it at admission. Jitter alone provides no hard bound on bunching or volume.

## 6.10.3.4 Try it when model errors drop but queues are full

You cap retries and provider errors decline. The earliest new requests are still waiting. What would you measure before reopening retry capacity?

**Worked answer.** Verify that provider starts per original stayed down on compared traffic and that new requests complete inside their deadlines. Check outstanding work, queue age, and retries delayed by the old policy. A dependency may recover before the earlier backlog clears. Keep the budget until the backlog can shrink without a renewed increase in errors. If work was persisted, separate useful pending jobs from expired or duplicate attempts using the operation ledger. The next drill follows the age of that remaining work.

## Sources

- [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Marc Brooker, 2019. Covers nested retry multiplication, idempotency, capped backoff, and local retry throttling.
- [Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/). The AWS Architecture Blog compares synchronized retry schedules with randomized waits.
- [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). Google SRE explains how retries magnify overload and how process-wide retry budgets can contain it.
- [RFC 6585, section 4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4). Defines HTTP 429 and its optional `Retry-After` header.

Verified on: 2026-12-28
