<a id="topic-8-11-1"></a>
# 8.11.1 Typed and versioned state

On Friday, Guide prepares a Site A review draft for `visit-17` under policy W10. The next deployment adds a proposal ID so a reviewer can approve one exact set of arguments. When the new worker picks up Friday’s saved run, it finds `"approved": true`. Which proposal did the person see? The old record cannot tell us. Loading an old checkpoint now requires a decision about its meaning.

## 8.11.1.1 Describe what a later worker needs to know

**Durable state** is the application data a replacement worker can load to continue a run. The visit and tenant identify the case. The policy revision identifies the evidence used at that point. A **phase** names where the run is in its lifecycle. A run waiting for approval needs the ID of the proposal that was shown. Starting a fresh review needs the case and evidence references, and has no pending proposal.

These fields play different roles from the conversation. “Looks good” in chat can help a reviewer find their earlier decision. A durable workflow needs an authorized decision on an identifiable proposal before it can write a draft. The state should carry that reference, along with a durable receipt once a write is confirmed. A per-run revision or event sequence can also let two workers detect that they are trying to update the same older state.

## 8.11.1.2 Read old storage through a migration

A **schema version** identifies the shape and meaning of a stored record. It is independent of the W10 policy revision and of the workflow code release. The following lab has versions 1 and 2. Version 1’s approval flag cannot establish a particular proposal. The migration recovers Acme, `visit-17`, Site A, and W10 and returns a state that requires review again.

```python
if version == 1:
    return ReviewState(**identity, phase=Phase.NEEDS_REVIEW, proposal_id=None)
```

The `**identity` expression passes each validated dictionary entry as a named argument. `Phase` is an enumeration whose members also behave as strings. A frozen data class keeps the in-memory fields together and prevents ordinary reassignment. Type annotations help a type checker and document what callers should pass. The loader checks actual JSON values and requires a proposal ID for version 2’s waiting phase.

The complete [load_review_state.py](code/8.11.1/load_review_state.py) uses Python 3.13. Its inputs are pre-dispatch checkpoints. An older run that might already have sent a write needs to preserve its intent and reconcile before opening another review.

```python file=load_review_state.py
from dataclasses import dataclass
from enum import StrEnum
import json


class Phase(StrEnum):
    NEEDS_REVIEW = "needs_review"
    WAITING = "waiting_for_approval"


@dataclass(frozen=True)
class ReviewState:
    tenant: str
    visit: str
    site: str
    policy_revision: str
    phase: Phase
    proposal_id: str | None


def load(raw):
    row = json.loads(raw)
    if not isinstance(row, dict):
        raise ValueError("state must be an object")
    version = row.get("schema_version")
    if type(version) is not int or version not in {1, 2}:
        raise ValueError("unsupported schema version")

    identity = {}
    for field in ("tenant", "visit", "site", "policy_revision"):
        value = row.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"invalid {field}")
        identity[field] = value

    if version == 1:
        # The old record cannot identify a proposal shown to a reviewer.
        return ReviewState(**identity, phase=Phase.NEEDS_REVIEW, proposal_id=None)

    phase = Phase(row.get("phase"))
    proposal_id = row.get("proposal_id")
    if phase == Phase.WAITING:
        if not isinstance(proposal_id, str) or not proposal_id.strip():
            raise ValueError("waiting state requires a proposal ID")
    elif proposal_id is not None:
        raise ValueError("needs_review must have no proposal")

    return ReviewState(**identity, phase=phase, proposal_id=proposal_id)


def main():
    old = {
        "schema_version": 1, "tenant": "acme", "visit": "visit-17",
        "site": "Site A", "policy_revision": "W10", "approved": True,
    }
    current = {
        **old, "schema_version": 2,
        "phase": "waiting_for_approval", "proposal_id": "P-17",
    }
    migrated = load(json.dumps(old))
    waiting = load(json.dumps(current))
    assert migrated.phase == Phase.NEEDS_REVIEW and migrated.proposal_id is None
    assert waiting.phase == Phase.WAITING and waiting.proposal_id == "P-17"
    for invalid in (
        {**current, "proposal_id": None},
        {**current, "schema_version": True},
        {**current, "schema_version": 3},
    ):
        try:
            load(json.dumps(invalid))
        except ValueError:
            continue
        raise AssertionError("invalid checkpoint was accepted")

    print(migrated.visit, migrated.policy_revision, migrated.phase)
    print(waiting.visit, waiting.phase, waiting.proposal_id)


if __name__ == "__main__":
    main()
```

The run printed `visit-17 W10 needs_review` for the old record and `visit-17 waiting_for_approval P-17` for the new one. A missing proposal and unsupported versions were rejected. A real store can keep the original checkpoint for audit, read it through a deterministic migration, and write the next transition in the current format. During a rolling deployment, ensure workers that cannot read the new format cannot claim its runs.

## 8.11.1.3 Try a fresh default for an old field

Suppose a developer fills in a newly generated `P-99` when a version 1 record says `approved=true`. What has this changed?

**Worked answer.** The state now claims a decision on a proposal the reviewer never saw. Require a fresh decision and keep the old fact in history if retention allows. Giving each state a clear meaning tells Guide what can be saved. The next decision is when to save it.

## Sources

- Python 3.13 documents frozen data classes and the role of annotations. [Data classes](https://docs.python.org/3.13/library/dataclasses.html)
- Temporal discusses workflow definition changes and keeping open executions compatible with their recorded history. [Workflow Definition](https://docs.temporal.io/workflow-definition)

Verified on: 2026-12-29
