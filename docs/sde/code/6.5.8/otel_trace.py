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
