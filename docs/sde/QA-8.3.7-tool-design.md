<a id="topic-8-3-7"></a>
# 8.3.7 Tool design

The coordinator gives Guide permission to prepare a review draft for `visit-17`. The backend already has a general-purpose visit update endpoint. Exposing it as one broad model tool would give the model many choices the coordinator never asked it to make. Even an ordinary mix-up between a review draft and an approval could change what Guide promises the caller. Design the tool around the one operation the user meant.

## 8.3.7.1 Name the operation the user can authorize

A **tool contract** specifies what a callable operation accepts, which checks it performs, what effects it may have, and how it reports the result. In the [tool-calling flow from 8.1.7](QA-8.1.7-function-and-tool-calling.md#topic-8-1-7), the model's returned arguments are a proposal. Now consider what tools to offer. Give Guide a read such as `read_visit_policy` and a narrow write such as `prepare_review_draft`. Its description can say “Prepare a review draft for the selected visit using the policy revision the application just verified.” List any requirement to read first or obtain a reviewer decision. Keep effort and side effects visible in naming and results.

| Operation | Model supplies | Application owns |
| --- | --- | --- |
| Read applicable policy | A relevant visit reference if needed | Tenant, visit access, and authoritative policy selection |
| Prepare a review draft | Selected visit reference and observed revision | Caller grant, accepted intent ID, freshness, and durable draft result |

If a schema restricts arguments to the fields and types you advertise, a structurally valid call can still ask for the wrong visit. Compare the arguments with authenticated case scope. When the visit is always selected by the UI, omitting that argument is another good design. This fixture keeps it to exercise the mismatch. A targeted read can return a version, applicability facts, and a citation, rather than a long backend response with unnecessary personal data. Typed outcomes such as `policy_changed` give the caller a reason and a route to recover. Distinguish a rejection before dispatch from an ambiguous transport timeout.

## 8.3.7.2 Bind a retry to the original meaning

Suppose the service creates `D-1` and the reply gets lost. A new tool call identifier will correlate the next model request and tool response. The logical write still belongs to the server-issued `intent-17`. Use that identity for **idempotency**, the property that the same accepted write can be repeated without creating a second effect. An intentional new draft needs a new intent. The same accepted intent carried with different arguments is a conflict.

The fixture first checks argument keys and types, then verifies the visit and draft grant. It looks up the logical write by trusted tenant and intent. If the stored meaning matches, it returns the existing identity. If a new request arrives with stale revision `W9`, `policy_changed` prevents it from creating a draft. The repeat path reports a previously created draft even if policy has since changed, subject to current access. Accessing that record is a different operation from making a new one current under the new policy.

```python
intent_key = (scope.tenant, scope.intent)
meaning = (visit, revision)
if intent_key in self.drafts:
    stored_meaning, draft_id = self.drafts[intent_key]
    if stored_meaning != meaning:
        return {"status": "intent_conflict"}
    return {"status": "draft_ready", "draft_id": draft_id}
```

Run `python code/8.3.7/draft_contract.py` with Python 3.13. It uses one local service object, dictionaries, and prepared calls. A deployed service should join the uniqueness check, intent meaning, and draft creation in one durable transaction, or use a downstream adapter with a documented idempotency boundary. See [5.4.1](QA-5.4.1-idempotent-consumers-and-idempotency-keys.md#topic-5-4-1). [draft_contract.py](code/8.3.7/draft_contract.py)

```python file=draft_contract.py
"""Exercise a narrow, retry-safe tool contract in a local store."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scope:
    tenant: str
    visit: str
    intent: str
    may_prepare_draft: bool


class ReviewService:
    def __init__(self):
        self.current = {("acme", "visit-17"): "W10"}
        self.drafts = {}

    def prepare_draft(self, scope, arguments):
        if set(arguments) != {"visit", "observed_revision"}:
            return {"status": "invalid_arguments"}
        visit = arguments["visit"]
        revision = arguments["observed_revision"]
        if not isinstance(visit, str) or not isinstance(revision, str):
            return {"status": "invalid_arguments"}
        if visit != scope.visit or not scope.may_prepare_draft:
            return {"status": "denied"}

        intent_key = (scope.tenant, scope.intent)
        meaning = (visit, revision)
        if intent_key in self.drafts:
            stored_meaning, draft_id = self.drafts[intent_key]
            if stored_meaning != meaning:
                return {"status": "intent_conflict"}
            return {"status": "draft_ready", "draft_id": draft_id}

        if self.current.get((scope.tenant, visit)) != revision:
            return {"status": "policy_changed"}

        draft_id = f"D-{len(self.drafts) + 1}"
        self.drafts[intent_key] = (meaning, draft_id)
        return {"status": "draft_ready", "draft_id": draft_id}


def main():
    service = ReviewService()
    scope = Scope("acme", "visit-17", "intent-17", True)
    current = {"visit": "visit-17", "observed_revision": "W10"}
    wrong_visit = {**current, "visit": "visit-18"}
    old_revision = {**current, "observed_revision": "W9"}
    expected = {"status": "draft_ready", "draft_id": "D-1"}

    for arguments, status in ((wrong_visit, "denied"), (old_revision, "policy_changed")):
        result = service.prepare_draft(scope, arguments)
        assert result["status"] == status
        print(result)

    assert service.prepare_draft(scope, current) == expected
    assert service.prepare_draft(scope, current) == expected
    assert service.prepare_draft(scope, old_revision)["status"] == "intent_conflict"
    assert len(service.drafts) == 1
    print(expected, "one stored draft after retry")


if __name__ == "__main__":
    main()
```

The wrong visit returned `denied`, the stale initial request returned `policy_changed`, and repeating the valid write returned `D-1` both times with one stored draft. The same key with different revision failed as a conflict. Evaluate the tool description and runtime separately. The model can be tested on whether it chooses the right tool and arguments. The service needs tests that exercise admission, repeated calls, and ambiguity when the reply disappears.

## 8.3.7.3 Try it when one tool can read or write

A proposed tool `get_or_prepare_review` sometimes returns facts and sometimes creates a draft, depending on which records already exist. The model calls it to explain the policy to a contractor. What is the hazard, and how would you change the tool boundary?

**Worked answer.** Identical model calls now have different effects depending on hidden state. Keep explanation on the scoped read tool. Make preparation an explicit write with a caller grant and a retained intent. Both tools can share backend domain logic while exposing operations the caller can reason about. The next lesson considers the checks Guide needs even when its tool catalogue has this narrower shape.

## Sources

- Anthropic, September 2025. Discusses task-oriented tool boundaries, meaningful identifiers, and concise results. [Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents)
- Documents function schemas, call/result correlation, and application-side execution. [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- Explains timeouts and safe retry contracts for operations with side effects. [AWS Builders’ Library, Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

Verified on: 2026-12-28
