"""Check the agreement between Guide's local telemetry signals."""
import io
import json

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import Status, StatusCode
from prometheus_client import CollectorRegistry, Counter, Histogram
import sentry_sdk
from sentry_sdk.transport import Transport
import structlog


class LocalErrorTransport(Transport):
    def __init__(self):
        super().__init__()
        self.events = []

    def capture_envelope(self, envelope):
        event = envelope.get_event()
        if event is not None:
            self.events.append(event)


def finish_question(tracer, logger, terminal, duration, elapsed_seconds, error=None):
    with tracer.start_as_current_span("guide.question") as span:
        trace_id = f"{span.get_span_context().trace_id:032x}"
        result = "good" if error is None else "bad"
        terminal.labels(result=result).inc()
        span.set_attribute("guide.result", result)
        logger.bind(trace_id=trace_id).info(
            "question.finished", result=result, elapsed_ms=round(elapsed_seconds * 1000)
        )
        if error is None:
            duration.observe(elapsed_seconds)
        else:
            span.set_status(Status(StatusCode.ERROR))
            with sentry_sdk.isolation_scope() as scope:
                scope.set_context("guide", {"trace_id": trace_id})
                sentry_sdk.capture_exception(error)


def main():
    registry = CollectorRegistry()
    terminal = Counter(
        "guide_eligible_terminal_attempts_total", "Eligible terminal attempts",
        ["result"], registry=registry,
    )
    for result in ("good", "bad"):
        terminal.labels(result=result)
    duration = Histogram(
        "guide_success_duration_seconds", "Time to a successful terminal response",
        buckets=(1, 4, 8, 12), registry=registry,
    )

    output = io.StringIO()
    logger = structlog.wrap_logger(
        structlog.PrintLogger(file=output),
        processors=[structlog.processors.JSONRenderer()],
    )
    errors = LocalErrorTransport()
    provider = TracerProvider(sampler=ALWAYS_ON)
    tracer = provider.get_tracer("guide.question")
    client = sentry_sdk.Client(
        transport=errors, default_integrations=False, send_default_pii=False,
        include_local_variables=False, auto_session_tracking=False,
    )
    try:
        with sentry_sdk.isolation_scope() as scope:
            scope.set_client(client)
            finish_question(tracer, logger, terminal, duration, 1.4)
            try:
                raise TimeoutError("Synthetic stream idle timeout")
            except TimeoutError as error:
                finish_question(tracer, logger, terminal, duration, 5.0, error)
    finally:
        provider.shutdown()
        client.close()

    good, bad = [json.loads(line) for line in output.getvalue().splitlines()]
    assert good["result"] == "good" and good["elapsed_ms"] == 1400
    assert bad["result"] == "bad" and bad["elapsed_ms"] == 5000
    assert good["trace_id"] != bad["trace_id"]
    assert registry.get_sample_value(
        "guide_eligible_terminal_attempts_total", {"result": "good"}
    ) == 1
    assert registry.get_sample_value(
        "guide_eligible_terminal_attempts_total", {"result": "bad"}
    ) == 1
    assert registry.get_sample_value("guide_success_duration_seconds_count") == 1
    assert registry.get_sample_value(
        "guide_success_duration_seconds_bucket", {"le": "8.0"}
    ) == 1
    (event,) = errors.events
    assert event["exception"]["values"][-1]["type"] == "TimeoutError"
    assert event["contexts"]["guide"]["trace_id"] == bad["trace_id"]
    print("Two terminal attempts, one success in budget, one correlated exception.")


if __name__ == "__main__":
    main()
