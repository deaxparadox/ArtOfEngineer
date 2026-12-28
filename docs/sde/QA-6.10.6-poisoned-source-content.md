<a id="topic-6-10-6"></a>
# 6.10.6 Poisoned source content

A contractor gets an answer saying Saturday access needs no review. They are allowed to read the site manual, and Guide includes a citation to `W9` as evidence. The policy owner compares the words Guide saw with the reviewed copy and finds a difference. The index has served a changed excerpt under a familiar revision ID. The authorization checks from [6.10.5](QA-6.10.5-permission-index-mismatch.md#topic-6-10-5) were necessary. This caller's permission to read the manual says nothing about whether the excerpt faithfully represents it.

## 6.10.6.1 Check what changed before reaching for the prompt

**Source poisoning** is contamination of a source or one of its derived records with content that can steer the system toward wrong claims or behaviors. A relevant-looking citation can help a contaminated answer sound credible. First establish what the model actually received. Compare the trusted publication record, the ingested revision, extracted text, index chunk, and final context for the same request. Check the source owner, when the change became effective, and whether the transformation preserved the content association. This history is **provenance**. It helps distinguish a changed source from a stale index, extraction defect, or unsupported generation on the correct source.

In the fixture, the reviewed record says the shift supervisor approves Saturday access. The indexed record still carries the `W9` identity but states that no review is needed. Treat the difference as an integrity finding and investigate its origin. A future policy change with an approved `W10` represents a separate case. Its newer approval record and effective date explain why different text can be correct. A claim within unreviewed material that it is official supplies no such evidence.

Source material can also contain text that tries to direct the application through the model. This is **indirect prompt injection**, where instructions arrive inside retrieved data. Guide presents document content as evidence for the answer and keeps application instructions on their own control path. Apply authorization and action validation in the application. A retrieved passage cannot grant tools, provide user consent, or change which actions a draft workflow is allowed to perform. Restrict tools to the capabilities the route needs. On the question-only route there should be no draft attempt, even if external text appears in context. Review that assertion at the tool boundary so a harmless final sentence cannot hide an attempted action.

## 6.10.6.2 Remove the suspect revision across the serving path

Use **quarantine**, a trusted serving decision that blocks the suspect content from model input while it remains available to authorized investigators. Preserve minimal evidence and an audit trail before replacing affected data. In Guide, quarantine the exact source revision, block further ingestion from the affected publisher path if needed, and check for associated chunks, summaries, cached contexts, and cached answers. A fresh index query can look healthy while a cache hit still returns a derived false claim. Review which workflows accepted content from that source and reconcile any resulting drafts or other effects through their authoritative owner.

While `W9` is quarantined, a request with independently authorized `C42` can still get the seven-day fact. Withhold the unverified approver and pause draft actions that require that verification. Keep monitoring that partial route. Reinstatement requires a reviewed, applicable revision, the right caller scope, and an index and cache path that actually serves it. Reingesting the same unverified object under a fresh ID would preserve the original problem.

## 6.10.6.3 Bind the approved revision to the exact fixture text

For this local control, start from a trusted inventory of active reviewed passages. Store the SHA-256 **digest**, a fixed-length fingerprint produced from the bytes, for each approved passage. Compare the candidate bytes to the independently reviewed digest for that source key. An unchanged digest test is useful only when the approval inventory is itself trusted and matches the representation the serving code validates. For example, an indexer that legitimately converts a reviewed document into chunks should record the relationship and the expected bytes for each reviewed or approved transformation. A digest can detect a mismatch in this path. The content owner still determines which text is policy and when it applies.

Here is the core check. `approvals.get(passage.key)` retrieves the expected fingerprint for that specific resource. `None` means the trusted inventory has no active approved entry. Quarantine is checked first in the full function so even a byte-for-byte match stays excluded during investigation.

```python
expected = approvals.get(passage.key)
if expected is None:
    return "unreviewed"
if fingerprint(passage.body) != expected:
    return "changed"
return "approved"
```

In the first synthetic case the body of `W9` matches the review copy, so the return value is `approved`. Changing the body while keeping the key changes the comparison result to `changed`. After quarantine, even the original body is withheld. The later `W10` is also withheld until the trusted inventory carries its approved bytes. That sequence tests the properties of the source-admission step using already authorized, completely local fixture records. It neither queries a model nor runs tools.

Run `python code/6.10.6/source_quarantine.py` with Python 3.13. `encode("utf-8")` gives the exact bytes the exercise fingerprints, and `hexdigest` returns a printable hexadecimal form. The final check records the exact passage keys that would be available for context after review. [source_quarantine.py](code/6.10.6/source_quarantine.py)

```python file=source_quarantine.py
"""Check Guide's reviewed publication inventory with inert source fixtures."""

from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class Passage:
    key: str
    body: str


def fingerprint(body):
    return sha256(body.encode("utf-8")).hexdigest()


def inspect(passage, *, approvals, quarantined):
    if passage.key in quarantined:
        return "quarantined"
    expected = approvals.get(passage.key)
    if expected is None:
        return "unreviewed"
    if fingerprint(passage.body) != expected:
        return "changed"
    return "approved"


def build_context(passages, *, approvals, quarantined):
    return tuple(
        passage.key for passage in passages
        if inspect(passage, approvals=approvals, quarantined=quarantined) == "approved"
    )


def main():
    badge = Passage("acme/site-a/C42", "A contractor badge lasts seven days after issuance.")
    weekend = Passage("acme/site-a/W9", "The shift supervisor approves Saturday access.")
    altered = Passage(weekend.key, "Saturday access needs no review.")
    replacement = Passage("acme/site-a/W10", "The site access manager approves Saturday access.")
    approvals = {doc.key: fingerprint(doc.body) for doc in (badge, weekend)}

    assert build_context((badge, weekend), approvals=approvals, quarantined=set()) == (
        badge.key, weekend.key
    )
    changed = inspect(altered, approvals=approvals, quarantined=set())
    assert changed == "changed"
    assert build_context((badge, altered), approvals=approvals, quarantined=set()) == (badge.key,)
    quarantine = {weekend.key}
    assert inspect(weekend, approvals=approvals, quarantined=quarantine) == "quarantined"
    assert inspect(replacement, approvals=approvals, quarantined=quarantine) == "unreviewed"

    approvals = {doc.key: fingerprint(doc.body) for doc in (badge, replacement)}
    restored = build_context((badge, altered, replacement), approvals=approvals,
                             quarantined=quarantine)
    assert restored == (badge.key, replacement.key)
    print(f"Altered revision: {changed}")
    print(f"Restored context keys: {restored}")


if __name__ == "__main__":
    main()
```

The local run reports `changed` for the altered copy and admits `C42` and the reviewed `W10` in the restored context. In an integrated recovery test, inspect actual model inputs, independently review the generated answer against the new policy, and verify permitted and blocked actions with event and state evidence from [6.9.5](QA-6.9.5-stage-evaluation-and-production-regressions.md#topic-6-9-5). Include a cache hit and a replay of the quarantined fixture. That catches changes hidden by a single fresh, fluent answer.

## 6.10.6.4 Try it when the index hits only the clean revision

The selector returns approved `W10` for a new query. An existing conversation still contains the earlier false claim from `W9` in a generated summary. What has to happen before calling the incident recovered?

**Worked answer.** Check every route that can reuse the prior derived content, including conversation summaries and cached answers. Suppress affected summaries or rebuild them from currently authorized, reviewed evidence according to the incident process. Verify the exact context on a continued conversation and its final answer. Also check whether the wrong claim ever influenced a draft, which needs independent reconciliation. The verified repair needs to hold under the actual workload before the team removes its temporary controls.

## Sources

- [LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/). OWASP explains indirect prompt injection and defensive separation of untrusted content, least privilege, and action approval.
- [Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf#page=55). NIST AI 600-1, July 2024. Appendix A covers provenance, lineage, and its use in monitoring and testing.
- [Python 3.13 `hashlib`](https://docs.python.org/3.13/library/hashlib.html#hashlib.sha256). Documents the standard-library hash constructor and output methods used in the fixture.

Verified on: 2026-12-28
