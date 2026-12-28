<a id="topic-6-5-13"></a>
# 6.5.13 Python stack: logging/structlog, Prometheus, OTel, Sentry, Grafana/Loki

Guide has a terminal failure alert and a runbook. An engineer opens the Prometheus graph, finds the bad region, then opens a Sentry exception for a stream timeout. The exception has a stack trace, the sequence of calls that led to the error. Which request was it? Where are its stream events? The stack becomes useful when the tools agree on those relationships.

## 6.5.13.1 Make one terminal decision feed the appropriate signals

At the terminal boundary, Guide classifies each eligible attempt as `good` or `bad`. That decision increments a Prometheus counter once. A successful response also records its elapsed seconds in a histogram, including an eight-second boundary. The terminal event records the duration and outcome for individual investigation. These are measurements at the same boundary, and each preserves what its readers need.

Plain Python `logging` can produce the structured output we built in [6.5.2](QA-6.5.2-structured-logging.md#topic-6-5-2). **structlog** builds an event dictionary, binds fields such as the trace ID, and passes the event through processors, functions that enrich or render it. You can let it render JSON directly or integrate it with standard logging so framework and application events use the same handlers. In a service where several requests run concurrently, keep request context local to the active request. Binding to a new logger or explicitly scoping context variables avoids accidentally reusing the previous request's fields.

OTel supplies the active span context, including the trace ID. Take the ID from the span that was active at the event. A Sentry exception report can carry the same value in its diagnostic context so a responder can jump from a code-level error to the surrounding execution. Capturing a handled exception is an explicit choice here. An expected overload refusal still counts as a bad terminal attempt and can be investigated through logs even if no exception report is useful. Pick one owner for exception capture per path. Automatic framework integrations and manual capture can overlap.

## 6.5.13.2 Follow the data from the producer to the responder

```text
Prometheus client -> scrape endpoint -> Prometheus
Python JSON logs  -> log collector   -> Loki
OTel spans        -> OTel Collector  -> trace backend
Sentry SDK        -> error transport -> Sentry

Grafana queries configured data sources for the views.
```

Start in Grafana with Guide's terminal failure and traffic panels backed by Prometheus. Inspect queue age and scope by region. The log collector sends JSON lines to Loki, a log storage and query system. Give Loki stable stream labels, such as the application name and environment. Parse the JSON to filter the trace ID when you need one request, as in [6.5.4](QA-6.5.4-cardinality-cost.md#topic-6-5-4). Open that ID in the trace backend if the trace was retained. In a Sentry error view, use the exception type and release or stack information to investigate related failures. A trace may have been sampled out; a matching log still provides the terminal event.

Decide how a scrape sees all Python workers before deploying this model. A local registry is process-local. If a Gunicorn deployment sends successive scrapes to whichever worker answers, those samples can describe different counters. Expose each process through an appropriate collection design or configure the Python client's supported multiprocess mode and its lifecycle according to the deployment. Likewise, verify the actual captured fields before exporting diagnostics. A stack or exception message can contain sensitive data even when a log event uses an allowlist. Configure filtering at the SDK and collection boundary, then test it with a synthetic sensitive value.

## 6.5.13.3 Reproduce the signal contract in one process

The local fixture supplies one complete stream at 1.4 seconds and one synthetic exception after five seconds. This fragment inside `finish_question` takes the trace ID as an integer from the SDK. The format `032x` renders it as 32 hexadecimal characters padded with leading zeroes. That string is safe to copy consistently between the local signals.

```python
trace_id = f"{span.get_span_context().trace_id:032x}"
result = "good" if error is None else "bad"
terminal.labels(result=result).inc()
```

Then the function logs `question.finished` with that ID and updates the success histogram or records the exception. The bad attempt increments the bad counter while leaving the eight-second success bucket unchanged. The scoped exception context includes the ID of the bad event. The local transport intercepts Sentry's envelope, the container in which the SDK packages an event, and saves the event in memory. The test follows the bad ID through both records and checks the two counters and one histogram observation.

Run with Python 3.13 from `docs/sde`. This exercises the real Python libraries using in-memory logs, registry readings, an OTel span context, and a local error transport. It simulates the terminal calls and has no network exporter, metrics scraper, or storage backend.

```bash
python -m venv /tmp/guide-stack-venv
/tmp/guide-stack-venv/bin/python -m pip install \
  structlog==25.5.0 prometheus-client==0.23.1 \
  opentelemetry-sdk==1.39.1 sentry-sdk==2.47.0
/tmp/guide-stack-venv/bin/python code/6.5.13/guide_telemetry.py
```

Runnable file [guide_telemetry.py](code/6.5.13/guide_telemetry.py).

```python file=guide_telemetry.py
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
```

## 6.5.13.4 Try it when a failure produces more than one report

After enabling a web framework's Sentry integration, the same timed-out stream produces a hand-written error report and an automatic one on re-raise. The Prometheus counter rises once. Should the team compute the failure rate from Sentry or change the counter to match those reports?

The request still has one terminal bad outcome. Keep that meaning in the counter. Identify how the same exception reaches the two Sentry paths and configure one to capture it. Check one failing request through the normal entry point so the diagnosis still includes its trace ID and a single scoped report. Other failures, such as rejections before the app begins work, need terminal evidence even if they generate no exception.

At the start of this section, two users asked the same question and got different results. A good telemetry stack lets you measure how often that happens, follow an example to the point it failed, and check whether the next change improves the service people actually receive.

## Sources

- [structlog Standard Library Logging, 25.5.0](https://www.structlog.org/en/25.5.0/standard-library.html) documents JSON rendering and integration with standard handlers.
- [Prometheus Python Client, Counter](https://prometheus.github.io/client_python/instrumenting/counter/) documents counters and their behavior on restart.
- [Prometheus Python Client, Multiprocess Mode](https://prometheus.github.io/client_python/multiprocess/) describes process isolation, configuration, and limitations.
- [OpenTelemetry Python Instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/#traces) explains active spans and span context.
- [Sentry Python Options](https://docs.sentry.io/platforms/python/configuration/options/) documents error capture configuration, transport, and controls on captured fields.
- [Grafana Loki Data Source](https://grafana.com/docs/grafana/latest/datasources/loki/) covers using Loki logs in Grafana and links across configured sources.
- [Loki Log Queries](https://grafana.com/docs/loki/latest/query/log_queries/) describes stream selection and parsing JSON fields for filtering.

Verified on: 2026-12-28
