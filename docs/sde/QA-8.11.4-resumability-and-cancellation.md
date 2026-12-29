<a id="topic-8-11-4"></a>
# 8.11.4 Resumability and cancellation

A Guide worker holds a claim on `visit-17`, freezes, and misses its renewal. Another worker takes over. At the same moment the coordinator clicks Cancel. The old worker might wake up with the original approval and still have time to send it. The new worker needs a rule that makes the race resolve against durable state.

## 8.11.4.1 Give ownership an expiration and a generation

A **lease** gives a worker temporary ownership of a run. When it expires, the service can give the run to another worker. A **fencing token** is a monotonically increasing generation issued with each new claim. The older worker keeps token 1. The store records token 2 for the replacement. Any transition from the old worker must be conditional on its token still matching the stored one.

A dispatch claim is a transition from `ready` to `submitted`. Place it behind an atomic check of current phase and generation. If cancellation wins while the run is ready, it records `cancelled`; a later dispatch claim fails. If the dispatch claim wins, the action may already be in flight. A later cancellation records that the run needs **reconciliation**, meaning the service must check the actual downstream outcome before reporting it.

## 8.11.4.2 Follow the two orders

In the lab, `replace` returns a new frozen object with selected fields changed. Each function models one transaction against the latest record. The dispatch check compares both phase and worker generation.

```python
if run.phase != Phase.READY or worker_fence != run.fence:
    return run, False
return replace(run, phase=Phase.SUBMITTED), True
```

In a deployed store, this condition belongs in the same conditional write as the state change. For example, an update can require both `phase = 'ready'` and a matching generation and treat zero affected rows as a lost claim. If handing off to a dispatcher, persist its work record in that same transaction and give the receiver a stable operation identity. Checking a generation in Python and issuing a network request much later leaves the request outside the guard. A downstream fence or expected version can additionally reject stale writers where the downstream contract supports it.

Run [cancel_review_run.py](code/8.11.4/cancel_review_run.py) with Python 3.13. It checks ordered cases with in-memory state and represents the lease expiry as a fixture input. No network work is launched.

```python file=cancel_review_run.py
from dataclasses import dataclass, replace
from enum import StrEnum


class Phase(StrEnum):
    READY = "ready"
    SUBMITTED = "submitted"
    RECONCILE = "reconcile"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Run:
    phase: Phase = Phase.READY
    fence: int = 0
    intent: str = "intent-17"


def claim(run):
    if run.phase != Phase.READY:
        raise ValueError("run is not claimable")
    return replace(run, fence=run.fence + 1)


def begin_dispatch(run, worker_fence):
    if run.phase != Phase.READY or worker_fence != run.fence:
        return run, False
    return replace(run, phase=Phase.SUBMITTED), True


def request_cancel(run):
    if run.phase == Phase.READY:
        return replace(run, phase=Phase.CANCELLED, fence=run.fence + 1)
    if run.phase == Phase.SUBMITTED:
        return replace(run, phase=Phase.RECONCILE)
    return run


def main():
    first = claim(Run())
    second = claim(first)  # The fixture declares that the first lease expired.
    assert begin_dispatch(second, first.fence) == (second, False)

    cancelled = request_cancel(second)
    assert begin_dispatch(cancelled, second.fence) == (cancelled, False)
    assert request_cancel(cancelled) == cancelled

    submitted, won = begin_dispatch(second, second.fence)
    assert won
    assert begin_dispatch(submitted, second.fence) == (submitted, False)
    pending = request_cancel(submitted)
    assert pending.phase == Phase.RECONCILE and pending.intent == second.intent

    print("cancel before dispatch:", cancelled.phase)
    print("cancel after dispatch claim:", pending.phase)


if __name__ == "__main__":
    main()
```

The test showed `cancelled` when cancellation came first and `reconcile` after the dispatch claim. A browser disconnect may be a transport event while the run continues. Make “stop viewing” and “cancel this durable run” distinct operations. On notification, interrupt local tasks cooperatively, then account for any downstream work already submitted. A Python task handling a cancellation request cannot revoke a committed external write.

## 8.11.4.3 Try resuming from an old snapshot

Worker 1 sees `ready` in its local copy. The store contains `cancelled` at token 3. Worker 1 sends a phase update with token 1. Where is it rejected?

**Worked answer.** The authority that owns durable state rejects it against the current phase and token. A local check on worker 1's obsolete copy would pass. After resolving who may continue, Guide still needs to decide how much work that worker can start.

## Sources

- Temporal documents activity timeouts, heartbeats, and delivery of cancellation to running activities. [Detecting Activity failures](https://docs.temporal.io/encyclopedia/detecting-activity-failures)
- Python 3.13 documents task cancellation and cooperative delivery. [Coroutines and tasks](https://docs.python.org/3.13/library/asyncio-task.html#task-cancellation)
- Herlihy and Wing describe the observable semantics of concurrent operations taking effect atomically. [Linearizability](https://cs.brown.edu/people/mph/HerlihyW90/p463-herlihy.pdf)

Verified on: 2026-12-29
