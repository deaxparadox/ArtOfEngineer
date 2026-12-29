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
