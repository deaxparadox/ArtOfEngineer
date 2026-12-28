<a id="topic-6-5-2"></a>
# 6.5.2 Structured logging

The Guide responder searches for “stream closed” and gets hundreds of hits. Healthy streams close too. Yesterday's proxy release wrote “read timed out” for the event we want. Today's release writes “upstream went quiet.” Searching for either sentence gives a different estimate of how often the problem happened. The incident needs a fact the query can recognize even when the prose changes.

## 6.5.2.1 Give the terminal event a stable shape

**Structured logging** records named fields that a program can read directly. At Guide's edge, the terminal stream observer emits one `question.finished` event per attempt it can classify. Its `outcome` states whether delivery was complete. Its `reason` gives the local condition behind that classification. A read timeout means the edge observed a gap waiting for upstream bytes. We still need the trace to explain why the upstream was quiet, as in [6.5.1](QA-6.5.1-logs-metrics-traces-and-correlation.md#topic-6-5-1).

Give `elapsed_ms` a numeric type so the same query can select all attempts above 4,000 milliseconds. Use a UTC timestamp, a common time reference, to make the event searchable by window. Measure duration at the observation boundary with a clock intended for elapsed-time measurements. The timestamp says when the observer wrote the event. The duration says how long the attempt took at that boundary. This example takes the duration and the trace ID from the observer as inputs.

Allow only approved operational fields and controlled reason values here. Prompts, excerpts, tokens, and raw provider error messages stay out of the event. The trace ID should come from tracing context approved by your boundary policy. JSON encoding makes a quoted value fit into one record. A sensitive value still needs to be excluded before encoding. For a type or meaning change, coordinate producers and consumers, for example by introducing a versioned event and migrating searches before retiring the old form.

## 6.5.2.2 Carry the fields through Python logging

Python's `logging` builds a `LogRecord` for each emitted event. The call below is a partial fragment from `log_finished`. Its two known reasons map to an outcome and a logging level, which expresses severity. A `proxy_read_timeout` yields `interrupted` at `WARNING`. A delivered final event yields `complete` at `INFO`. In this deliberately small vocabulary, an unrecognized reason raises a `KeyError`. In a service, classify unrecognized upstream failures into a controlled reason at the boundary where their outcome becomes known.

```python
logger.log(level, "Question finished", extra={"question": {
    "trace_id": trace_id,
    "outcome": outcome,
    "reason": reason,
    "elapsed_ms": elapsed_ms,
}})
```

The `extra` argument adds the `question` attribute to this record. The handler sends the record to its destination, and its formatter decides how the record appears. Our formatter reads the allowlisted members of `record.question` and writes a JSON object. The standard `StreamHandler` adds a newline after the object. One line now contains one parseable event, without any dependence on the wording `Question finished`.

## 6.5.2.3 Reproduce the responder's query

Use Python 3.13 and the standard library. Run `python code/6.5.2/structured_logging.py` from `docs/sde`. The complete example uses an in-memory stream, so the two event lines can be parsed before they are printed. The formatter is attached to a dedicated logger carrying this record shape. A root logger handling other kinds of records would need different formatting or event dispatch.

The first call classifies a 5,000-millisecond attempt as interrupted. The second records a completed 1,400-millisecond attempt. `splitlines()` gives one string per event, and `json.loads` parses each string into a dictionary. The query selects the first record by `outcome`, then checks the trace ID, numeric duration, severity, and exact field set. Only the event timestamps vary on each run.

Runnable file [structured_logging.py](code/6.5.2/structured_logging.py).

```python file=structured_logging.py
"""Emit and query two synthetic Guide terminal events."""
from datetime import UTC, datetime
import io
import json
import logging


class QuestionFormatter(logging.Formatter):
    def format(self, record):
        fields = record.question
        return json.dumps({
            "event": "question.finished",
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "service": "guide_edge",
            "level": record.levelname,
            "trace_id": fields["trace_id"],
            "outcome": fields["outcome"],
            "reason": fields["reason"],
            "elapsed_ms": fields["elapsed_ms"],
        })


def log_finished(logger, trace_id, reason, elapsed_ms):
    outcome, level = {
        "final_event_delivered": ("complete", logging.INFO),
        "proxy_read_timeout": ("interrupted", logging.WARNING),
    }[reason]
    logger.log(level, "Question finished", extra={"question": {
        "trace_id": trace_id,
        "outcome": outcome,
        "reason": reason,
        "elapsed_ms": elapsed_ms,
    }})


def main():
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(QuestionFormatter())
    logger = logging.Logger("guide.question", level=logging.INFO)
    logger.addHandler(handler)

    interrupted_id = "a" * 32
    log_finished(logger, interrupted_id, "proxy_read_timeout", 5_000)
    log_finished(logger, "b" * 32, "final_event_delivered", 1_400)

    lines = output.getvalue().splitlines()
    rows = [json.loads(line) for line in lines]
    interrupted = [row for row in rows if row["outcome"] == "interrupted"]
    assert len(rows) == 2 and len(interrupted) == 1
    record = interrupted[0]
    assert record["trace_id"] == interrupted_id
    assert record["elapsed_ms"] == 5_000 and record["level"] == "WARNING"
    assert set(record) == {
        "event", "time", "service", "level", "trace_id", "outcome",
        "reason", "elapsed_ms",
    }
    assert rows[1]["reason"] == "final_event_delivered"
    print(output.getvalue(), end="")


if __name__ == "__main__":
    main()
```

## 6.5.2.4 Try it when a rollout changes the field type

Half the edge replicas begin emitting `"elapsed_ms": "5000ms"`. The others still emit `"elapsed_ms": 5000`. Why can counts of interruptions look right while the slow-interruption search loses results?

Both writers still emit `"outcome": "interrupted"`, so the outcome filter keeps working. The duration comparison expects a number. Depending on the query engine, the string can be rejected or skipped. Preserve the numeric field and let the display layer add the unit. Add a fixture that parses records from both release versions and checks that a numeric threshold still selects the 5,000-millisecond attempt. Once the event shape is stable, we can decide what latency information to preserve even when individual records are unavailable. [6.5.3](QA-6.5.3-histograms-and-percentiles.md#topic-6-5-3) takes up that question.

## Sources

- [Python 3.13 Logging Reference](https://docs.python.org/3.13/library/logging.html#logging.Logger.debug) documents `LogRecord` attributes supplied through `extra`.
- [Python 3.13 Logging Cookbook](https://docs.python.org/3.13/howto/logging-cookbook.html#implementing-structured-logging) shows machine-readable logging with the standard library.
- [OpenTelemetry Logs Data Model](https://opentelemetry.io/docs/specs/otel/logs/data-model/#log-and-event-record-definition) defines event name, time, severity, and trace correlation fields.
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude) details sensitive fields to exclude and input handling for logs.

Verified on: 2026-12-28
