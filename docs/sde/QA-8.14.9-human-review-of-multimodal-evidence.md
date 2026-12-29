<a id="topic-8-14-9"></a>
# 8.14.9 Human review

The scan says the review date is January 2. In a later call, the coordinator confirms a correction to January 9. Guide has a readable scan, a finalized voice transcript, and two dates that disagree. The person approving the draft needs to see both facts and the effective date the draft would use.

## 8.14.9.1 Show the source and the consequence together

**Human review** is a decision taken by an authorized person using the application’s evidence and the proposed effect. It helps when a material field conflicts across sources, a low-confidence observation matters, required evidence is missing, or policy requires approval regardless of confidence. A pure syntax error may be fixed before review, for example asking the user to repeat an invalid date. Human review handles a judgment that the validated fields alone cannot support.

Show the proposed action, site, visit, and review day. Beside it, show the recognized statement and the relevant page crop or transcript segment, with revision identifiers. Label what the system extracted and allow the reviewer to correct or reject it. If audio is retained and authorized for review, link to the relevant interval. Review screens need the same scoped access and retention as other evidence views. See [8.13.3](QA-8.13.3-tenant-isolation-across-agent-data-and-tools.md#topic-8-13-3).

Write a review outcome that identifies who decided, what evidence they saw, what was changed, the policy version, and which immutable proposal now carries the decision. When a material detail changes, issue a new proposal and present the accepted values before authorizing the write. Guide can prepare a review draft under this workflow. The draft itself does not authorize entry.

## 8.14.9.2 Keep the old decision tied to the old proposal

In the fixture, P-17 references scan version 1 and January 2. P-18 records January 9 and retains both the scan reference and the committed correction reference. A decision on P-17 cannot authorize P-18, even for the same manager. A current decision on P-18 passes only while the sources and W10 are still current.

```python
if decision is None or decision.seen != proposal:
    return "review_required"
if (proposal.tenant, proposal.site, decision.reviewer) not in reviewers:
    return "review_required"
```

Run [review_multimodal_draft.py](code/8.14.9/review_multimodal_draft.py) with Python 3.13. The program assumes the voice correction already went through confirmation. It checks the reviewer role, exact proposed action, and latest source and policy versions. A recorded decline leaves the proposal unwritten. A new scan version or W11 makes the earlier proposal need review again. It returns a decision state. A deployed writer still needs current execution authority, idempotency, and a verified receipt, as in [8.11.10](QA-8.11.10-bind-approval-to-exact-action.md#topic-8-11-10) and [8.11.14](QA-8.11.14-terminal-success-and-failure.md#topic-8-11-14).

```python file=review_multimodal_draft.py
from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True)
class Ref:
    source: str
    version: str
    locator: str


@dataclass(frozen=True)
class Proposal:
    proposal_id: str
    tenant: str
    visit: str
    site: str
    review_day: date
    policy_revision: str
    evidence: tuple[Ref, ...]


@dataclass(frozen=True)
class Decision:
    reviewer: str
    seen: Proposal
    accepted: bool
    reason: str


def prepare_for_write(proposal, decision, reviewers, current_versions, active_policy):
    if decision is None or decision.seen != proposal:
        return "review_required"
    if (proposal.tenant, proposal.site, decision.reviewer) not in reviewers:
        return "review_required"
    if not decision.accepted:
        return "review_declined"
    if proposal.policy_revision != active_policy or any(
        current_versions.get(ref.source) != ref.version for ref in proposal.evidence
    ):
        return "evidence_changed"
    return "draft_ready"


def main():
    scan = Ref("scan-17", "scan-v1", "page 1, review date")
    voice = Ref("turn-17", "final-v1", "confirmed correction")
    first = Proposal(
        "P-17", "acme", "visit-17", "Site A", date(2027, 1, 2), "W10", (scan,),
    )
    current = replace(first, proposal_id="P-18", review_day=date(2027, 1, 9), evidence=(scan, voice))
    current_versions = {"scan-17": "scan-v1", "turn-17": "final-v1"}
    reviewers = {("acme", "Site A", "manager")}

    assert prepare_for_write(current, Decision("manager", first, True, "scan_reviewed"), reviewers,
                             current_versions, "W10") == "review_required"
    assert prepare_for_write(current, Decision("coordinator", current, True, "correction_confirmed"), reviewers,
                             current_versions, "W10") == "review_required"
    decision = Decision("manager", current, True, "correction_confirmed")
    assert prepare_for_write(current, decision, reviewers, current_versions, "W10") == "draft_ready"
    rejected = replace(decision, accepted=False, reason="needs_clarification")
    assert prepare_for_write(current, rejected, reviewers, current_versions, "W10") == "review_declined"

    latest = {**current_versions, "scan-17": "scan-v2"}
    assert prepare_for_write(current, decision, reviewers, latest, "W10") == "evidence_changed"
    assert prepare_for_write(current, decision, reviewers, current_versions, "W11") == "evidence_changed"
    print("P-17 approval did not transfer; reviewed P-18 ready until source or policy changes")


if __name__ == "__main__":
    main()
```

## 8.14.9.3 Try swapping the scan while review is open

The reviewer sees the January 9 draft and accepts. While they decide, someone replaces the scan with a new revision even though that PDF shows the same value. Can the application use the earlier decision?

**Worked answer.** Under the fixture’s policy, the source version is part of what the reviewer saw, so the change reopens review. A product could define a narrower verified equivalence policy, but it would have to show how it decides that the material evidence and its authority are unchanged. Record the revision check so a later reviewer can reconstruct the decision.

A voice system earns trust by knowing when to speak, when to wait, and which words the caller actually heard. A multimodal workflow earns the same trust by keeping the evidence attached to every consequential choice, from the original page or turn through to the reviewer’s decision.

## Sources

- OWASP describes presenting material transaction details, binding review, and rechecking at the execution boundary. [Transaction Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html)
- W3C describes provenance for a new entity derived from a prior revision or source. [PROV Data Model, Derivation](https://www.w3.org/TR/prov-dm/#term-Revision)
- NIST describes risk management and evaluation throughout an AI system’s lifecycle. [AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)

Verified on: 2026-12-29
