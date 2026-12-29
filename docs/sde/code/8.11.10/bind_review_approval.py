from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True)
class Action:
    contract: str
    tenant: str
    action: str
    visit: str
    site: str
    day: date
    revision: str


@dataclass(frozen=True)
class Approval:
    proposal_id: str
    reviewer: str
    approved_action: Action
    expires_at: int


def covers(approval, proposal_id, pending_action, now, current_reviewers):
    return (
        approval.proposal_id == proposal_id
        and approval.approved_action == pending_action
        and now < approval.expires_at
        and (pending_action.tenant, pending_action.site, approval.reviewer)
        in current_reviewers
    )


def main():
    action = Action(
        "draft-v1", "acme", "create_review_draft", "visit-17",
        "Site A", date(2027, 1, 2), "W10",
    )
    approval = Approval("P-17", "manager-1", action, 200)
    current_reviewers = {("acme", "Site A", "manager-1")}
    assert covers(approval, "P-17", action, 199, current_reviewers)
    assert not covers(approval, "P-18", action, 199, current_reviewers)
    assert not covers(approval, "P-17", action, 200, current_reviewers)
    assert not covers(approval, "P-17", action, 199, set())
    for changed in (
        replace(action, day=date(2027, 1, 9)),
        replace(action, revision="W11"),
        replace(action, action="approve_visit"),
        replace(action, contract="draft-v2"),
    ):
        assert not covers(approval, "P-17", changed, 199, current_reviewers)
    print("original proposal covered; substitutions, expiry and revocation denied")


if __name__ == "__main__":
    main()
