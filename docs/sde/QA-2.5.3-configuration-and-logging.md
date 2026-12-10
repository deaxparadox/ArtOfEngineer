<a id="topic-2-5-3"></a>

# 2.5.3 Configuration and logging

A deployment sets its debug flag to the string `false`, yet debugging turns on. A request stalls because its timeout was accepted as infinity. During investigation, each failure appears twice in the logs, the request identifier belongs to another request, and a diagnostic dump contains the model credential.

These failures connect two responsibilities. Configuration decides which behavior the process should use. Logging records selected evidence about what happened. Both need explicit interpretation, ownership, and limits; neither becomes reliable by reading arbitrary strings or printing entire objects.

**Scope:** [2.5.3 Configuration and logging](README.md#topic-2-5-3): startup snapshots, parsing/validation, precedence, secret handling, logger/handler/filter/formatter roles, propagation and levels, structured events, request context, exception policy, and operational delivery limits. Resource ownership and client lifetimes continue in [2.5.4](README.md#topic-2-5-4) and [2.5.5](README.md#topic-2-5-5).

**Prerequisites:** [2.5.1 Dependency boundaries](QA-2.5.1-project-structure-and-dependency-boundaries.md#topic-2-5-1), [2.5.2 Reproducible environments](QA-2.5.2-reproducible-environments.md#topic-2-5-2), [2.3.3 Timeouts and cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), and [2.4.1 Fixtures](QA-2.4.1-pytest-fixtures.md#topic-2-4-1). The concurrency test uses asyncio tasks; pytest-asyncio is not needed because a synchronous test owns asyncio.run.

**Setup:** CPython 3.13.11, pytest 9.0.2, Linux, standard-library runtime dependencies only. Save the complete project in a fresh scratch directory. All service scenarios and credential values used in tests are hypothetical. No provider or logging collector is contacted.

## 2.5.3.1 Convert deployment strings into an application contract

An environment variable is a named string available to the process. `bool("false")` is True because that string is nonempty; it does not parse an English boolean. Similarly, float accepts strings such as nan and inf, but a timeout policy usually needs a finite positive duration. Parsing a value and validating its meaning are separate operations.

Our application accepts four APP_ settings. Timeout defaults to five seconds and must be finite, greater than zero, and at most sixty. Log level defaults to INFO and must be a supported name. INCLUDE_LENGTHS defaults to false and accepts only true/false, ignoring case and surrounding whitespace. API_KEY must be present and nonblank. These are this application's rules, not defaults supplied by Python logging or any provider.

Begin with one independent parsing check. Run this block as a Python script; it separates a string's truth value from its interpreted setting and rejects the assumption that every float is a valid duration:

```python
import math

raw = " false "
assert bool(raw) is True
normalized = raw.strip().lower()
if normalized not in {"true", "false"}:
    raise ValueError("expected true or false")
enabled = normalized == "true"
assert enabled is False
parsed_timeout = float("nan")
assert not math.isfinite(parsed_timeout)
```

strip removes surrounding whitespace, lower normalizes the accepted spelling, and the explicit comparison produces the boolean the application wanted. float conversion succeeds for nan, which means “not a number”; isfinite supplies the additional check the timeout policy needs. The complete loader applies these decisions to each selected setting.

A **configuration snapshot** is the validated collection of values the application receives for this startup. Read it once at the composition boundary and pass it to the code that needs it. Repeated environment reads throughout request handling can produce inconsistent decisions and make tests depend on process-global state. Import-time reads can fail before the caller chooses its settings or logging policy.

We choose precedence explicitly: defaults are overridden by environment entries, which are overridden by an explicit mapping supplied by the caller. A supplied empty value is invalid where a value is required; it does not silently select a default. Missing and empty have different meanings. In this teaching application, APP_ is an owned namespace, so unknown APP_ names are rejected to expose typos.

```text
built-in defaults
       |
       v
environment snapshot
       |
       v
explicit overrides
       |
       v
parse -> validate -> immutable settings -> application
```

For APP_TIMEOUT_SECONDS="8" and an override of "2", the selected raw string is "2", conversion produces 2.0, and validation accepts it. An override of "nan" wins the same precedence rule but fails validation. Precedence does not make the selected value safe.

**Try it:** why is `env.get("APP_API_KEY") or "development-key"` a risky production rule?

**Answer:** it turns both absence and an explicitly empty value into a credential chosen by the program. A broken deployment may appear healthy while using an unintended identity. Reject missing required secrets; supply a deliberate test fixture in tests instead of a production fallback.

## 2.5.3.2 Expose effective configuration without exposing secrets

A frozen dataclass gives this snapshot named fields and rejects ordinary field reassignment. Its fields here are immutable scalar values; freezing an object containing a mutable dictionary would not recursively freeze that dictionary. API_KEY uses repr=False to keep it out of the generated representation.

That flag is a small guard, not a security boundary. The attribute remains accessible, and dataclass serialization, debugger inspection, or explicit logging can still reveal it. Never log the entire environment or settings object as a substitute for selecting useful public fields. Environment variables are a deployment input mechanism, not a secret vault; use appropriate secret provisioning, access control, and rotation for the environment you run.

Configuration errors below contain fixed descriptions without echoing rejected values. A malformed credential must not become an exception message containing the credential. If settings change at runtime, design an explicit validated replacement and update policy; this example has no live reload or credential-rotation mechanism. Changing deployment environment values does not automatically replace objects already constructed from an older snapshot.

## 2.5.3.3 Trace a log record through its gates

A **logger** is the named API that application code calls. A **LogRecord** carries an event's message, severity, time, and extra fields. A **handler** sends a record to a destination. A **formatter** converts it into output text. A **filter** can reject or enrich records before a handler emits them.

Use logger names following the package hierarchy, such as observed_app.service. The service creates a named logger at import but does not configure destinations. Application startup owns that decision. This avoids every imported module adding its own console handler.

```text
service logger -> effective level check -> LogRecord
                                             |
                                             v
                           parent handler level check
                                             |
                                             v
                              context filter -> formatter
                                             |
                                             v
                                          stream
```

The service first needs only a controlled event call. This partial fragment supplies a named field through extra; the startup handler and JSON formatter developed below decide whether and how it appears:

```python
# Partial fragment; destination setup is provided below.
logger = logging.getLogger("observed_app.service")
logger.info("generation_completed", extra={"output_chars": 5})
```

The number five is an illustrative field value, not a measured service result. extra adds attributes to the LogRecord; it does not automatically format them as JSON. Use custom field names that do not overwrite logging's reserved record attributes.

A child logger left at NOTSET inherits its effective level from an ancestor. Once a record passes its originating logger, propagation offers it to ancestor handlers; ancestor logger levels and logger filters are not reapplied as another gate. Handler thresholds still apply. This distinction explains why setting only a parent logger's level may not suppress a child explicitly configured at DEBUG.

Attaching handlers to both a child and a propagating ancestor can emit the same record twice. Our application owns the observed_app logger namespace, attaches one stream handler there, and sets propagate=False at that boundary. Children propagate to it, while the root logger and unrelated applications remain outside this setup. This is one deliberate policy, not a universal instruction to disable propagation in every library.

| Level | Intended meaning in this application |
| --- | --- |
| DEBUG | Detailed selected diagnostics, still subject to privacy rules |
| INFO | Normal completed operations and startup milestones |
| WARNING | A handled expected failure worth investigation |
| ERROR | An operation/startup failure requiring attention |
| CRITICAL | A failure preventing continued useful operation |

A level is a signal to operators, not a guarantee about retries or user-visible recovery. Logging a timeout does not handle it: the service below records the event and re-raises it for its caller's policy.

## 2.5.3.4 Define a small event schema and its privacy boundary

A **structured event** has named fields that tooling can parse. We will emit one JSON object per line with UTC time, level, logger, event name, and request_id. Controlled optional fields include duration_ms, output_chars, and error_code. An **allowlist** selects fields permitted in this output rather than serializing every attribute attached to the record.

For a successful call, the event is generation_completed and duration_ms measures elapsed local time using perf_counter, a clock intended for elapsed intervals. The timestamp describes wall-clock time; it is not used to measure the interval. Length reporting is explicitly configurable, because even metadata can reveal workload information. No prompt, answer text, API key, arbitrary exception text, or traceback enters these example events.

The formatter still includes the message as event. Therefore call sites must supply controlled event names; an allowlist of extra fields does not sanitize a secret placed in the message itself. JSON escapes a newline within a string so it does not become a second physical record in this format, but JSON encoding is not redaction.

Ordinary `logger.info("completed %s", identifier)` defers message interpolation until formatting; an f-string evaluates immediately. Expensive arguments are still evaluated before either logging call, so guard expensive diagnostic construction with isEnabledFor when warranted. Prefer structured controlled fields over building large prose messages that operators must parse later.

For exceptions, logger.exception inside an exception handler includes traceback information. That can be valuable in an appropriate protected diagnostic channel, but exception messages and stack content can contain sensitive data. Our timeout event uses the controlled code timeout; the original exception still propagates. Decide which layer records the operational failure so the same incident is not repeatedly logged with duplicate stack traces at every layer.

## 2.5.3.5 Bind request identity to execution context

A module-global current_request_id fails under concurrency: request B can overwrite the value while request A is suspended. A ContextVar stores a value in the current execution context. asyncio tasks inherit context when created and can bind their own values without overwriting a sibling's binding.

Our request_scope context manager sets an identifier, retains the returned token, and resets that token in finally. Reset restores the previous binding, including for nested scopes and exceptions. It is more precise than always assigning the default at exit.

The filter reads context while this synchronous stream handler processes the record. If a future design queues records for another thread, capture request fields before the record crosses that boundary; a listener thread cannot be expected to reconstruct the caller's task-local context. Context does not automatically cross network or process boundaries either.

A validated identifier is still not authentication or proof of privacy. The demo restricts syntax and length to keep records bounded, but real request IDs should be generated or accepted according to a deliberate trust policy. Never use user email addresses or bearer tokens merely because they fit the allowed syntax.

## 2.5.3.6 Complete runnable project

Create these files in a scratch directory. Empty __init__.py makes observed_app a regular package. Run from the project root; no packaging or public installation is needed for this experiment.

```text
config-log-demo/
  observed_app/
    __init__.py
    settings.py
    log_setup.py
    service.py
    demo.py
  test_settings.py
  test_logging.py
```

```python file=observed_app/__init__.py
"""Configuration and logging teaching application."""
```

```python file=observed_app/settings.py
from dataclasses import dataclass, field
import math
from collections.abc import Mapping


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Settings:
    timeout_seconds: float
    log_level: str
    include_lengths: bool
    api_key: str = field(repr=False)


def load_settings(environment: Mapping[str, str], overrides=None) -> Settings:
    raw = {"APP_TIMEOUT_SECONDS": "5", "APP_LOG_LEVEL": "INFO",
           "APP_INCLUDE_LENGTHS": "false"}
    raw.update({key: value for key, value in environment.items() if key.startswith("APP_")})
    raw.update(overrides or {})
    known = {"APP_TIMEOUT_SECONDS", "APP_LOG_LEVEL", "APP_INCLUDE_LENGTHS", "APP_API_KEY"}
    if set(raw) - known:
        raise ConfigError("unknown APP_ setting")
    try:
        timeout = float(raw["APP_TIMEOUT_SECONDS"])
    except ValueError:
        raise ConfigError("APP_TIMEOUT_SECONDS must be numeric") from None
    if not math.isfinite(timeout) or not 0 < timeout <= 60:
        raise ConfigError("APP_TIMEOUT_SECONDS must be finite and in (0, 60]")
    level = raw["APP_LOG_LEVEL"].strip().upper()
    if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ConfigError("APP_LOG_LEVEL is unsupported")
    flag = raw["APP_INCLUDE_LENGTHS"].strip().lower()
    if flag not in {"true", "false"}:
        raise ConfigError("APP_INCLUDE_LENGTHS must be true or false")
    key = raw.get("APP_API_KEY", "")
    if not key.strip():
        raise ConfigError("APP_API_KEY is required")
    return Settings(timeout, level, flag == "true", key)
```

The loader accepts string mappings, matching the environment interface. Passing arbitrary typed Python values is outside that contract. It copies entries into its own raw dictionary rather than retaining a mutable mapping to consult later. The API key is preserved exactly after the nonblank check; credentials should not be silently rewritten by indiscriminate trimming.

```python file=observed_app/log_setup.py
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
import json
import logging
import re

request_id = ContextVar("request_id", default="-")


@contextmanager
def request_scope(identifier):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", identifier):
        raise ValueError("invalid request identifier")
    token = request_id.set(identifier)
    try:
        yield
    finally:
        request_id.reset(token)


class RequestContext(logging.Filter):
    def filter(self, record):
        record.request_id = request_id.get()
        return True


class JsonEvents(logging.Formatter):
    def format(self, record):
        event = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            "request_id": getattr(record, "request_id", "-"),
        }
        for name in ("duration_ms", "output_chars", "error_code"):
            if hasattr(record, name):
                event[name] = getattr(record, name)
        return json.dumps(event, allow_nan=False)


def configure_logging(level, stream):
    logger = logging.getLogger("observed_app")
    logger.setLevel(level)
    logger.propagate = False
    for old in tuple(logger.handlers):
        logger.removeHandler(old)
        old.close()
    handler = logging.StreamHandler(stream)
    handler.setLevel(level)
    handler.addFilter(RequestContext())
    handler.setFormatter(JsonEvents())
    logger.addHandler(handler)
    return logger
```

configure_logging replaces handlers on the namespace this application owns. Calling it twice at startup does not accumulate handlers. Do not apply it to a shared namespace that another framework owns, or reconfigure it concurrently with active requests. It closes detached handlers; the stream itself is caller-owned, since StreamHandler.close does not close the supplied stream.

The handler also has a threshold, so a child explicitly set to DEBUG cannot bypass an INFO output threshold. This does not reset arbitrary child filters, disabled flags, or handlers installed elsewhere. Establish a coherent policy with your actual server's logging setup. dictConfig is an alternative for a larger declarative setup; consider its disable_existing_loggers behavior, and treat configuration capable of constructing Python objects as trusted input, not a user-editable request payload.

```python file=observed_app/service.py
import asyncio
import logging
from time import perf_counter

logger = logging.getLogger(__name__)


async def summarize(text, generate, settings):
    started = perf_counter()
    try:
        async with asyncio.timeout(settings.timeout_seconds):
            answer = await generate(text)
    except TimeoutError:
        logger.warning("generation_failed", extra={
            "error_code": "timeout",
            "duration_ms": round((perf_counter() - started) * 1000, 3),
        })
        raise
    fields = {"duration_ms": round((perf_counter() - started) * 1000, 3)}
    if settings.include_lengths:
        fields["output_chars"] = len(answer)
    logger.info("generation_completed", extra=fields)
    return answer
```

This helper measures local generation duration and wraps the injected async operation in an asyncio timeout. A built-in TimeoutError raised by the operation is reported with the same broad timeout code as expiration of the wrapper; the code does not distinguish their provenance. External cancellation propagates separately, and the earlier timeout lesson explains why cancellation is cooperative rather than a hard execution deadline. The generator contract here returns a string.

```python file=observed_app/demo.py
import asyncio
import logging
import os
import sys
from observed_app.log_setup import configure_logging, request_scope
from observed_app.service import summarize
from observed_app.settings import ConfigError, load_settings


def main():
    configure_logging("INFO", sys.stderr)
    try:
        settings = load_settings(dict(os.environ))
    except ConfigError:
        logging.getLogger("observed_app.startup").error("configuration_invalid")
        return 2
    configure_logging(settings.log_level, sys.stderr)

    async def fixed_result(text):
        return "brief"

    with request_scope("demo-request"):
        answer = asyncio.run(summarize("private input", fixed_result, settings))
    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

The composition boundary snapshots os.environ, validates settings before serving work, and selects the effective log threshold. The API key demonstrates required-secret handling but is deliberately unused by the local generator. Neither API calls nor secret-manager behavior is claimed. The logger is configured first with a safe baseline so a startup failure can emit a controlled event without dumping the rejected settings.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
APP_API_KEY=demo-not-a-secret .venv/bin/python -m observed_app.demo
```

Expected standard output is brief. Standard error contains one JSON generation_completed event with request_id demo-request and no output_chars unless lengths are enabled. Timestamp and duration vary; they are measured fields, not fixed expected numbers. The shell value above is a public test fixture, not a recommendation to put a real credential into command history. Without a valid API key, startup emits configuration_invalid and exits two.

## 2.5.3.7 Focused verification

Save the following test files in the project root. Configuration cases vary independent invalid inputs; logging tests inspect actual formatted output, not merely mock calls. The logging fixture restores the namespace state after each test so the tests do not accumulate handlers or alter the root logger.

```python file=test_settings.py
from dataclasses import FrozenInstanceError
import pytest
from observed_app.settings import ConfigError, load_settings


def test_defaults_and_secret_representation():
    settings = load_settings({"APP_API_KEY": "private-fixture"})
    assert (settings.timeout_seconds, settings.log_level, settings.include_lengths) == (5, "INFO", False)
    assert "private-fixture" not in repr(settings)
    with pytest.raises(FrozenInstanceError):
        settings.log_level = "DEBUG"


def test_explicit_precedence_and_snapshot():
    source = {"APP_API_KEY": "fixture", "APP_TIMEOUT_SECONDS": "8"}
    settings = load_settings(source, {"APP_TIMEOUT_SECONDS": "2"})
    source["APP_TIMEOUT_SECONDS"] = "20"
    assert settings.timeout_seconds == 2


@pytest.mark.parametrize("raw, expected", [("false", False), (" TRUE ", True)])
def test_boolean_parsing(raw, expected):
    assert load_settings({"APP_API_KEY": "fixture", "APP_INCLUDE_LENGTHS": raw}).include_lengths is expected


@pytest.mark.parametrize("raw", ["0", "-1", "nan", "inf", "text", "61"])
def test_timeout_validation_does_not_echo_value(raw):
    with pytest.raises(ConfigError, match="APP_TIMEOUT_SECONDS"):
        load_settings({"APP_API_KEY": "fixture", "APP_TIMEOUT_SECONDS": raw})


@pytest.mark.parametrize("source", [{}, {"APP_API_KEY": "  "}])
def test_missing_or_empty_secret(source):
    with pytest.raises(ConfigError, match="required"):
        load_settings(source)


@pytest.mark.parametrize("field, value", [
    ("APP_INCLUDE_LENGTHS", "yes"), ("APP_LOG_LEVEL", "LOUD"), ("APP_TIMOUT_SECONDS", "2"),
])
def test_invalid_setting_rejected(field, value):
    with pytest.raises(ConfigError):
        load_settings({"APP_API_KEY": "fixture", field: value})
```

```python file=test_logging.py
import asyncio
import io
import json
import logging
import pytest
from observed_app.log_setup import configure_logging, request_id, request_scope
from observed_app.service import summarize
from observed_app.settings import load_settings


@pytest.fixture
def output():
    logger = logging.getLogger("observed_app")
    old_handlers, old_level, old_propagate = list(logger.handlers), logger.level, logger.propagate
    for handler in old_handlers:
        logger.removeHandler(handler)
    stream = io.StringIO()
    configure_logging("INFO", stream)
    try:
        yield stream
    finally:
        for handler in tuple(logger.handlers):
            logger.removeHandler(handler)
            handler.close()
        for handler in old_handlers:
            logger.addHandler(handler)
        logger.setLevel(old_level)
        logger.propagate = old_propagate


def records(stream):
    return [json.loads(line) for line in stream.getvalue().splitlines()]


def test_success_fields_without_private_content(output):
    settings = load_settings({"APP_API_KEY": "private-key", "APP_INCLUDE_LENGTHS": "true"})
    async def generate(text):
        return "private answer"
    with request_scope("request-a"):
        assert asyncio.run(summarize("private prompt", generate, settings)) == "private answer"
    event, = records(output)
    assert event["event"] == "generation_completed"
    assert event["request_id"] == "request-a"
    assert event["output_chars"] == len("private answer")
    assert event["duration_ms"] >= 0
    assert not any(value in output.getvalue() for value in ("private-key", "private prompt", "private answer"))
    assert request_id.get() == "-"


def test_default_length_omission_and_extra_allowlist(output):
    settings = load_settings({"APP_API_KEY": "fixture"})
    async def generate(text):
        return "brief"
    asyncio.run(summarize("input", generate, settings))
    logging.getLogger("observed_app.service").info("controlled_event", extra={"api_key": "secret"})
    assert "output_chars" not in records(output)[0]
    assert "secret" not in output.getvalue()


def test_timeout_logs_code_without_exception_text(output):
    settings = load_settings({"APP_API_KEY": "fixture"})
    failure = TimeoutError("sensitive provider payload")
    async def generate(text):
        raise failure
    with pytest.raises(TimeoutError) as caught:
        asyncio.run(summarize("input", generate, settings))
    assert caught.value is failure
    event, = records(output)
    assert (event["level"], event["error_code"]) == ("WARNING", "timeout")
    assert "sensitive provider payload" not in output.getvalue()


def test_reconfiguration_emits_once_and_leaves_root_alone(output):
    root_handlers = list(logging.getLogger().handlers)
    configure_logging("INFO", output)
    configure_logging("INFO", output)
    logging.getLogger("observed_app.service").info("once")
    assert len(records(output)) == 1
    assert logging.getLogger().handlers == root_handlers


def test_handler_threshold_blocks_explicit_child_debug(output):
    logger = logging.getLogger("observed_app.threshold_probe")
    previous = logger.level
    try:
        logger.setLevel("DEBUG")
        logger.debug("hidden")
        logger.info("visible")
        assert [event["event"] for event in records(output)] == ["visible"]
    finally:
        logger.setLevel(previous)


def test_nested_scope_restores_after_exception():
    with request_scope("outer"):
        with pytest.raises(RuntimeError):
            with request_scope("inner"):
                assert request_id.get() == "inner"
                raise RuntimeError("interrupt")
        assert request_id.get() == "outer"
    assert request_id.get() == "-"


def test_concurrent_requests_keep_separate_context(output):
    async def scenario():
        first_ready, second_ready = asyncio.Event(), asyncio.Event()
        async def operation(identifier, own_ready, other_ready):
            with request_scope(identifier):
                own_ready.set()
                async with asyncio.timeout(2):
                    await other_ready.wait()
                logging.getLogger("observed_app.service").info("request_checked")
        async with asyncio.TaskGroup() as group:
            group.create_task(operation("request-a", first_ready, second_ready))
            group.create_task(operation("request-b", second_ready, first_ready))
        assert request_id.get() == "-"
    asyncio.run(scenario())
    assert sorted(event["request_id"] for event in records(output)) == ["request-a", "request-b"]
```

The concurrent test uses a handshake: each task signals readiness and waits until the other has also entered its scope. Both bindings coexist before records are emitted. It checks identities without assuming output order or sleeping for an arbitrary scheduling interval. Its timeout is a guard for a broken test, not a latency measurement.

Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q`. Expected result: twenty-two passing cases, fifteen configuration cases and seven logging/context cases. The timeout test controls a dependency's TimeoutError; it does not claim to have measured the wrapper's expiration timing.

## 2.5.3.8 Plan for the logging system's own failure modes

A stream handler performs work synchronously. Slow destinations can delay request handling, including an event-loop thread. QueueHandler and QueueListener can move output work to a listener thread, but a bounded queue needs an explicit overflow policy, shutdown needs draining/settlement, and request context must be attached before enqueueing. An unbounded queue trades immediate rejection for potentially unbounded memory. No queue policy is implemented here.

A successful logger call is not proof of durable delivery. Output can fail, a process can terminate before buffers are collected, or a collector can discard records. Logging's error-handling behavior is not an end-to-end acknowledgment protocol. Security audit events requiring stronger delivery guarantees need an explicit design beyond best-effort request diagnostics.

Set retention, access controls, collection health checks, and useful volume limits for the real deployment. Avoid high-volume logging of every generated token; its cost, sensitive content, and noise can outweigh its diagnostic value. Logs explain individual events, metrics aggregate behavior, and traces connect operations across boundaries; a request_id helps correlation but does not implement distributed tracing.

**Independent exercise:** an operator raises a child logger to DEBUG, a parent logger remains at INFO, and a parent handler stays at NOTSET. Why might debug records appear? A proposed repair serializes the entire settings object and exception into every event. Explain both problems and a useful correction.

**Solution:** the child passes its own DEBUG gate and propagated records go directly to ancestor handlers; the parent's logger level is not reapplied. Set the output handler threshold as part of the intended policy. Serializing settings and exceptions can reveal credentials or private payloads regardless of log level. Emit selected safe effective settings, controlled event/error codes, bounded context, and protected diagnostics where needed. Test the formatted output, not just that logger.info was invoked.

Configuration is a contract you validate before work begins; logs are evidence you select while work happens. Keep both explicit and bounded, and the system becomes easier to investigate without making its diagnostics another source of failure.

## Sources

- Python Software Foundation, [Python 3.13: logging](https://docs.python.org/3.13/library/logging.html) and [StreamHandler](https://docs.python.org/3.13/library/logging.handlers.html#logging.StreamHandler). Support logger/handler levels, propagation, filters, formatters, exception logging, message formatting, and stream-handler semantics used here.
- Python Software Foundation, [Python 3.13: Logging Cookbook](https://docs.python.org/3.13/howto/logging-cookbook.html) and [logging.config](https://docs.python.org/3.13/library/logging.config.html). Support contextual/queued logging, configuration ownership, and the trust requirements of object-constructing configuration.
- Python Software Foundation, [Python 3.13: contextvars](https://docs.python.org/3.13/library/contextvars.html). Supports per-context bindings, token reset, and native asyncio support. Concurrent isolation is additionally tested in the example.
- Python Software Foundation, [Python 3.13: os.environ](https://docs.python.org/3.13/library/os.html#os.environ) and [dataclasses.field](https://docs.python.org/3.13/library/dataclasses.html#dataclasses.field). Support environment string mappings and generated-representation controls; configuration validation and secret-handling policy are application choices, not automatic security guarantees.

Verification: executed on Linux with CPython 3.13.11 and pytest 9.0.2, with unrelated plugin auto-loading disabled. All 22 project cases passed and collection confirmed 15 configuration plus 7 logging/context cases. The independent parsing block passed. Four fresh-process probes checked successful startup, missing-secret rejection, invalid-timeout rejection without secret disclosure, and quiet imports without configuration. All 7 primary source URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Queued logging, external collectors, durable delivery, secret-manager integration/rotation, and real-provider behavior were not tested. The timeout test exercises a controlled dependency error, not a measurement of wrapper-expiration timing.

Verified on: 2026-12-10
