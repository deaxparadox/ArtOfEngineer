<a id="topic-8-13-12"></a>
# 8.13.12 Test sensitive-output and log leakage

Guide shows the approved W10 revision in a review response. The same internal record contains the reviewer’s contact, which the user did not request. If the application serializes the internal record in a response or logs the object after an exception, that one allowed field can bring other fields along.

## 8.13.12.1 Treat every destination as a projection

A **projection** selects the fields a consumer needs from a richer record. Guide’s response needs an outcome and, in the allowed case, the current revision. Its operational log needs a run reference and a controlled outcome. The log collector’s privileges and retention are separate from the caller’s view. In this fixture it has no reason to receive the reviewer’s contact or even the policy revision.

Apply data minimization before formatting the response, model context, span attributes, and logs. A targeted redaction rule can help catch fields that reach a telemetry pipeline unexpectedly. It cannot prove absence for arbitrary prose, unknown encodings, or exception strings produced upstream. A fresh object built from selected fields gives a narrower boundary. Use application-generated trace identifiers and finite outcome codes rather than user text as labels.

## 8.13.12.2 Follow a sensitive fixture through success and denial

The fixture record contains a distinct address at the reserved `.test` domain. Test for its absence in every emitted string and also assert the exact field shapes. A substring check on its own might pass if a serializer quietly changed representation or omitted all fields.

```python
if not may_read or review is None:
    return {"outcome": Outcome.UNAVAILABLE}
return {"outcome": Outcome.READY, "revision": review.revision}
```

An authorized caller sees the revision. Inaccessible and missing reviews receive the same response in the fixture, and the corresponding operational log lines are identical for the same test run reference. The test also checks that an allowed log does not include W10. It exports a controlled outcome and server-supplied opaque reference.

Run [check_response_and_log_projection.py](code/8.13.12/check_response_and_log_projection.py) with Python 3.13. The output consists of permitted field names and values and a confirmation that the synthetic contact was absent. The checks cover the returned JSON and locally serialized log event.

```python file=check_response_and_log_projection.py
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
```

A real test should inspect actual sinks and the data captured along the way. Exercise error handlers, traces, cached replays, retained debug payloads, streaming chunks, and provider or exporter configuration. Test that relevant safe fields remain present so logging still helps diagnose a failure. Matching response bodies can hide existence in this fixture’s visible content; timings, status codes, source IDs, and other metadata may have separate disclosure behavior.

## 8.13.12.3 Try logging the rejected structured request

A developer wants denied cases to log the full tool arguments for troubleshooting. Which fields can support diagnosis in the normal operational log?

**Worked answer.** A scoped run or event reference, operation code, and reason category are normally enough to locate the failure. Keep inspection of sensitive inputs inside an approved, access-controlled diagnostic path with explicit retention if one is needed. The evidence collected by those checks guides what limitations Guide can honestly document.

## Sources

- OpenTelemetry describes minimizing telemetry fields and applying collection-time protections. [Handling sensitive data](https://opentelemetry.io/docs/security/handling-sensitive-data/)
- OWASP discusses events worth logging, sensitive information to omit, and log verification. [Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

Verified on: 2026-12-29
