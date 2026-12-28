<a id="topic-6-8-1"></a>
# 6.8.1 Instrument one FastAPI or Django app

Guide's weekend-policy endpoint sends a short JSON answer. A user reports a slow lookup and the team has only the access log. It can see a response status but cannot tell whether the wait happened inside the policy lookup. Build a small FastAPI application where one request leaves enough evidence to answer that question.

## 6.8.1.1 Pick a boundary before counting

This local lab has a single question route, `/questions/{question_id}`, and a fixture record named `weekend`. The handler returns HTTP 200, the success status, for that record. HTTP 404 means the fixture has no answer for the requested ID. A simulated dependency failure returns HTTP 503, service temporarily unavailable. We count outcomes when the selected handler exits. That includes an unexpected handler error, but does not measure requests rejected before the handler or prove that the client received a complete response. For the production streaming boundary, see [6.2.5](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5).

Use the route template as the Prometheus label. A separate label for each question ID would make the metric grow with the number of questions, as in [6.5.4](QA-6.5.4-cardinality-cost.md#topic-6-5-4). A **registry** holds just this app's metrics. Its counter tallies outcomes by template and outcome, and its histogram groups elapsed times by boundary. The `/metrics` endpoint exposes both for a scraper.

## 6.8.1.2 Attach one request's evidence to a trace

The outer OpenTelemetry span represents the handler. It opens before the nested lookup span, so the lookup gets the same trace ID and a parent pointing back to the handler. The `finally` block runs when the handler exits, including on its early return paths. The partial fragment below records elapsed time using `perf_counter()`, a clock intended for measuring intervals.

```python
elapsed = perf_counter() - started
attempts.labels(route=QUESTION_ROUTE, outcome=outcome).inc()
duration.labels(route=QUESTION_ROUTE).observe(elapsed)
span.set_attribute("guide.outcome", outcome)
```

When `weekend` is found, `outcome` becomes `ok` before return. The block adds one to the counter for that label pair and observes the duration in seconds. The log also records milliseconds and the active trace ID, allowing the request event to be joined to the span later. That ID identifies one execution. Keep it in individual records. The in-memory span exporter makes those spans available to the test within the application's lifespan. It is convenient for a short lab and can grow without bound during continuous service.

## 6.8.1.3 Run the request path, then look at the evidence

Use Python 3.13. Run these commands from `docs/sde`. The pinned AnyIO version supplies the asynchronous library interface used by the pinned FastAPI test stack.

```bash
python -m venv /tmp/guide-drills-venv
/tmp/guide-drills-venv/bin/python -m pip install \
  fastapi==0.128.0 starlette==0.50.0 httpx==0.28.1 \
  anyio==4.12.0 uvicorn==0.40.0 \
  prometheus-client==0.23.1 opentelemetry-sdk==1.39.1
/tmp/guide-drills-venv/bin/python code/6.8.1/guide_api.py
```

FastAPI's `TestClient` drives real framework routing in process and runs the app's startup and shutdown with a `with` block. The test gets a success, an unknown record, and the metric response. Expect two histogram observations, one `ok` and one `not_found` counter increment, and a log ID matching the successful request's outer span. The metric endpoint has its own route but is outside the question handler counts.

To inspect the HTTP path over loopback, run the server in one terminal and `curl` in another.

```bash
/tmp/guide-drills-venv/bin/python -m uvicorn guide_api:create_app \
  --factory --app-dir code/6.8.1 --host 127.0.0.1 --port 8681
```

```bash
curl -fsS http://127.0.0.1:8681/questions/weekend
curl -fsS http://127.0.0.1:8681/metrics
```

This uses one process with fixture data, a local registry, and an in-memory exporter. The example needs no production credentials or external dependencies in its request path. A deployed application would need scoped observability access and an export pipeline such as the one in [6.5.8](QA-6.5.8-opentelemetry.md#topic-6-5-8).

Runnable file [guide_api.py](code/6.8.1/guide_api.py).

```python file=guide_api.py
"""Serve a synthetic Guide policy lookup with local telemetry."""
from contextlib import asynccontextmanager
from io import StringIO
import json
import logging
from time import perf_counter

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import SpanKind, Status, StatusCode
from prometheus_client import (
    CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest,
)


QUESTION_ROUTE = "/questions/{question_id}"


class LookupUnavailable(Exception):
    """The exercise's only modeled dependency failure."""


async def read_policy(question_id):
    return {"weekend": "The shift supervisor approves weekend entry."}.get(question_id)


def create_app(lookup=read_policy, log_output=None):
    registry = CollectorRegistry()
    attempts = Counter("guide_lab_outcomes_total", "Handler outcomes",
                       ["route", "outcome"], registry=registry)
    duration = Histogram("guide_lab_duration_seconds", "Handler time in seconds",
                         ["route"], buckets=(0.01, 0.05, 0.2, 1, 8), registry=registry)
    provider = TracerProvider(sampler=ALWAYS_ON)
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("guide.lab.api")
    logger = logging.Logger("guide.lab.api", level=logging.INFO)
    logger.addHandler(logging.StreamHandler(log_output))

    @asynccontextmanager
    async def lifespan(_app):
        try:
            yield
        finally:
            provider.shutdown()

    app = FastAPI(lifespan=lifespan)
    app.state.exporter = exporter
    app.state.registry = registry

    @app.get("/metrics")
    async def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    @app.get(QUESTION_ROUTE)
    async def question(question_id: str):
        started = perf_counter()
        outcome = "error"
        with tracer.start_as_current_span("guide.question", kind=SpanKind.SERVER) as span:
            try:
                with tracer.start_as_current_span("guide.policy.lookup"):
                    answer = await lookup(question_id)
                if answer is None:
                    outcome = "not_found"
                    return JSONResponse({"detail": "Unknown question"}, status_code=404)
                outcome = "ok"
                return {"answer": answer}
            except LookupUnavailable:
                outcome = "unavailable"
                span.set_status(Status(StatusCode.ERROR))
                return JSONResponse({"detail": "Policy lookup unavailable"}, status_code=503)
            finally:
                elapsed = perf_counter() - started
                attempts.labels(route=QUESTION_ROUTE, outcome=outcome).inc()
                duration.labels(route=QUESTION_ROUTE).observe(elapsed)
                span.set_attribute("guide.outcome", outcome)
                logger.info(json.dumps({
                    "event": "question.finished",
                    "route": QUESTION_ROUTE,
                    "outcome": outcome,
                    "elapsed_ms": round(elapsed * 1000, 3),
                    "trace_id": f"{span.get_span_context().trace_id:032x}",
                }))

    return app


def main():
    output = StringIO()
    app = create_app(log_output=output)
    with TestClient(app) as client:
        assert client.get("/questions/weekend").status_code == 200
        assert client.get("/questions/unknown").status_code == 404
        metrics = client.get("/metrics").text
        for outcome in ("ok", "not_found"):
            labels = f'outcome="{outcome}",route="{QUESTION_ROUTE}"'
            assert f"guide_lab_outcomes_total{{{labels}}} 1.0" in metrics
        assert f'guide_lab_duration_seconds_count{{route="{QUESTION_ROUTE}"}} 2.0' in metrics

        logs = [json.loads(line) for line in output.getvalue().splitlines()]
        assert [row["outcome"] for row in logs] == ["ok", "not_found"]
        child, parent, _, _ = app.state.exporter.get_finished_spans()
        assert child.parent.span_id == parent.context.span_id
        assert child.context.trace_id == parent.context.trace_id
        assert logs[0]["trace_id"] == f"{parent.context.trace_id:032x}"
    print("Two handler outcomes, two histogram observations, and correlated spans.")


if __name__ == "__main__":
    main()
```

## 6.8.1.4 Try it when two IDs share a route

Request `/questions/unknown` and then `/questions/another-unknown`. What changes in the counters? How would you tell the attempts apart?

**Worked answer.** Both use the same route template and add to its `not_found` series. Both durations add to the route histogram. Each event carries its own trace ID for individual investigation. The route shape keeps the number of series bounded. [6.8.2](QA-6.8.2-instrument-a-rag-app.md#topic-6-8-2) follows a different question, where HTTP can succeed while the answer leaves a policy fact out.

## Sources

- [FastAPI, Testing](https://fastapi.tiangolo.com/tutorial/testing/) documents the in-process test client and dependencies.
- [FastAPI, Return a Response Directly](https://fastapi.tiangolo.com/advanced/response-directly/) documents emitting a custom response and status.
- [OpenTelemetry, Python Instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) documents nested spans, attributes, and span status.
- [Prometheus Python Client, Histogram](https://prometheus.github.io/client_python/instrumenting/histogram/) describes observation and configurable bucket boundaries.

Verified on: 2026-12-28
