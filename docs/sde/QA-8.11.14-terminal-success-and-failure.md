<a id="topic-8-11-14"></a>
# 8.11.14 Define terminal success and failure states

Guide’s model finishes composing the last response and says “Done.” The review service has yet to return a receipt. The worker has no more text to generate, but the coordinator is asking whether the draft exists. The workflow has to answer from evidence about the write.

## 8.11.14.1 Decide what closes the run

A **terminal state** closes this execution path. It should say what the application can establish about the agreed objective. For Guide the objective is a review draft, so success requires a verified receipt for the existing intent. It gives no authority for site entry. A timeout on a possibly submitted command is a nonterminal `reconcile` state. The service can determine whether a write committed or definitively never took effect. If an operator takes over, persist the handoff and show that the business outcome remains unknown.

| State in the fixture | What the caller can infer |
| --- | --- |
| `draft_created` | An authoritative draft receipt was recorded. |
| `cancelled_no_draft` | Cancellation prevented dispatch or absence was confirmed after it. |
| `failed_no_draft` | The operation ended unsuccessfully and the service confirms no draft. |
| `handed_off_outcome_unknown` | Automated execution is closed and an operator case owns investigation. |
| `reconcile` | The original outcome is still being resolved. |

A product may have additional terminal outcomes such as declined or draft withdrawn. Keep the status aligned with what the caller can observe and retain the corresponding evidence. A late confirmation belongs in the owning reconciliation or operator case, with its relationship to the closed run recorded.

## 8.11.14.2 Close only with the right confirmation

The runnable [close_review_run.py](code/8.11.14/close_review_run.py) uses Python 3.13. It models authenticated service observations as fixture transitions. The function checks that a signal refers to the same intent. A verified receipt for `intent-18` cannot close `intent-17`. After a lost reply, the matching receipt `D-17` changes `reconcile` to `draft_created`. Recording a handoff requires a durable case reference.

```python
if destination in {Status.WORK_CREATED, Status.HANDED_OFF} and not reference:
    raise ValueError("closing record must name the receipt or operator case")
```

A cancellation before dispatch closes with no draft. After possible dispatch, the code records that cancellation was requested and continues reconciling. A verified draft still closes with a confirmed creation and preserves the cancellation request so follow-up can address it. A real store commits the state and evidence reference together, conditional on the expected run revision. Repeated confirmations then settle to the same stored result.

```python file=close_review_run.py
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
```

## 8.11.14.3 Try a shorter service deadline

Guide’s deadline passes while the draft service handles the command. What should its status response say?

**Worked answer.** Report the wait limit and that the outcome is being verified. End synchronous waiting while the durable reconciliation job still owns the unknown. Show a receipt only when the service confirms it. If a manual handoff becomes necessary, record the case before closing the automated path. These observable outcomes also give both a fixed workflow and an agent something concrete to be judged on.

## Sources

- Temporal distinguishes open executions and closed outcomes such as completed, cancelled, failed, and timed out. [Workflow Execution overview](https://docs.temporal.io/workflow-execution)
- Microsoft covers escalation when automated compensation or recovery cannot determine a safe resolution. [Compensating Transaction pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction)

Verified on: 2026-12-29
