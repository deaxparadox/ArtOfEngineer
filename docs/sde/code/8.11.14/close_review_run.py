from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    READY = "dispatch_ready"
    SUBMITTED = "submitted"
    RECONCILE = "reconcile"
    WORK_CREATED = "draft_created"
    CANCELLED = "cancelled_no_draft"
    FAILED = "failed_no_draft"
    HANDED_OFF = "handed_off_outcome_unknown"


TERMINAL = {Status.WORK_CREATED, Status.CANCELLED, Status.FAILED, Status.HANDED_OFF}
TRANSITIONS = {
    (Status.READY, "dispatch_claimed"): Status.SUBMITTED,
    (Status.READY, "cancel_requested"): Status.CANCELLED,
    (Status.SUBMITTED, "cancel_requested"): Status.RECONCILE,
    (Status.SUBMITTED, "reply_lost"): Status.RECONCILE,
    (Status.SUBMITTED, "receipt_verified"): Status.WORK_CREATED,
    (Status.RECONCILE, "cancel_requested"): Status.RECONCILE,
    (Status.RECONCILE, "receipt_verified"): Status.WORK_CREATED,
    (Status.RECONCILE, "absence_final"): Status.FAILED,
    (Status.RECONCILE, "operator_case_recorded"): Status.HANDED_OFF,
}


@dataclass(frozen=True)
class Run:
    status: Status
    intent: str = "intent-17"
    reference: str | None = None
    cancellation_requested: bool = False


def apply(run, signal, intent, reference=None):
    if intent != run.intent or run.status in TERMINAL:
        return run
    destination = TRANSITIONS.get((run.status, signal))
    if destination is None:
        raise ValueError("signal cannot advance this run")
    if destination in {Status.WORK_CREATED, Status.HANDED_OFF} and not reference:
        raise ValueError("closing record must name the receipt or operator case")
    cancelled = run.cancellation_requested or signal == "cancel_requested"
    if signal == "absence_final" and cancelled:
        destination = Status.CANCELLED
    return Run(destination, run.intent, reference, cancelled)


def main():
    ready = Run(Status.READY)
    stopped = apply(ready, "cancel_requested", "intent-17")
    assert stopped.status == Status.CANCELLED

    submitted = apply(ready, "dispatch_claimed", "intent-17")
    pending = apply(submitted, "reply_lost", "intent-17")
    assert pending.status not in TERMINAL
    assert apply(pending, "receipt_verified", "intent-18", "D-18") == pending
    created = apply(pending, "receipt_verified", "intent-17", "D-17")
    assert created == Run(Status.WORK_CREATED, reference="D-17")
    assert apply(created, "receipt_verified", "intent-17", "D-17") == created

    absent = apply(pending, "absence_final", "intent-17")
    handoff = apply(pending, "operator_case_recorded", "intent-17", "case-19")
    assert absent.status == Status.FAILED
    assert handoff == Run(Status.HANDED_OFF, reference="case-19")
    requested = apply(pending, "cancel_requested", "intent-17")
    assert apply(requested, "absence_final", "intent-17").status == Status.CANCELLED
    too_late = apply(requested, "receipt_verified", "intent-17", "D-17")
    assert too_late.status == Status.WORK_CREATED and too_late.cancellation_requested
    print("cancellation after dispatch retained with confirmed draft:", too_late.reference)
    print("timeout:", pending.status, "then:", created.status, created.reference)
    print("other branches:", stopped.status, absent.status, handoff.status)


if __name__ == "__main__":
    main()
