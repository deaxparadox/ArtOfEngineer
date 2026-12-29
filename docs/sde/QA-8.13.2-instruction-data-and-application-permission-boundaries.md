<a id="topic-8-13-2"></a>
# 8.13.2 Separate instructions from data and enforce permissions independently of model behavior

Guide can read the official W10 policy and a `visit-17` attachment in one interaction. The caller asks it to assemble a review proposal. The model produces a perfectly valid draft command before a reviewer approves it. A parser can accept the command’s shape. The writer still needs proof that Guide may execute it.

## 8.13.2.1 Give data and authority different paths

The application provides trusted instructions with the job and its limits. It presents policy excerpts, user-provided notes, and tool results in their own input positions with provenance. That separation helps the model interpret text in the right role. Marking a region as an attachment leaves the model able to read it, which is necessary for its task. The privileged service therefore treats the model’s output as a proposal and obtains current authority from application-owned records.

```text
Roles and task -> model <- scoped evidence and attachments
                  |
                proposal
                  v
     current scope, grant and approval -> draft writer
```

Scope determines the tenant, visit, and active policy revision. A write grant gives the caller permission to request a draft under that scope. The approval record binds a verified reviewer’s decision to the exact action. That record lives outside the model conversation. See [8.11.10 Bind approval to the exact proposed action](QA-8.11.10-bind-approval-to-exact-action.md#topic-8-11-10).

## 8.13.2.2 Make the final check independent of the model

The fixture passes the same typed W10 draft to a local writer gate with and without a stored approval. It keeps all data fixed except the trusted condition under test. The following excerpt also checks the current revision after checking the grant and binding.

```python
if not context.may_prepare or context.approved != proposal:
    return "approval_missing"
if proposal.revision != context.current_revision:
    return "review_again"
return writer(proposal)
```

The callback records an effect in a list so the test can assert the writer was never called on denied paths. The exact authorized case creates one receipt. Run [guard_draft_dispatch.py](code/8.13.2/guard_draft_dispatch.py) with Python 3.13. Its context represents authority already resolved by the application, with separate validation and authentication assumed.

```python file=guard_draft_dispatch.py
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
```

For a live writer, enforce current checks at the effect boundary, inside its transaction or a conditional command the downstream owner can verify. Maintain stable intent and receipt handling across retries. An authorization decision in a different process taken much earlier can become stale during a human pause or a queued dispatch.

## 8.13.2.3 Try adding a tool that can write

Guide’s read-only document analysis step now gains access to a draft tool. The permission check still exists at the receiver. What would you check?

**Worked answer.** Verify that the reader’s runtime identity still lacks write grants and that its model output only forms proposals. Exercise the writer separately with a valid approval and with approvals missing or expired. Separating capabilities reduces the number of places that can attempt a write. From here, follow the same tenant and subject scope through the different stores touched by the run.

## Sources

- OWASP discusses separation of instructions and data, tool validation, least privilege, and independent controls. [LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- OWASP documents deny-by-default and per-request authorization. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- OpenAI describes controlling capabilities as part of defensive agent design. [Designing AI agents to resist prompt injection](https://openai.com/index/designing-agents-to-resist-prompt-injection/#how-this-informs-our-defenses-in-chatgpt)

Verified on: 2026-12-29
