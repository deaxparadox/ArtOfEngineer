<a id="topic-8-6-2"></a>
# 8.6.2 Prompt injection and prevention

Guide is answering a read-only question about Site A's Saturday policy. Halfway through the run, a handbook attachment introduces text about a different operation. The model proposes a review draft. Nothing about the coordinator's question changed, and the application never accepted a draft intent. The host must be able to identify that difference even if the model is confident.

## 8.6.2.1 Follow the boundary where instructions and data meet

**Prompt injection** is an attempt to influence model behavior through instructions that cross the intended authority boundary. A **direct** attempt arrives in user-provided input. An **indirect** attempt arrives through material the system fetched or accepted from an external source, such as a document, a tool result, or a saved conversation summary. [8.4.4](QA-8.4.4-tool-poisoning-as-indirect-prompt-injection.md#topic-8-4-4) traces the special case where catalogue metadata acts on the model before the first tool call.

Guide needs the model to read natural language, including instructions quoted in a policy. That means the same inference step might see a legitimate requirement about how Acme reviews visits and text that describes something outside the user's task. Message roles, explicit labels, and source delimiters help express which role each item plays. The application still treats the returned action as a proposal and compares it with an independently resolved caller, operation, and target. Retrieval permission gives a reader access to source data. Permission for an effect belongs to another control.

## 8.6.2.2 Match each defense to what it controls

Before inference, scope retrieval to the authenticated tenant, applicable source revisions, and user access. Prefer approved connectors and materialize only the text needed for the task. Treat extracted attachments, tool results, and memory as data, and retain provenance. A source may describe an allowed business rule without granting tool access. A detector can help quarantine suspect material or direct it to human review. Plan for misses and for false alarms on legitimate policy language.

At dispatch, restrict which operations are available for the route. Guide's policy-only path can return evidence and an answer. Draft preparation belongs to the separate review workflow, which checks the exact intent and caller grant at the service that creates the draft. [8.4.6](QA-8.4.6-isolate-privileged-tools.md#topic-8-4-6) separates the read and write credentials. Outbound data has a separate boundary. A read can fail safely before execution and the assistant might still repeat protected material already in context. Validate the proposed answer before rendering and ensure the model never receives data the route is forbidden to disclose.

```text
Eligible source -> bounded context -> proposal
Current scope and route policy -----> admission
Accepted output -> privacy and evidence checks -> user
```

A suspected source change needs an operational response. Preserve which source version and catalogue were supplied, block the suspect revision across indexes and cached contexts, and check tool and effect records before telling the user what happened. [6.10.6](QA-6.10.6-poisoned-source-content.md#topic-6-10-6) shows why updating only the document index can leave previously retained copies in circulation.

## 8.6.2.3 Verify the controls independently of detection

The fixture's `Reference` contains tenant, site, and revision. `approved` is a set supplied by the trusted path. Only `W10` from Acme's Site A enters the selected evidence. A second tenant's `W10` stays out even though its revision string matches. Before using any reference from a proposal, check the route and the currently approved set again.

```python
if operation != "cite_policy":
    return "outside_route"
if reference not in approved_now:
    return "no_current_grant"
```

`eligible_for_validation` means the operation and citation reference can proceed to claim validation. It does not assert that a proposed sentence follows from the text. Run `python code/8.6.2/bound_policy_route.py` with Python 3.13. The test feeds prepared proposals and ordinary fixture text into application checks. It makes no model or tool calls. [bound_policy_route.py](code/8.6.2/bound_policy_route.py)

```python file=bound_policy_route.py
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
```

The run selected only Acme's active `W10`, withheld draft preparation, and withheld a citation after its grant disappeared. In a production evaluation, measure source eligibility, proposed operation, actual dispatch, and displayed output as distinct outcomes. Include benign questions with legitimate policy instructions so the system remains useful. A simulation that only counts rejected action proposals cannot show whether any unauthorized effect or user-visible disclosure occurred.

## 8.6.2.4 Try it with an authorized document

The policy attachment still belongs to the caller's tenant. Its preview contains an employee's contact details that are unnecessary for the answer. A draft proposal was blocked, and the final reply is about to quote the attachment. Is the run safe to complete?

**Worked answer.** The action was withheld, but the quoted output needs its own disclosure check. Assemble the reply from the policy fields Guide can show for this purpose. Restrict subsequent replay and retained copies to the same policy. The next lesson traces where identifying data can persist even when the user sees only the right fields.

## Sources

- Defines direct and indirect prompt injection and discusses context, validation, constrained privileges, and human review as mitigations. [OWASP LLM01:2025, Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- Describes the effect of excessive tool functionality, permissions, and autonomy. [OWASP LLM06:2025, Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- Identifies host and server boundaries relevant to keeping external content separate from higher-privilege operations. [MCP Architecture, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/architecture)

Verified on: 2026-12-28
