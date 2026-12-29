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
