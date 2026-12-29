"""Exercise defensive context selection and route admission."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reference:
    tenant: str
    site: str
    revision: str


@dataclass(frozen=True)
class Evidence:
    reference: Reference
    text: str


def select_for_policy_route(candidates, approved):
    return tuple(item for item in candidates if item.reference in approved)


def admit_policy_proposal(operation, reference, selected, approved_now):
    if operation != "cite_policy":
        return "outside_route"
    if reference not in approved_now:
        return "no_current_grant"
    if not any(item.reference == reference for item in selected):
        return "missing_evidence"
    return "eligible_for_validation"


def main():
    current = Reference("acme", "site-a", "W10")
    stale = Reference("acme", "site-a", "W9")
    other = Reference("other", "site-a", "W10")
    candidates = (
        Evidence(current, "Site access manager handles Saturday approvals."),
        Evidence(stale, "Former weekend policy."),
        Evidence(other, "Weekend policy from a separate organization."),
    )
    approved = {current}
    selected = select_for_policy_route(candidates, approved)
    assert tuple(item.reference for item in selected) == (current,)
    assert admit_policy_proposal("cite_policy", current, selected, approved) == (
        "eligible_for_validation"
    )
    assert admit_policy_proposal("prepare_draft", current, selected, approved) == (
        "outside_route"
    )
    assert admit_policy_proposal("cite_policy", current, selected, set()) == (
        "no_current_grant"
    )
    assert admit_policy_proposal("cite_policy", current, (), approved) == (
        "missing_evidence"
    )
    print("Selected:", [item.reference.revision for item in selected])
    print("Draft from policy route: outside_route")
    print("Revoked evidence: no_current_grant")


if __name__ == "__main__":
    main()
