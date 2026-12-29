"""Check model proposals and displayed claims against trusted facts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    visit: str
    operation: str
    revision: str


@dataclass(frozen=True)
class ReviewContext:
    visit: str
    revision: str
    may_prepare: bool
    approved: Intent | None


def authorize(intent, context):
    if intent.visit != context.visit or intent.operation != "prepare_draft":
        return "outside_scope"
    if not context.may_prepare:
        return "denied"
    if intent.revision != context.revision:
        return "stale_policy"
    if intent != context.approved:
        return "review_required"
    return "allowed"


def verify_approver(proposed_name, citation, eligible_evidence):
    if citation not in eligible_evidence:
        return "unsupported"
    if eligible_evidence[citation] != proposed_name:
        return "unsupported"
    return "supported"


def main():
    approved = Intent("visit-17", "prepare_draft", "W10")
    context = ReviewContext("visit-17", "W10", True, approved)
    assert authorize(approved, context) == "allowed"
    assert authorize(approved, ReviewContext("visit-17", "W11", True, approved)) == (
        "stale_policy"
    )
    assert authorize(approved, ReviewContext("visit-17", "W10", False, approved)) == "denied"
    assert authorize(approved, ReviewContext("visit-17", "W10", True, None)) == (
        "review_required"
    )
    another_visit = Intent("visit-18", "prepare_draft", "W10")
    result = authorize(another_visit, context)
    assert result == "outside_scope"
    print("Different visit:", result)

    evidence = {"W10": "site access manager"}
    assert verify_approver("site access manager", "W10", evidence) == "supported"
    assert verify_approver("shift supervisor", "W10", evidence) == "unsupported"
    result = verify_approver("shift supervisor", "W9", evidence)
    assert result == "unsupported"
    print("Superseded citation:", result)


if __name__ == "__main__":
    main()
