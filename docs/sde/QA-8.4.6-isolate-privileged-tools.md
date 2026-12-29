<a id="topic-8-4-6"></a>
# 8.4.6 Isolate privileged tools from tools that read untrusted content

Guide attaches a recently uploaded checklist to a policy review. The file is useful evidence about Site A's weekend process. In the same conversation, the coordinator can ask Guide to create a review draft. The simplest architecture gives one model both the attachment and the draft tool. That turns a data-reading step and an administrative action into one decision boundary. Which part of the system is actually entitled to create a draft?

## 8.4.6.1 Put the authority somewhere the reader cannot exercise it

A **privileged tool** can perform a sensitive operation, such as creating a review draft, changing an approval, or sending restricted records. A process that reads arbitrary attachments needs fewer capabilities. Organize Guide into a discovery and evidence-reading stage, an application verifier, and a write service. The evidence reader can access the permitted policy collection and approved attachments. Its tools, credentials, and network access are scoped to that work. The draft service has a narrowly scoped capability to prepare a draft and receives a command from the application after validation. Running both stages with the same powerful API credential would defeat that division even if their model tool lists differ.

```text
Attachment -> read-only worker -> candidate evidence ID
                                     |
                         trusted case and catalogue
                                     |
                      verified reference + approved intent
                                     |
                          write service -> draft result
```

The host also limits where data can flow. The reader has no general write connector or unrestricted forwarding endpoint. The writer receives the visit, allowed operation, revision, and decision reference needed for the write. It does not ingest the attachment or the transcript from the reading stage. In a deployment, the stages may use separate processes or service identities. Enforce access with a service credential intended for each destination, scoped grants, and default-deny network access where appropriate. MCP sessions describe protocol relationships. Network, credential, and service policies make the separation enforceable. For HTTP authorization under the MCP specification, an **audience** identifies which service an access token is intended for. Each resource server validates tokens issued for its own use. An MCP server accessing a protected downstream API uses a separate downstream credential.

## 8.4.6.2 Pass enough information to verify the case

The reader returns a candidate source ID and revision. The reference is still untrusted when the host receives it. Guide resolves it against an authorized catalogue for Acme and the exact visit's site, checks that `W10` is applicable, and uses the verified reference when preparing a review. Structure alone does not make a handoff safe. A model can put the wrong ID or revision into a well-formed object. The application supplies authoritative case data, verifies references and current grants, and binds approval to the precise tenant, visit, action, and version from the workflow discussed in [8.3.6](QA-8.3.6-langgraph-human-in-the-loop-and-streaming.md#topic-8-3-6).

The fixture returns attachment text and an `EvidenceRef`. The verifier compares the reference with a fixture catalogue scoped by tenant. The writer accepts a separate `Intent` and a trusted `WriteContext`. In this example the writer performs one fixed operation and the catalogue contains one source for Site A. A real command would also carry the proposal identity, permitted operation, authoritative site and effective date, and the idempotency identity used to record the result.

```python
if (intent.tenant, intent.visit) != (context.tenant, context.visit):
    return "outside_case"
if not context.may_prepare or intent != context.approved_intent:
    return "approval_required"
if intent.revision != active_policy:
    return "policy_changed"
```

Consider the valid `W10` reference. Without a write grant, `prepare_draft` stops even though the evidence passed verification. With the grant and approval for `visit-17`, an intent for `visit-18` still fails. If the policy changes to `W11` after approval, the last check returns `policy_changed` and the application needs a fresh decision on the revised meaning. Run `python code/8.4.6/isolate_policy_and_drafts.py` with Python 3.13. [isolate_policy_and_drafts.py](code/8.4.6/isolate_policy_and_drafts.py)

```python file=isolate_policy_and_drafts.py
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
```

The run withheld all three invalid writes and found the matching `W10` intent eligible. It also rejected an evidence reference for a different tenant and a stale revision. This single-process fixture tests data and approval checks. Test service isolation separately in a deployment. Confirm with the reader's own identity that it has no write grant and that the network policy denies its access to administrative endpoints. Verify that the legitimate application path can prepare a draft under the expected scope. Audit actual effects at the writer and correlate them with approved intentions, as in [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7).

## 8.4.6.3 Try it with helpful reviewer notes

The team wants to include a free-form attachment summary with the write command so the privileged worker can “double-check” the model's decision. What should travel across that boundary instead?

**Worked answer.** Pass the verified source and revision references plus the application-approved command. Show the reviewed summary in a separate display path if a human needs it. If the write service requires a fact from the policy, have it retrieve that fact through its scoped, authoritative interface. The attachment can tell Guide what to look at. The approval and service boundaries decide what Guide can change.

## Sources

- Describes host control of client connections, context, and cross-server boundaries. [MCP Architecture, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/architecture)
- Specifies validating access-token audiences and using separate downstream tokens. [MCP Authorization, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)
- Describes restricting tool functionality and permissions and enforcing downstream authorization. [OWASP LLM06:2025, Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)
- Establishes resource-centered authorization and independent access decisions. [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)

Verified on: 2026-12-28
