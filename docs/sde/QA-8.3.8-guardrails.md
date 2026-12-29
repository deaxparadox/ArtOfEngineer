<a id="topic-8-3-8"></a>
# 8.3.8 Guardrails

Guide has a well-formed draft proposal for `visit-18`. The Acme reviewer actually selected and approved `visit-17`. An output checker can see that both strings look like visit IDs, and a prompt can remind the model to stay on the selected visit. The part that settles this case is an application check comparing the two identities before any write.

## 8.3.8.1 Put checks where the effect can still be prevented

A **guardrail** is a check or constraint that limits what may enter a stage, which operation may run, or what reaches the user. Several checks protect different things. At request intake, verify identity and enough target information to proceed. Before retrieval, determine which records are eligible. After materialization, verify the source's scope and freshness again wherever the index can lag the authority. A document the model reads is evidence for answering. Its text supplies no application grants. [6.10.5](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5) and [6.10.6](QA-6.10.6-poisoned-source-content.md#topic-6-10-6) work through stale permission metadata and suspect source content.

```text
Request -> authenticate and resolve scope
   -> eligible evidence -> model proposes action
   -> validate + authorize + check approval -> dispatch
   -> verify user-visible claims -> display
```

At the tool boundary, a schema checks which fields are present and their basic shape. The dispatcher compares the exact operation, target, revision, and approval against trusted records. The downstream service enforces its own authorization where it applies the effect. **Least privilege** means giving the integration only the access necessary for that operation. A review-draft service account, for example, needs permission to create drafts within its assigned scope. A model classifier can flag unclear requests or questionable answers for review. The record and permission checks remain necessary even when a classifier says a proposal is fine.

Output has its own failure mode. A polished sentence under `W10` can still name the shift supervisor from `W9`. Rendering only a verified approver field with an eligible citation is feasible here because the authoritative policy data is structured. For free text, checking citation membership only verifies that the source was available. To verify support, compare the claim with the relevant source passage, and use a protected response shape or abstention when the check is uncertain. Buffer any text that would need to pass a blocking check before being shown. A later warning cannot retract data a client has already received.

## 8.3.8.2 Exercise disagreement between checks

The program receives an `Intent` carrying the exact visit, operation, and revision. `ReviewContext` is server-owned and contains the current visit, revision, permission, and valid approved intent if one exists. The comparison below happens after the exact-target and permission checks. A recorded approval for the same visit under `W10` still cannot support the action after the effective policy changes to `W11`.

```python
if intent.revision != context.revision:
    return "stale_policy"
if intent != context.approved:
    return "review_required"
return "allowed"
```

After the action check, verify a proposed `approver` value against the eligible structured evidence. `W9` is absent in this current-policy case. Pairing `W10` with the name copied from `W9` fails too. Run `python code/8.3.8/review_guard.py` with Python 3.13. The fixture works with prepared records, models no network call or write, and shows checks around a narrow field. [review_guard.py](code/8.3.8/review_guard.py)

```python file=review_guard.py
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
```

The run blocked the different visit and the superseded citation. Assertions also exercised lost permission, missing approval, stale revision, and a supported current citation. In a deployed service, include regression cases where a valid request is accepted as well as cases where one check fails at a time. Track which layer withheld the operation, how often useful requests are incorrectly blocked, and whether any unauthorized operation or claim reached the user. Record decision metadata with access and retention rules appropriate for the underlying data.

## 8.3.8.3 Try it when a check is unavailable

The tool schema validates a draft proposal. The application cannot reach the current authorization service. The model says the last turn established the caller's role. What should happen?

**Worked answer.** The current grant is unverified, so the draft operation stays pending or is refused temporarily. If an independently authorized read already verified policy facts, Guide can share those per the read path's contract. Preserve the reason for withholding the write and recheck authorization before dispatching later. A guardrail also has to bound repeated attempts at a permitted action, because a loop can exhaust a service while staying entirely within its allowed tool list.

## Sources

- Describes limiting tool functionality, permissions, and autonomy, and recommends checking authorization outside the model. [OWASP LLM06:2025, Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- Illustrates distinct input, output, and tool guardrail boundaries. [OpenAI Agents SDK, Guardrails](https://openai.github.io/openai-agents-python/guardrails/)
- Describes authenticating and authorizing access to individual resources. [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)

Verified on: 2026-12-28
