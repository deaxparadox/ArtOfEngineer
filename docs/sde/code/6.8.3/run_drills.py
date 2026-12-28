"""Exercise four controlled faults in the two local Guide labs."""
import asyncio
from io import StringIO
import json
from pathlib import Path
import sys

from fastapi.testclient import TestClient
from opentelemetry.trace import StatusCode


LABS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LABS / "6.8.1"), str(LABS / "6.8.2")]
from guide_api import QUESTION_ROUTE, LookupUnavailable, create_app, read_policy
from guide_rag import render_answer, run_case


async def slow_lookup(question_id):
    await asyncio.sleep(0.060)
    return await read_policy(question_id)


async def unavailable_lookup(_question_id):
    raise LookupUnavailable("simulated local lookup failure")


def omit_duration(context_ids, role):
    return tuple(claim for claim in render_answer(context_ids, role)
                 if claim.field != "validity")


def run_api_drills():
    active_lookup = read_policy

    async def lookup(question_id):
        return await active_lookup(question_id)

    output = StringIO()
    app = create_app(lookup=lookup, log_output=output)
    registry = app.state.registry
    bucket = {"route": QUESTION_ROUTE, "le": "0.05"}
    with TestClient(app) as client:
        assert client.get("/questions/weekend").status_code == 200
        initial_bucket_count = registry.get_sample_value("guide_lab_duration_seconds_bucket", bucket)

        active_lookup = slow_lookup
        assert client.get("/questions/weekend").status_code == 200
        child, parent = app.state.exporter.get_finished_spans()[-2:]
        elapsed_ms = (child.end_time - child.start_time) / 1_000_000
        log_event = json.loads(output.getvalue().splitlines()[-1])
        assert child.name == "guide.policy.lookup" and elapsed_ms >= 50
        assert log_event["trace_id"] == f"{parent.context.trace_id:032x}"
        assert registry.get_sample_value("guide_lab_duration_seconds_bucket", bucket) == initial_bucket_count
        print(f"slow_lookup: 200, lookup {elapsed_ms:.1f} ms, 50 ms bucket unchanged")

        active_lookup = unavailable_lookup
        response = client.get("/questions/weekend")
        assert response.status_code == 503
        assert response.json() == {"detail": "Policy lookup unavailable"}
        child, parent = app.state.exporter.get_finished_spans()[-2:]
        assert child.status.status_code is StatusCode.ERROR
        assert parent.attributes["guide.outcome"] == "unavailable"
        assert registry.get_sample_value(
            "guide_lab_outcomes_total", {"route": QUESTION_ROUTE, "outcome": "unavailable"}
        ) == 1

        active_lookup = read_policy
        assert client.get("/questions/weekend").status_code == 200
        assert registry.get_sample_value(
            "guide_lab_outcomes_total", {"route": QUESTION_ROUTE, "outcome": "ok"}
        ) == 3
        print("lookup_unavailable: 503, one unavailable outcome, restored lookup returns 200")


def rag_event(**settings):
    output = StringIO()
    result, _ = run_case(log_output=output, **settings)
    record = json.loads(output.getvalue())
    assert record["context_ids"] == list(result["context_ids"])
    return record


def run_rag_drills():
    baseline = rag_event()
    assert baseline["context_ids"] == ["C42", "W9"]
    assert [claim["field"] for claim in baseline["claims"]] == ["validity", "approver"]

    trimmed = rag_event(context_limit=1)
    assert trimmed["candidate_ids"] == baseline["candidate_ids"]
    assert trimmed["context_ids"] == ["C42"]
    assert trimmed["claims"] == [{"field": "validity", "source": "C42"}]
    print("context_trim: W9 found and discarded, duration only")

    dropped = rag_event(renderer=omit_duration)
    assert dropped["context_ids"] == baseline["context_ids"]
    assert dropped["claims"] == [{"field": "approver", "source": "W9"}]
    print("renderer_omission: both sources retained, approver only")

    recovered = rag_event()
    assert recovered["context_ids"] == baseline["context_ids"]
    assert recovered["claims"] == baseline["claims"]
    print("rag_recovery: both sources and both claims restored")


if __name__ == "__main__":
    run_api_drills()
    run_rag_drills()
