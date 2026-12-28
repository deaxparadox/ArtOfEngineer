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
