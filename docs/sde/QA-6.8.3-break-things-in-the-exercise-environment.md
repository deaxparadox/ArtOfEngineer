<a id="topic-6-8-3"></a>
# 6.8.3 Break things on purpose in the exercise environment

Four Guide runs leave different evidence. One answers correctly but slowly. One cannot reach its lookup. Two return an incomplete policy answer while the code keeps running. If you try all four at once, you can observe damage without learning which change caused it. The point of this drill is to make one controlled change and find the first boundary where the evidence diverges.

## 6.8.3.1 Predict the signature before running the fault

Start with the known-good fixtures from [6.8.1](QA-6.8.1-instrument-a-fastapi-app.md#topic-6-8-1) and [6.8.2](QA-6.8.2-instrument-a-rag-app.md#topic-6-8-2). Keep the same question, authorization, and corpus during the comparisons. A **fault injection** here is a temporary substitution inside a disposable local program. The exercise drives an in-process test client and a local graph over fictional policies. It sends no traffic to infrastructure or providers. Predict the signal that changes before you look at the results.

| Controlled change | What the caller sees | Signal that localizes the problem |
| --- | --- | --- |
| Put a 60 ms asynchronous wait inside policy lookup | HTTP 200 with additional wait | Lookup span crosses 50 ms and the 50 ms histogram bucket receives no new observation |
| Substitute a dependency-unavailable result | HTTP 503 with a clear dependency error | Child span in error and an `unavailable` terminal outcome |
| Lower the final context limit from two passages to one | Badge duration only | `W9` still appears in candidates and disappears from context |
| Suppress the validity claim in the renderer | Approver only | Both sources survive selection and only the approver claim is emitted |

The slow lookup and the unavailable lookup modify the dependency seam, where the handler calls its policy provider. The context and renderer faults change two different handoffs in the graph. In every case start with the same successful fixture. After removing the fault, verify both the visible result and the evidence that originally exposed the problem.

## 6.8.3.2 Follow two different reports of a “broken lookup”

The first substitution uses `asyncio.sleep(0.060)`, which pauses the coroutine for the injected delay while letting the event loop run other work. When it resumes, the routine still looks up the same policy. The response remains 200. The lookup span records the delay and the handler latency histogram records the entire handler duration. The bucket for requests taking at most 50 milliseconds therefore does not increment for the slow attempt even though the total observations increase. Compare the log's trace ID with the outer span to establish they refer to this response.

The unavailable substitution raises the exercise's modeled dependency exception. The child span identifies the lookup as failed and the handler maps it to HTTP 503. The terminal counter gains one `unavailable` outcome. When the runner restores the normal dependency, the next request returns 200 and the aggregate shows three successful handler outcomes and one unavailable outcome. The status, traces, and timing evidence answer different parts of both diagnoses.

## 6.8.3.3 Keep context fixed when testing the answer step

The graph's context fault leaves all retrieval candidates available and selects only `C42`. In the renderer fault, the runner restores context to `C42, W9` first, then excludes validity from the emitted claims. The output below is the small adapter that creates the second fault. It receives the same input as the baseline answer node.

```python
def omit_duration(context_ids, role):
    return tuple(claim for claim in render_answer(context_ids, role)
                 if claim.field != "validity")
```

The two faults both return one policy fact. The trace tells you which comparison is meaningful. When `W9` disappears between candidates and context, test selection limits and evidence coverage. When `C42` appears in context but the validity claim is missing, replay the renderer on the captured context. Restore the default selection and renderer and verify both claims and their source IDs against the baseline.

## 6.8.3.4 Run and interpret the drill output

Use the Python 3.13 environment from [6.8.1](QA-6.8.1-instrument-a-fastapi-app.md#topic-6-8-1) and [6.8.2](QA-6.8.2-instrument-a-rag-app.md#topic-6-8-2). The runner imports those two saved examples from their sibling lesson directories.

```bash
/tmp/guide-drills-venv/bin/python code/6.8.3/run_drills.py
```

The command prints both HTTP outcomes, the measured lookup duration for the injected wait, the two missing-fact diagnoses, and their recovery. The exact milliseconds vary with scheduling. This run verifies the signal and the intended recovery in a fixture. It does not estimate production tail latency or the frequency of these failures.

Runnable file [run_drills.py](code/6.8.3/run_drills.py).

```python file=run_drills.py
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
```

## 6.8.3.5 Try it when the outer span gets slow by itself

Keep the same successful lookup, but place a short delay in the handler before the child span begins. Predict the evidence before you implement that temporary change in a copy of the exercise.

**Worked answer.** Status and result stay successful. The handler histogram and outer span include the added wait. The lookup span stays close to its normal duration. Compare the outer timing with the longest child and add a targeted span or observation for the unaccounted part. The test tells you where the delay was measured. It does not identify a specific cause without extra evidence. Document both the observation and the check in [6.8.4](QA-6.8.4-postmortems-repository.md#topic-6-8-4).

## Sources

- [Google SRE Workbook, Incident Response](https://sre.google/workbook/incident-response/) describes rehearsing incident response in controlled drills and reviewing what the exercise revealed.
- [Python 3.13, Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html#sleeping) documents how `asyncio.sleep` suspends the current task.
- [Prometheus Histograms and Summaries](https://prometheus.io/docs/practices/histograms/) documents latency buckets and their aggregation.
- [OpenTelemetry, Python Instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) documents span lifetimes, recording exceptions, and setting status.

Verified on: 2026-12-28
