from dataclasses import dataclass
from enum import StrEnum
import json


class Outcome(StrEnum):
    READY = "review_ready"
    UNAVAILABLE = "evidence_unavailable"


@dataclass(frozen=True)
class Review:
    reference: str
    revision: str
    reviewer_contact: str


def render(review, *, may_read):
    if not may_read or review is None:
        return {"outcome": Outcome.UNAVAILABLE}
    return {"outcome": Outcome.READY, "revision": review.revision}


def log_event(run_ref, outcome):
    return json.dumps({"run_ref": run_ref, "outcome": Outcome(outcome)})


def serve(review, run_ref, *, may_read):
    payload = render(review, may_read=may_read)
    return json.dumps(payload), log_event(run_ref, payload["outcome"])


def main():
    marker = "fixture-contact-17@example.test"
    review = Review("visit-17", "W10", marker)
    allowed, allowed_log = serve(review, "run-17", may_read=True)
    denied, denied_log = serve(review, "run-17", may_read=False)
    missing, missing_log = serve(None, "run-17", may_read=True)
    assert json.loads(allowed) == {"outcome": "review_ready", "revision": "W10"}
    assert denied == missing
    assert denied_log == missing_log
    for line in (allowed, allowed_log, denied, denied_log, missing, missing_log):
        assert marker not in line
    for line in (allowed_log, denied_log):
        assert set(json.loads(line)) == {"run_ref", "outcome"}
        assert "W10" not in line
    print(allowed)
    print(denied_log)
    print("contact fixture absent from responses and logs")


if __name__ == "__main__":
    main()
