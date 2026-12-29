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
