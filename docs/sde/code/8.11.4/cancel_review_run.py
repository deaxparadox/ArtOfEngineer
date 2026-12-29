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
