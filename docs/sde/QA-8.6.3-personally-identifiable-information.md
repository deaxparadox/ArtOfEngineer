<a id="topic-8-6-3"></a>
# 8.6.3 Personally identifiable information (PII)

The Acme coordinator asks Guide whether a badge is still valid. The badge service sends back an entire visit record. It includes an expiry, a name, contact details, and internal reviewer notes. A developer forwards the full object to the model because it is already available. Guide replies with a single useful sentence. The data exposure still occurred before that sentence was shown, and the prompt or trace may have retained the record.

## 8.6.3.1 Decide what the task needs to know

**Personally identifiable information (PII)** is information that can identify a person directly or that can be linked with other information to identify them. A name or personal email address can be a direct identifier. A badge ID, specific worksite, and timestamp may identify someone when joined with another system. Sensitivity depends on context. An opaque visit reference can still be identifying to anyone who has access to the application that resolves it.

**Data minimization** means collecting, sending, and retaining only information needed for a defined purpose. To answer “Is this badge still valid?” the trusted application can check the badge record and compute or read its status. The model needs only the authorized result or can be omitted entirely when a template answers the question, as in [8.2.10](QA-8.2.10-when-not-to-use-rag.md#topic-8-2-10). If the caller asks “When does it expire?” that changes the required fields. The application may now need to present an expiry timestamp, under the applicable policy and time zone. Copying names and notes into that answer remains unnecessary.

A **projection** selects the fields a destination needs. An explicit allowlist for that projection causes newly added source fields to stay private by default. **Redaction** removes or masks fields, and **pseudonymization** substitutes a reference that can still be linked back under controlled conditions. If a future tool step genuinely needs an opaque case reference, keep the mapping in the authorized service and limit its scope and lifetime. A replaced name or tokenized ID can still be linkable. Free-form text, scanned images, and attachments can also contain identifiers that are missed by format rules. Prefer structured sources when possible and evaluate detection and handling of both misses and unnecessary removals.

## 8.6.3.2 Follow every copy of the record

```text
Authorized badge service -> minimal result -> model or UI
                   |
                   +-> event type + allowlisted audit fields
```

The UI can display a clean response while prompts, tool results, traces, evaluation examples, caches, and cross-thread memory still hold extra material. Check each destination against its purpose and access policy. In a production design, map which systems receive the data, which vendors and features may keep it, and how access, retention, and deletion are applied. Check deployment and provider agreements rather than inferring handling from an API feature name. Prefer a correlation ID plus outcome and field names for routine telemetry. Such an ID may still be linkable, so protect its logs too. Audit requirements can justify retaining specific values in a restricted store with a defined purpose and lifetime.

If an accidental full payload is stored, removing it from a future prompt stops one copy from being sent again. Investigate prior traces, cached answers, stored memory, and evaluation exports. Identify access and applicable response obligations using the organization's privacy process. The idea is the same as [8.5.2](QA-8.5.2-long-term-memory.md#topic-8-5-2), where forgetting a value needs to cover the places it can be recalled from.

## 8.6.3.3 Project the authorized result and inspect the trace

The lab starts with a synthetic badge and a question about validity at a known time. For this exercise expiry is exclusive. At 11:00 UTC an expiry of 12:00 UTC means active. At exactly 12:00 UTC the badge is expired. This simplified calculation ignores other operational restrictions, which in Guide would come from the badge authority. Pass only the resulting field.

```python
def model_context(record, as_of):
    return {"badge_status": "active" if as_of < record.expires_at else "expired"}
```

The audit event is built from a request reference, the purpose, and the allowed field names. It never serializes the record. Run `python code/8.6.3/project_badge_context.py` with Python 3.13. This demonstrates one projection against prepared data. Policy enforcement and redaction of arbitrary text are separate implementation work. [project_badge_context.py](code/8.6.3/project_badge_context.py)

```python file=project_badge_context.py
"""Build a minimal model and telemetry view of a synthetic badge."""

from dataclasses import dataclass
from datetime import datetime, timezone
import json


@dataclass(frozen=True)
class BadgeSnapshot:
    visit_id: str
    contact: str
    holder_name: str
    reviewer_notes: str
    expires_at: datetime


def model_context(record, as_of):
    return {"badge_status": "active" if as_of < record.expires_at else "expired"}


def audit_event(request_id, purpose, context):
    return {
        "event": "badge_projection",
        "request_id": request_id,
        "purpose": purpose,
        "fields": sorted(context),
    }


def main():
    expiry = datetime(2026, 12, 19, 12, tzinfo=timezone.utc)
    record = BadgeSnapshot(
        "visit-17", "contractor@example.invalid", "Fixture Holder",
        "Call the contractor after the visit.", expiry,
    )
    before = datetime(2026, 12, 19, 11, tzinfo=timezone.utc)
    context = model_context(record, before)
    audit = audit_event("request-17", "answer_badge_validity", context)

    assert context == {"badge_status": "active"}
    assert model_context(record, expiry) == {"badge_status": "expired"}
    assert audit["fields"] == ["badge_status"]
    recorded_payloads = json.dumps({"context": context, "audit": audit})
    for excluded in (record.visit_id, record.contact, record.holder_name, record.reviewer_notes):
        assert excluded not in recorded_payloads
    print("Before expiry:", context)
    print("At expiry:", model_context(record, expiry))
    print("Audited fields:", audit["fields"])


if __name__ == "__main__":
    main()
```

The run produced `active` and then `expired` at the boundary. It checked that the name, contact, visit ID, and notes were absent from the model and audit payloads. A broader test should trace representative requests through every configured output sink and verify that disallowed data was not captured there. Test error paths as well as successful serialization, since exceptions can otherwise log whole input objects.

## 8.6.3.4 Try it after switching to a different answer cache

The team caches responses by normalized question and attaches the complete badge snapshot to the cache entry for debugging. The visible answer is only “active.” What should change?

**Worked answer.** The cache entry should contain only reusable data for its authorized scope and lifetime. A person's badge status also depends on the exact badge, caller access, and time, so a key made from “is my badge active?” gives no basis for sharing it. Retain only the diagnostic data needed to explain the cache decision. The next lesson follows the response from a model proposal to something Guide can safely display.

## Sources

- Defines PII, context-dependent identifiability, and confidentiality safeguards. [NIST SP 800-122, Guide to Protecting the Confidentiality of Personally Identifiable Information](https://csrc.nist.gov/pubs/sp/800/122/final)
- Discusses disclosure across model inputs, outputs, and associated systems. [OWASP LLM02:2025, Sensitive Information Disclosure](https://genai.owasp.org/llmrisk/llm022025-sensitive-information-disclosure/)
- Explains why combining residual data can affect identifiability and describes formal de-identification in the specific HIPAA setting. [HHS, Guidance Regarding Methods for De-identification of Protected Health Information](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)

Verified on: 2026-12-28
