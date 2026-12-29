<a id="topic-8-11-13"></a>
# 8.11.13 Trace and replay execution with sensitive-data handling

Support needs to explain why the `visit-17` run created a draft after the browser disconnected. The worker has recorded three business events. Copying the entire prompt, proposal, and service payload into logs would make the case easy to search and expose the reviewer’s contact details to everyone who can read those logs.

## 8.11.13.1 Trace the decisions and retain enough history

A **trace** groups observations about one execution through components. A **span** records one unit of work in that trace, such as a policy lookup or write attempt. Useful fields include an opaque run reference, stage, duration, attempt number, workflow version, and a controlled outcome code. Use a designated access-controlled event history for facts needed for recovery, such as the accepted proposal references and service receipts. Operational telemetry may be sampled or lost, and the recovery path needs an authoritative history.

For this run, event 1 marks proposal readiness, event 2 records accepted approval, and event 3 records a verified receipt. The status first becomes `waiting`, then `dispatch_ready`, then `succeeded`. Replaying the first two events can explain that Guide was permitted to start the write. It cannot establish that a draft was created until event 3.

## 8.11.13.2 Replay state in a side-effect-free path

The sample **projection** computes a view of state by applying events in order. A sequence number detects gaps, duplicates, and reordering for this small run. The state transition table rejects a receipt arriving before an accepted approval. There are no model or tool calls in the projection, so an engineer can examine it without causing a second write. Some workflow tooling also calls rerunning nodes after a checkpoint “replay.” In LangGraph, later nodes can execute again. Debugging a production write path through that facility requires isolated adapters or a guarded sandbox.

The fixture’s first event includes an example email address in private detail. The telemetry exporter constructs a fresh dictionary by selecting fields. That creates an explicit boundary between what this small history holds and what its trace emits.

```python
return json.dumps({
    "run_ref": run_ref,
    "sequence": event.sequence,
    "event": event.kind.value,
    "workflow_version": 1,
})
```

Run [replay_minimal_history.py](code/8.11.13/replay_minimal_history.py) with Python 3.13. The trace contains the last event and sequence number, and replay restored `succeeded`. Its assertions check the exported field set, absence of the fixture’s private text, and rejection of broken histories.

```python file=replay_minimal_history.py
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
```

Prefer minimal references even in event storage. Retain evidence payloads only when recovery or audit requires them, with scoped access, retention controls, and an audited way to inspect them. Generate trace IDs on the server, keep credentials out of both stores, and avoid arbitrary exception messages or user-provided labels as telemetry values. When a payload is deleted under policy, an investigation may still reconstruct the transition from its minimal facts, even if it can no longer reproduce the original model call.

## 8.11.13.3 Try to replay a missing event

A sampled trace shows `proposal_ready` and `receipt_recorded`. Approval is absent. Did Guide bypass review?

**Worked answer.** The missing trace event is a question for investigation. Look up the authoritative event history and receipt under the correct scope. A gap in that history is a reason to halt reconstruction and investigate. With a reliable history, Guide can decide which end states it is entitled to report.

## Sources

- OpenTelemetry defines traces and spans and discusses minimizing exported sensitive data. [Traces](https://opentelemetry.io/docs/concepts/signals/traces/), [Handling sensitive data](https://opentelemetry.io/docs/security/handling-sensitive-data/)
- Temporal describes the role of event history in workflow execution. [Events and Event History](https://docs.temporal.io/workflow-execution/event)
- LangGraph documents which nodes execute again when resuming from a past checkpoint. [Use time-travel](https://docs.langchain.com/oss/python/langgraph/use-time-travel)

Verified on: 2026-12-29
