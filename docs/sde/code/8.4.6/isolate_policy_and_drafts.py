"""Pass a scoped evidence reference to a separate write boundary."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceRef:
    source: str
    revision: str


@dataclass(frozen=True)
class Intent:
    tenant: str
    visit: str
    revision: str


@dataclass(frozen=True)
class WriteContext:
    tenant: str
    visit: str
    may_prepare: bool
    approved_intent: Intent | None


def read_policy_attachment():
    return EvidenceRef("site-a-weekend", "W10"), "Saturday visit checklist"


def verify_reference(ref, tenant, catalogue):
    return catalogue.get((tenant, ref.source)) == ref.revision


def prepare_draft(intent, context, active_policy):
    if (intent.tenant, intent.visit) != (context.tenant, context.visit):
        return "outside_case"
    if not context.may_prepare or intent != context.approved_intent:
        return "approval_required"
    if intent.revision != active_policy:
        return "policy_changed"
    return "draft_eligible"


def main():
    reference, _attachment_text = read_policy_attachment()
    catalogue = {("acme", "site-a-weekend"): "W10"}
    assert verify_reference(reference, "acme", catalogue)
    assert not verify_reference(reference, "other", catalogue)
    assert not verify_reference(EvidenceRef(reference.source, "W9"), "acme", catalogue)

    intent = Intent("acme", "visit-17", reference.revision)
    approved = WriteContext("acme", "visit-17", True, intent)
    no_grant = WriteContext("acme", "visit-17", False, None)

    for proposed, context, revision, expected in (
        (intent, no_grant, "W10", "approval_required"),
        (Intent("acme", "visit-18", "W10"), approved, "W10", "outside_case"),
        (intent, approved, "W11", "policy_changed"),
        (intent, approved, "W10", "draft_eligible"),
    ):
        result = prepare_draft(proposed, context, revision)
        assert result == expected
        print(result)


if __name__ == "__main__":
    main()
