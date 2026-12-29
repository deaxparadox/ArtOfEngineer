<a id="topic-8-3-11"></a>
# 8.3.11 Fallback

Guide has verified the Site A approval policy, but a subsequent dependency times out. The same symptom can occur while reading a badge or creating a review draft. The first leaves a fact unconfirmed. The second can leave a persisted draft whose acknowledgment was lost. “Try the other provider” might recover the read. Applying that response to the draft could create another draft for the same visit.

## 8.3.11.1 Recover the outcome you can still promise

A **fallback** is an alternate path after the primary path cannot meet the task's contract. A **retry** repeats an attempt under the same intended operation. **Failover** directs work to an alternate eligible instance or dependency. When primary and alternate read the same authoritative state with the same access and freshness requirements, failover can preserve the result the user asked for. A supported partial answer preserves part of that result and labels what remains unknown. When a write might have reached the service, **reconciliation** uses its retained effect identity to find what actually happened.

| What Guide knows | Recovery that preserves meaning |
| --- | --- |
| The badge read is unavailable | Try an eligible alternate within budget, or report that the badge is unverified |
| An authorized search finished without supporting evidence | Report the missing evidence or ask for the specific missing detail |
| The caller is denied | Return the authorized outward outcome and keep the refusal across routes |
| Draft dispatch may have succeeded | Resolve the authoritative draft status by the original intent |
| A session ended after a supported answer was prepared | Reconnect to retained status or render verified facts |

On a write timeout, look up the original intent at the appropriate authority or use the downstream's documented idempotent retry with unchanged meaning. A fresh write with a new identity decides nothing about the first one. Follow [5.4.4](QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md#topic-5-4-4) for the acceptance gap, and [6.10.1](QA-6.10.1-model-provider-outage.md#topic-6-10-1) for managing provider failure within a shared deadline.

## 8.3.11.2 Test whether the alternate fits

Guide has 120 ms left after a read failure. Its already qualified alternate is estimated to take 80 ms. A 25 ms reserve for assembling the final response leaves enough time to attempt the read. With 90 ms remaining, the attempt would consume the reserve. Guide can still state the confirmed Site A approver and explain that it could not check the badge. The example uses supplied durations to exercise admission. A real service measures latency, propagates a deadline, and caps alternate attempts before either service becomes overloaded.

```python
if (
    case.outcome == "read_unavailable"
    and case.alternate_eligible
    and case.alternate_ms + finish_ms <= case.remaining_ms
):
    return "alternate_read", None
```

Here `alternate_eligible` means the alternate meets access, freshness, and evidence requirements and is available under the current incident policy. A current badge cannot be sold as active based on an arbitrary old cache entry. A circuit breaker, introduced in [5.4.7](QA-5.4.7-circuit-breaker.md#topic-5-4-7), can temporarily stop admission to a failing route. A shared backend can make both routes fail together. Reserve alternate capacity and exercise failure paths under load before counting on them.

Run `python code/8.3.11/choose_fallback.py` with Python 3.13. It returns routing decisions and prepared partial facts. It simulates eligibility and remaining time and performs no remote reads, reconciliations, or writes. [choose_fallback.py](code/8.3.11/choose_fallback.py)

```python file=choose_fallback.py
"""Select recovery outcomes from prepared failure evidence."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    outcome: str
    remaining_ms: int
    alternate_eligible: bool
    alternate_ms: int
    confirmed_facts: tuple[str, ...] = ()
    effect_id: str | None = None


def recover(case, finish_ms=25):
    if case.outcome == "write_unknown":
        if case.effect_id is None:
            return "investigate_manually", None
        return "reconcile", case.effect_id
    if case.outcome == "denied":
        return "denied", None
    if (
        case.outcome == "read_unavailable"
        and case.alternate_eligible
        and case.alternate_ms + finish_ms <= case.remaining_ms
    ):
        return "alternate_read", None
    if case.confirmed_facts:
        return "supported_partial", case.confirmed_facts
    if case.outcome == "no_evidence":
        return "missing_evidence", None
    return "unavailable", None


def main():
    policy = ("W10: site access manager",)
    cases = (
        (Case("read_unavailable", 120, True, 80), ("alternate_read", None)),
        (
            Case("read_unavailable", 90, True, 80, policy),
            ("supported_partial", policy),
        ),
        (Case("read_unavailable", 120, False, 30), ("unavailable", None)),
        (
            Case("write_unknown", 120, True, 30, policy, "intent-17"),
            ("reconcile", "intent-17"),
        ),
        (Case("denied", 120, True, 30), ("denied", None)),
    )
    for case, expected in cases:
        result = recover(case)
        assert result == expected
        print(result)
    assert recover(Case("write_unknown", 0, False, 0)) == ("investigate_manually", None)
    assert recover(Case("no_evidence", 120, True, 80)) == ("missing_evidence", None)


if __name__ == "__main__":
    main()
```

The longer budget admitted the alternate read. The shorter budget returned the policy alone. An ineligible alternate left the case unavailable, and the uncertain write returned a reconciliation route with `intent-17` despite plenty of remaining time. The denied case stayed denied. In operation, record the original failure, eligible alternatives, budget at dispatch, and eventual task outcome. A fallback attempt being sent is a different result from the user receiving a verified answer.

## 8.3.11.3 Try it after the first alternate slows down

A provider outage sends many policy requests to the alternate. The alternate is near its limit, and a coordinator retries a draft after seeing a timeout. What should Guide do for the readers and for the coordinator?

**Worked answer.** Apply the shared concurrency and time caps to read failover, and return scoped, verified policy facts or a temporary unavailable outcome when alternates fill. Route the ambiguous draft to status reconciliation under the original intent. If state remains unknown, surface that uncertainty and retain the reference for investigation. Extra paths help only when they preserve the relevant evidence and authority. After a failure, explaining exactly what was confirmed can be the most useful work the workflow has left.

## Sources

- Discusses rarely exercised fallbacks, correlated failures, and load surprises. [AWS Builders’ Library, Avoiding fallback in distributed systems](https://aws.amazon.com/builders-library/avoiding-fallback-in-distributed-systems/)
- Describes timeout ambiguity, safe retries, and overload control. [AWS Builders’ Library, Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- Describes choosing separate models and deployment integrations under different capabilities. [OpenAI Agents SDK, Models](https://openai.github.io/openai-agents-python/models/)

Verified on: 2026-12-28
