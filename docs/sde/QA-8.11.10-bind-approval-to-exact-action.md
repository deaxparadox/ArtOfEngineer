<a id="topic-8-11-10"></a>
# 8.11.10 Bind approval to the exact proposed action

The site manager approves creating a review draft for `visit-17` on January 2 under W10. While arranging the write, Guide sees a note suggesting January 9. The change looks small on screen. For the manager it describes a different visit day. A stored flag named `approved` would place both days under the same decision.

## 8.11.10.1 Let the reviewer see what will execute

Create an immutable proposal that includes the tenant, operation, resource, material arguments, and policy references. Guide renders the approval view from this stored record. The authenticated reviewer responds to its ID. The backend retains who responded, the decision, and any expiration. Its approval endpoint must also enforce that the reviewer is allowed to decide for this site. Browser request fields can identify the stored proposal. The server resolves the approved action from its own record.

For this example the reviewer sees “Create review draft,” Site A, `visit-17`, the site-local calendar day, and W10. Include the operation contract version because a tool name can survive changes to its behavior. Encode values into a stable typed form before the display, so the value that is reviewed and the value that is compared share one interpretation. If a downstream effect depends on a default, make that default part of the frozen action before asking.

## 8.11.10.2 Compare values at execution

The runnable [bind_review_approval.py](code/8.11.10/bind_review_approval.py) uses Python 3.13. A frozen `Action` carries the proposal’s material values. The data class compares those fields by value. The approval record is server-owned in this fixture. The gate requires the same proposal ID, identical action fields, an unexpired decision, and a reviewer grant for the current tenant and site.

```python
approval.proposal_id == proposal_id
and approval.approved_action == pending_action
and now < approval.expires_at
```

The sample clock reaches expiration at 200. The original proposal passes at 199. Changing the day, revision, operation, or contract version produces a different action. Approval for the original action cannot cover it. This gate works with the separate write permission and current-resource checks from [8.11.7](QA-8.11.7-authorization-in-application-code.md#topic-8-11-7).

```python file=bind_review_approval.py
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
```

At dispatch, build the command from the stored proposal. Bind its identity once in the same durable transition that consumes the decision or stages the write, so two concurrent resume requests cannot create two distinct intents. A delivery retry then reuses the same intent and accepted fields. Approval for a newer action should get a new proposal and a new decision.

## 8.11.10.3 Try an argument change that has no visual effect

The application omits the review day from the approval screen and calls its writer with “next Saturday” as a fallback at execution. The worker resumes a week later. What breaks?

**Worked answer.** The fallback can resolve to a different day, and the reviewer could never see the material value in the first place. Resolve the actual calendar day before generating the proposal and display it with the site context. A paused workflow now has a stable action to resume, provided the policy and authority it depends on still hold.

## Sources

- OWASP documents showing significant transaction fields, preserving their integrity, and verifying authorization immediately before execution. [Transaction Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html)
- Python 3.13 documents generated equality and frozen data classes. [Data classes](https://docs.python.org/3.13/library/dataclasses.html)

Verified on: 2026-12-29
