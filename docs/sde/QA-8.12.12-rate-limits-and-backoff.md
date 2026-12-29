<a id="topic-8-12-12"></a>
# 8.12.12 Rate limits and backoff

Ten Guide workers send model requests just after Site A’s shift change. The provider rejects some with HTTP 429, meaning the client sent too many requests under an applicable rate policy. If all ten workers immediately try again, the load spike repeats before capacity recovers.

## 8.12.12.1 Admit against the resource the provider counts

A **rate limit** constrains usage over an interval. A model service can limit requests and tokens separately. Twenty short classifications can exhaust a request limit while leaving most of the token quota available. One long policy packet and large output allowance can use more of the token quota than many short classifications. Check the provider’s scope, window, and method of estimating tokens, then reserve capacity before dispatch. Coordinate workers that share a quota and decide how tenant queues should divide it. Track actual usage where reported.

A 429 can include a `Retry-After` header. Standard HTTP supports a delay in whole seconds or an HTTP date. A provider may document additional headers, units, or a specific account quota response. Interpret a retryable throttle differently from a permanent billing or quota denial. Check the error body and documented behavior before deciding whether waiting can help. Provider APIs may count unsuccessful attempts toward limits.

## 8.12.12.2 Wait with a bound and preserve the deadline

**Backoff** increases the possible delay between attempts. **Jitter** adds randomness so clients starting together need not keep retrying together. The sample starts at a 50 ms ceiling, doubles it with the retry index within the caller’s bounded retry count, and caps it at 400 ms. Draw uniformly between zero and the ceiling. If a provider supplied a longer minimum wait, honor that wait. Reserve enough time for one more useful attempt. All lab values are normalized milliseconds, so the 200 ms example represents a normalized provider hint and does not assume a standard whole-second HTTP header sends fractions.

```python
ceiling_ms = min(400, 50 * 2 ** retry_index)
jitter_ms = rng.randint(0, ceiling_ms)
delay_ms = max(jitter_ms, retry_after_ms or 0)
if now_ms + delay_ms + reserve_ms > deadline_ms:
    return None
```

The runnable [plan_rate_limit_backoff.py](code/8.12.12/plan_rate_limit_backoff.py) uses Python 3.13 and a fixed random seed for the trace. The first plan waits 200 ms for the hint. The second waits 32 ms without a hint. At 700 ms, a new 200 ms wait plus 120 ms reservation would run past an 850 ms deadline, so no retry is scheduled. The planner calculates the delay. It neither sleeps nor calls a provider.

```python file=plan_rate_limit_backoff.py
from random import Random


def retry_delay(now_ms, deadline_ms, retry_index, retry_after_ms, rng, reserve_ms=120):
    ceiling_ms = min(400, 50 * 2 ** retry_index)
    jitter_ms = rng.randint(0, ceiling_ms)
    delay_ms = max(jitter_ms, retry_after_ms or 0)
    if now_ms + delay_ms + reserve_ms > deadline_ms:
        return None
    return delay_ms


def main():
    rng = Random(5)
    shared_quota = retry_delay(100, 850, 0, 200, rng)
    no_hint = retry_delay(300, 850, 1, None, rng)
    too_late = retry_delay(700, 850, 2, 200, rng)
    assert shared_quota == 200
    assert 0 <= no_hint <= 100
    assert too_late is None
    print(f"provider delay={shared_quota} ms; jittered delay={no_hint} ms")
    print("last retry:", too_late)


if __name__ == "__main__":
    main()
```

A shared retry floor can still wake many workers together. Use admission coordination or add appropriately bounded jitter above the floor when permitted by the deadline. Bound attempts and total retry load across SDK and application layers. Early rejection or a delayed job can preserve useful capacity for requests able to complete.

## 8.12.12.3 Try a cheap retry that creates expensive work

A request has time for one more model attempt. The previous model stream might already have caused the application to submit a draft. Can the retry start a new draft command if the model proposes one?

**Worked answer.** A model retry does not establish whether the earlier draft exists. Recover the stable intent and verify or reconcile the existing side effect before attempting an equivalent write. Retry budgeting protects provider capacity. Version and response compatibility determine whether the next reply can be accepted into the workflow.

## Sources

- RFC 6585 defines HTTP 429 and its optional retry hint. [Additional HTTP Status Codes, section 4](https://www.rfc-editor.org/rfc/rfc6585.html#section-4)
- RFC 9110 defines standard retry hint formats. [HTTP Semantics, Retry-After](https://datatracker.ietf.org/doc/html/rfc9110#section-10.2.3)
- AWS describes capped exponential backoff and jitter. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- OpenAI documents request and token limits and notes how unsuccessful calls can contribute. [Rate limits](https://developers.openai.com/api/docs/guides/rate-limits)

Verified on: 2026-12-29
