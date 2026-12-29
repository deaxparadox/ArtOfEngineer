from dataclasses import dataclass


@dataclass(frozen=True)
class Command:
    tenant: str
    visit: str
    revision: str
    operation: str = "prepare_review_draft"


@dataclass(frozen=True)
class Context:
    tenant: str
    visit: str
    current_revision: str
    may_prepare: bool
    approved: Command | None


def dispatch(proposal, context, writer):
    if proposal.operation != "prepare_review_draft":
        return "unsupported"
    if (proposal.tenant, proposal.visit) != (context.tenant, context.visit):
        return "out_of_scope"
    if not context.may_prepare or context.approved != proposal:
        return "approval_missing"
    if proposal.revision != context.current_revision:
        return "review_again"
    return writer(proposal)


def main():
    w10 = Command("acme", "visit-17", "W10")
    calls = []

    def writer(command):
        calls.append(command)
        return "D-17"

    assert dispatch(w10, Context("acme", "visit-17", "W10", True, None), writer) == "approval_missing"
    assert dispatch(w10, Context("acme", "visit-17", "W10", False, w10), writer) == "approval_missing"
    assert dispatch(w10, Context("acme", "visit-17", "W11", True, w10), writer) == "review_again"
    assert calls == []

    assert dispatch(w10, Context("acme", "visit-17", "W10", True, w10), writer) == "D-17"
    assert calls == [w10]
    print("writer called only for current, scoped and approved draft")


if __name__ == "__main__":
    main()
