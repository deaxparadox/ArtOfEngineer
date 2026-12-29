<a id="topic-8-11-11"></a>
# 8.11.11 Resume interruptions without silently changing approved arguments

Guide presents proposal P-17 under policy W10 and pauses. Before the site manager answers, policy revision W11 becomes active. On resume the workflow needs both facts. P-17 tells Guide what the manager saw. W11 tells it whether those arguments remain valid now.

## 8.11.11.1 Freeze the proposal before opening the pause

A durable interruption stores enough information for another worker to find the waiting run and the exact pending review. Persist the proposal and its review identity before presenting it to the reviewer. Use the resume request to communicate the decision on that identity. The approval service establishes reviewer identity and verifies current grants. The workflow uses the resulting verified decision to match the tenant, run, and review.

A runtime may execute code again before reaching the interrupted node. In LangGraph a resumed node starts from the beginning of that node. If it generates a proposal from a fresh model call before invoking `interrupt()`, the persisted resume value could now meet different arguments. Put proposal construction and persistence in an earlier completed step instead. The pause node can display the frozen proposal and, on resume, read the same record. See [8.3.6 LangGraph human-in-the-loop and streaming](QA-8.3.6-langgraph-human-in-the-loop-and-streaming.md#topic-8-3-6).

## 8.11.11.2 Make changed facts cause a new review

The code first compares the decision’s identity to the current pending review. When that identity matches and the reviewer accepted, an observed policy change moves the run to `needs_new_review` without a command. The old proposal stays in the state.

```python
if proposal.policy_revision != current_policy:
    return replace(state, phase="needs_new_review"), None

return replace(state, phase="dispatch_ready"), proposal
```

In the fixture, P-17 under W10 is rejected for dispatch. An explicit proposal step creates P-18 under W11. A delayed decision for P-17 has no effect on P-18. Once P-18 receives its own approval, the command carries the original P-18 values. Replaying that decision on the already advanced state emits no second command.

The complete [resume_review_proposal.py](code/8.11.11/resume_review_proposal.py) runs on Python 3.13. It tests the transition with immutable fixture records. In a real workflow, compare the current run revision while committing the transition and its dispatch record. Recheck permissions and material revision conditions at the receiving write boundary. The transition treats them as verified inputs and never substitutes updated values into the approved command.

```python file=resume_review_proposal.py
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
```

## 8.11.11.3 Try a late response from another tab

The reviewer opens two tabs, one for P-17 and one for P-18. The older tab submits “yes” after the newer review is already waiting. Which record changes?

**Worked answer.** The old message refers to P-17 and leaves the pending P-18 state alone. Guide can tell the reviewer that P-17 was superseded and direct them to P-18. A repeated decision on an already recorded review can return the known outcome. The same discipline about recording what really completed helps when several tools finish in different orders.

## Sources

- LangGraph documents interrupt persistence, thread identity, and node restart behavior on resume. [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- OWASP explains checking transaction data and invalidating a prior approval when the transaction data changes. [Transaction Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html)

Verified on: 2026-12-29
