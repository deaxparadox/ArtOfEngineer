<a id="topic-6-5-8"></a>
# 6.5.8 OpenTelemetry

Guide can describe where a stream stopped, but the edge and search teams use different tracing libraries and export formats. When an operator moves from the edge trace to retrieval, the identifiers stop lining up. The teams need agreement on how to pass context with the request and how to send the resulting spans to a place that can query them.

## 6.5.8.1 Follow the request and follow the telemetry

**OpenTelemetry**, often shortened to **OTel**, provides specifications and tools for instrumenting and transporting telemetry. In Python, the **API** is what application or library code calls to start a span or record a measurement. The **software development kit**, or SDK, supplies the implementation and configuration that produce and export data. A **resource** describes the entity that produced the data, such as the service name. An **instrumentation scope** names the code that made the measurement, such as the `guide.search` module.

The request path carries context across the service boundary in a header. The telemetry path carries the finished spans. The two flows can have different failures.

```text
Guide edge --- request + traceparent ---> Guide search
  |                                            |
  +--------- finished span exports -----------+
                      |
                      v
        Collector receiver -> processor -> exporter
                                                |
                                          trace backend
```

The **OpenTelemetry Protocol**, or OTLP, defines how to encode and send the telemetry. A Collector is a separate process that can receive OTLP, process the signal by batching, filtering, or sampling it, and export it. The **backend** stores and serves queries over the received traces. If the edge and search spans both arrive with different trace IDs, examine request propagation first. If they share an ID locally but the backend only sees the edge span, examine the search process's export path, Collector decisions, and backend ingestion.

## 6.5.8.2 Pass the active context across a controlled boundary

The Python example gives each simulated service its own SDK `TracerProvider`, the object that supplies tracers and their shared configuration. An in-memory exporter collects each provider's completed spans for inspection. `SimpleSpanProcessor` forwards completed spans to its exporter synchronously, which is convenient for this local test. A deployment with a network exporter usually batches sending and monitors the exporter queue and its failures.

Inside the edge span, `inject` fills the dictionary that stands in for HTTP headers. The receiver's `extract` reads that dictionary into a context. When `start_as_current_span` is passed that context, it can create a child of the remote span. This is the two-line part of the example that performs the receiving side of the handoff.

```python
remote_context = propagator.extract(headers)
with tracer.start_as_current_span("guide.retrieve", context=remote_context) as span:
    span.set_attribute("guide.passage_count", 2)
```

Exiting the `with` block ends the span and restores the previous active span. On the first retrieval, the context contains the edge's trace ID and span ID. On the second, deliberately empty headers produce an empty context. Passing it explicitly keeps the test from inheriting the caller's active span just because both functions run in one process. The recorded outcomes let you verify the parent relationship and see how missing propagation looks even while export succeeds.

Set the edge's named event when first content is written. Record the terminal interruption as an outcome attribute and mark its span in error. The count of passages describes retrieval without putting their contents on the trace. Framework or client instrumentation can create standard spans automatically. Application code still needs to mark milestones like the final stream event that the framework cannot infer.

## 6.5.8.3 Run the propagation check

Use Python 3.13 with `opentelemetry-sdk==1.39.1`. From `docs/sde`, create a virtual environment, install the SDK with its dependencies, and run the saved file. The example sends no network traffic. The dictionary simulates a request boundary and the exporters retain spans in memory. It checks the trace ID, remote parent, service identity, and edge event and status.

```bash
python -m venv /tmp/guide-otel-venv
/tmp/guide-otel-venv/bin/python -m pip install opentelemetry-sdk==1.39.1
/tmp/guide-otel-venv/bin/python code/6.5.8/otel_trace.py
```

Runnable file [otel_trace.py](code/6.5.8/otel_trace.py).

```python file=otel_trace.py
"""Prove that trace context crosses a simulated service boundary."""
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import (
    TraceContextTextMapPropagator,
)


def build_provider(service_name):
    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource, sampler=ALWAYS_ON)
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider, exporter


def handle_retrieval(tracer, propagator, headers):
    remote_context = propagator.extract(headers)
    with tracer.start_as_current_span("guide.retrieve", context=remote_context) as span:
        span.set_attribute("guide.passage_count", 2)


def main():
    edge, edge_exporter = build_provider("guide-edge")
    search, search_exporter = build_provider("guide-search")
    propagator = TraceContextTextMapPropagator()
    edge_tracer = edge.get_tracer("guide.edge")
    search_tracer = search.get_tracer("guide.search")

    try:
        with edge_tracer.start_as_current_span("guide.question") as root:
            headers = {}
            propagator.inject(headers)
            handle_retrieval(search_tracer, propagator, headers)
            handle_retrieval(search_tracer, propagator, {})
            root.add_event("stream.first_content")
            root.set_attribute("guide.outcome", "interrupted")
            root.set_status(Status(StatusCode.ERROR))

        (question,) = edge_exporter.get_finished_spans()
        linked, independent = search_exporter.get_finished_spans()
        assert "traceparent" in headers
        assert linked.context.trace_id == question.context.trace_id
        assert linked.parent.span_id == question.context.span_id
        assert linked.parent.is_remote
        assert linked.resource.attributes["service.name"] == "guide-search"
        assert linked.attributes["guide.passage_count"] == 2
        assert independent.parent is None
        assert independent.context.trace_id != question.context.trace_id
        assert question.attributes["guide.outcome"] == "interrupted"
        assert question.status.status_code == StatusCode.ERROR
        assert [event.name for event in question.events] == ["stream.first_content"]
        print("Propagated retrieval shares its trace; missing header starts a new trace.")
    finally:
        edge.shutdown()
        search.shutdown()


if __name__ == "__main__":
    main()
```

## 6.5.8.4 Try it when the backend shows only the edge

The local check shows the retrieval span with the correct remote parent. In deployment the trace backend still shows only the edge span. Which evidence narrows the problem?

Look for the retrieval span leaving the SDK and arriving at the Collector. Compare accepted, dropped, and exported span counts and inspect a known trace through the same pipeline. A local parent check verifies request context. The backend problem can lie in delivery, filtering, or sampling after the request. Even a fully working trace pipeline may retain a subset of attempts. [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9) defines the independent counts needed to measure the promise to users.

## Sources

- [OpenTelemetry Python Instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/#traces) documents Python tracer setup, span lifetimes, attributes, events, and status.
- [OpenTelemetry Python In-Memory Span Exporter, v1.39.1](https://raw.githubusercontent.com/open-telemetry/opentelemetry-python/v1.39.1/opentelemetry-sdk/src/opentelemetry/sdk/trace/export/in_memory_span_exporter.py) documents the test exporter's retained spans and retrieval method.
- [OpenTelemetry Collector Architecture](https://opentelemetry.io/docs/collector/architecture/) explains receivers, processors, and exporters in signal pipelines.
- [OpenTelemetry Protocol Specification 1.12.0](https://opentelemetry.io/docs/specs/otlp/) defines encoding and transport between processes.

Verified on: 2026-12-28
