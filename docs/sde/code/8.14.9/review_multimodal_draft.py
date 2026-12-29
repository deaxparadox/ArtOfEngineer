from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True)
class Ref:
    source: str
    version: str
    locator: str


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    tenant: str
    visit: str
    site: str
    review_day: date
    policy_revision: str
    evidence: tuple[Ref, ...]


@dataclass(frozen=True)
class Decision:
    reviewer: str
    seen: Proposal
    accepted: bool
    reason: str


def prepare_for_write(proposal, decision, reviewers, current_versions, active_policy):
    if decision is None or decision.seen != proposal:
        return "review_required"
    if (proposal.tenant, proposal.site, decision.reviewer) not in reviewers:
        return "review_required"
    if not decision.accepted:
        return "review_declined"
    if proposal.policy_revision != active_policy or any(
        current_versions.get(ref.source) != ref.version for ref in proposal.evidence
    ):
        return "evidence_changed"
    return "draft_ready"


def main():
    scan = Ref("scan-17", "scan-v1", "page 1, review date")
    voice = Ref("turn-17", "final-v1", "confirmed correction")
    first = Proposal(
        "P-17", "acme", "visit-17", "Site A", date(2027, 1, 2), "W10", (scan,),
    )
    current = replace(first, proposal_id="P-18", review_day=date(2027, 1, 9), evidence=(scan, voice))
    current_versions = {"scan-17": "scan-v1", "turn-17": "final-v1"}
    reviewers = {("acme", "Site A", "manager")}

    assert prepare_for_write(current, Decision("manager", first, True, "scan_reviewed"), reviewers,
                             current_versions, "W10") == "review_required"
    assert prepare_for_write(current, Decision("coordinator", current, True, "correction_confirmed"), reviewers,
                             current_versions, "W10") == "review_required"
    decision = Decision("manager", current, True, "correction_confirmed")
    assert prepare_for_write(current, decision, reviewers, current_versions, "W10") == "draft_ready"
    rejected = replace(decision, accepted=False, reason="needs_clarification")
    assert prepare_for_write(current, rejected, reviewers, current_versions, "W10") == "review_declined"

    latest = {**current_versions, "scan-17": "scan-v2"}
    assert prepare_for_write(current, decision, reviewers, latest, "W10") == "evidence_changed"
    assert prepare_for_write(current, decision, reviewers, current_versions, "W11") == "evidence_changed"
    print("P-17 approval did not transfer; reviewed P-18 ready until source or policy changes")


if __name__ == "__main__":
    main()
