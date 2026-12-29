from dataclasses import dataclass
from enum import StrEnum
import json


class EventKind(StrEnum):
    PROPOSAL_READY = "proposal_ready"
    APPROVAL_ACCEPTED = "approval_accepted"
    RECEIPT_RECORDED = "receipt_recorded"


@dataclass(frozen=True)
class Event:
    sequence: int
    kind: EventKind
    private_detail: str | None = None


TRANSITIONS = {
    ("started", EventKind.PROPOSAL_READY): "waiting",
    ("waiting", EventKind.APPROVAL_ACCEPTED): "dispatch_ready",
    ("dispatch_ready", EventKind.RECEIPT_RECORDED): "succeeded",
}


def project_status(events):
    state = "started"
    for expected, event in enumerate(events, start=1):
        if expected != event.sequence:
            raise ValueError("history has a gap or a duplicate")
        next_state = TRANSITIONS.get((state, event.kind))
        if next_state is None:
            raise ValueError("event cannot advance this state")
        state = next_state
    return state


def trace_line(run_ref, event):
    return json.dumps({
        "run_ref": run_ref,
        "sequence": event.sequence,
        "event": event.kind.value,
        "workflow_version": 1,
    })


def main():
    proposal_text = "Contact private-reviewer@example.test about the draft."
    history = [
        Event(1, EventKind.PROPOSAL_READY, proposal_text),
        Event(2, EventKind.APPROVAL_ACCEPTED),
        Event(3, EventKind.RECEIPT_RECORDED),
    ]
    assert project_status(history[:2]) == "dispatch_ready"
    assert project_status(history) == "succeeded"
    for broken in ([history[0], history[2]], [history[0], history[0]], [Event(1, history[2].kind)]):
        try:
            project_status(broken)
        except ValueError:
            continue
        raise AssertionError("invalid history order was accepted")

    lines = [trace_line("run-17", event) for event in history]
    assert all("example.test" not in line and proposal_text not in line for line in lines)
    assert set(json.loads(lines[0])) == {"run_ref", "sequence", "event", "workflow_version"}
    print(lines[-1])
    print("replayed status:", project_status(history))


if __name__ == "__main__":
    main()
