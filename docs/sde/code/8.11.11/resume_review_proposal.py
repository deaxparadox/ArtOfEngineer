from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Proposal:
    tenant: str
    run_id: str
    review_id: str
    visit: str
    site: str
    day: str
    policy_revision: str


@dataclass(frozen=True)
class Decision:
    tenant: str
    run_id: str
    review_id: str
    approved: bool


@dataclass(frozen=True)
class State:
    pending: Proposal
    phase: str = "waiting"


def resume(state, decision, current_policy):
    proposal = state.pending
    expected = (proposal.tenant, proposal.run_id, proposal.review_id)
    received = (decision.tenant, decision.run_id, decision.review_id)

    if state.phase != "waiting" or received != expected:
        return state, None
    if not decision.approved:
        return replace(state, phase="declined"), None
    if proposal.policy_revision != current_policy:
        return replace(state, phase="needs_new_review"), None

    return replace(state, phase="dispatch_ready"), proposal


def main():
    original = Proposal("acme", "run-17", "P-17", "visit-17", "Site A", "2027-01-02", "W10")
    waiting = State(original)
    old_decision = Decision("acme", "run-17", "P-17", True)
    stale, command = resume(waiting, old_decision, "W11")
    assert stale.phase == "needs_new_review" and command is None
    assert stale.pending == original

    replacement = replace(original, review_id="P-18", policy_revision="W11")
    waiting_again = State(replacement)
    assert resume(waiting_again, old_decision, "W11") == (waiting_again, None)
    decision = replace(old_decision, review_id="P-18")
    dispatched, command = resume(waiting_again, decision, "W11")
    assert dispatched.phase == "dispatch_ready" and command == replacement
    assert resume(dispatched, decision, "W11") == (dispatched, None)
    declined, command = resume(waiting_again, replace(decision, approved=False), "W11")
    assert declined.phase == "declined" and command is None
    print("W10 approval sent no draft; new approval selected P-18 with W11")


if __name__ == "__main__":
    main()
