<a id="topic-2-4-4"></a>

# 2.4.4 pytest-asyncio

A synchronous test calls an async client method and compares its result with a string. The result is a coroutine object. Adding asyncio.run seems to help, until a shared client was created on a different event loop. Meanwhile, another test starts a background task, passes its assertion, and leaves the task waiting forever.

These are ownership problems. Someone must run the test coroutine, keep its resources on compatible loops, and finish work the test starts. pytest-asyncio connects pytest's fixture lifecycle to asyncio execution; application-specific cleanup and meaningful synchronization remain our responsibility.

**Scope:** [2.4.4 pytest-asyncio](README.md#topic-2-4-4): plugin loading, strict/auto modes, async tests and fixtures, fixture caching versus loop scope, deterministic coordination, cancellation/teardown, and diagnostics. Broader test strategy belongs to [2.4.5](README.md#topic-2-4-5).

**Prerequisites:** [2.3.1 Event loop and coroutines](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), [2.3.2 Tasks and TaskGroup](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2), [2.3.3 Timeouts and cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), [2.4.1 Fixtures](QA-2.4.1-pytest-fixtures.md#topic-2-4-1), and [2.4.3 Mocking](QA-2.4.3-mocking.md#topic-2-4-3). A loop runs coroutines and callbacks; a fixture establishes a dependency and its cleanup boundary.

**Setup:** CPython 3.13.11, pytest 9.0.2, pytest-asyncio 1.5.0, Linux. These are tested pins, not a claim about whichever version is newest when you read this. All scenarios are hypothetical and local; no model service, HTTP server, database, alternate event-loop implementation, or parallel test runner is used.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2 pytest-asyncio==1.5.0
```

The verification commands disable unrelated entry-point plugin auto-loading and explicitly load this plugin with `-p pytest_asyncio.plugin`. Without that explicit load, disabling auto-loading would also exclude pytest-asyncio. With ordinary auto-loading enabled, an installed plugin is normally discovered automatically; do not explicitly load it a second time under another name.

## 2.4.4.1 Let the runner await the test

Calling an async function creates a coroutine; it does not produce the function's eventual return value. A synchronous test can intentionally own an asyncio.run call, as the mocking lesson did. But an async test needs a runner that awaits it. Merely changing def to async def does not teach core pytest how to execute arbitrary async code.

Save this independent guided module as `test_title.py`:

```python
import asyncio
import pytest


async def title():
    loop = asyncio.get_running_loop()
    result = loop.create_future()
    loop.call_soon(result.set_result, "Backend notes")
    return await result


@pytest.mark.asyncio
async def test_title():
    assert await title() == "Backend notes"
```

The test first enters a running loop supplied by the plugin. title creates a pending Future, schedules a callback to fill it, and suspends while awaiting it. The loop executes the callback, the Future becomes ready with Backend notes, and the test resumes to compare that string. This is an actual handoff, not an await of an immediately available constant.

Run it from the scratch directory containing the module:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
  -p pytest_asyncio.plugin --asyncio-mode=strict \
  -o asyncio_default_fixture_loop_scope=function \
  -o asyncio_default_test_loop_scope=function -q test_title.py
```

Expected result: one passing case. The explicit asyncio marker identifies the test in strict mode. Do not call asyncio.run inside this async test: the test already has a running event loop, so nesting another top-level runner in that thread is invalid. Await the coroutine instead.

**Try it:** remove await before title but keep the string comparison. Does the plugin automatically await every coroutine expression inside your test?

**Answer:** no. It runs the test coroutine; you still own the await expressions inside it. The comparison sees a coroutine object and fails, and an unclosed, never-awaited coroutine can produce a warning. Changing the test runner cannot repair that missing operation.

## 2.4.4.2 Choose discovery ownership explicitly

**Strict mode** requires asyncio-marked tests and `@pytest_asyncio.fixture` for async fixtures managed by this plugin. This leaves unclaimed async code available to another async framework's plugin. **Auto mode** also claims unmarked async test functions and async fixtures written with `@pytest.fixture`. It is convenient when asyncio is the suite's only async framework.

Use strict mode throughout this lesson so ownership is visible at the point of definition. Do not infer that an unmarked test has been executed just because collection found its name. With this pinned pytest/plugin pair and no other async plugin, the appendix checks that an unmarked async test fails under strict mode and runs under auto mode. Exact diagnostics and handling of incorrectly decorated fixtures can change across versions, so use the intended decorator rather than depending on a warning being tolerated.

A common project-level marker is `pytestmark = pytest.mark.asyncio`, but it applies to the module's tests. Avoid accidentally marking ordinary synchronous tests. Use the marker on individual async tests or keep homogeneous async modules.

The complete project uses pytest.ini to state the mode and default scopes once. Command-line options can override configuration, so inspect the actual invocation when local and continuous-integration results differ.

## 2.4.4.3 Separate resource lifetime from loop lifetime

A **fixture caching scope** determines how long pytest reuses its value. A **loop scope** chooses the loop that executes an async fixture or test. They answer different questions.

Suppose an async client records its creating loop. A module-scoped fixture creates it once, but tests use separate function loops. The client remains the same object; each test has a different execution environment. A real client may contain transports (objects managing underlying connections), pending Futures, or tasks tied to its original loop. Broad caching alone does not make cross-loop use valid.

For a shared module client, make both decisions explicit:

```python
# Partial declaration; the complete fixture appears below.
@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def shared_client():
    ...

# Each consumer also needs the intended execution loop.
@pytest.mark.asyncio(loop_scope="module")
async def test_shared_client(shared_client):
    ...
```

The fixture's loop scope must be at least as broad as its caching scope. A function-scoped fixture may be recreated for every test within a module loop. A module-scoped async fixture cannot require its execution loop to expire after each individual test. Even compatible scopes do not make mutable resource state independent; shared clients can still share caches or transactions.

```text
module loop
  |
  +--> setup shared client
  +--> test A uses client
  +--> test B uses client
  +--> teardown shared client
```

The diagram shows sequential test execution in a common loop. pytest-asyncio does not make separate tests run concurrently merely because they are async. To test overlapping operations, schedule them within a test and coordinate them explicitly. External parallel runners introduce additional process and isolation decisions beyond this example.

For most independent tests, function-scoped resources on function loops are simpler. In 1.5.0, fixture-loop defaults have version-sensitive behavior, including a fixture-scope configuration value. We avoid depending on an unset default: both default options are set to function, and the shared fixture and its consumers explicitly override loop_scope. Old recipes that override the removed event_loop fixture are not this lesson's API.

**Try it:** would changing only shared_client's caching scope to module make its function loop configuration valid?

**Answer:** no. Its resource would outlive the execution scope chosen for setup and teardown. Choose a sufficiently broad fixture loop, then ensure loop-bound consumers use the compatible loop too. Prefer keeping the resource narrow if sharing has no demonstrated benefit.

## 2.4.4.4 Use a handshake instead of guessing how long work takes

A test starts a background stream reader and sleeps for 0.01 seconds, hoping the reader is now waiting for data. That is a scheduling guess. A slow machine can violate it; a faster machine cannot tell you which state actually occurred.

An asyncio.Event is a one-way signal: set makes it ready; wait suspends until it is ready. Our controlled reader sets ready before waiting for permission to produce a token. The test awaits ready, checks that no token exists, and sets release. It then awaits the task to observe completion.

```text
reader: set ready -> wait release -> append token -> close
                    ^
                    |
test:   wait ready -> check empty -> set release -> await task
```

There are two signals because startup and release are different facts. A finally block sets closed on normal completion or cancellation. A small timeout around a handshake detects a broken test or implementation; it is a diagnostic guard, not an assertion about real service latency or a guarantee of immediate termination. The code must still cooperate with cancellation. Blocking the loop thread could prevent an in-loop timeout from firing at all.

The fixture starts and owns the task. Its try/finally begins before awaiting startup, so a startup error does not bypass cleanup. Teardown requests cancellation if needed and awaits settlement. It suppresses only the expected CancelledError from its owned task; a different task failure should remain visible.

## 2.4.4.5 Complete runnable project

Create the files below in a new scratch project and place the prepared .venv there, or use its absolute executable path. The loop-bound client is a teaching fake: it models affinity, closure, and callback delivery. It is not an HTTP SDK and does not claim all real clients expose the same checks.

```text
async-tests/
  pytest.ini
  local_client.py
  conftest.py
  test_client.py
  test_shared.py
```

```ini file=pytest.ini
[pytest]
asyncio_mode = strict
asyncio_default_fixture_loop_scope = function
asyncio_default_test_loop_scope = function
asyncio_debug = true
addopts = -ra
```

```python file=local_client.py
import asyncio


class LocalClient:
    def __init__(self):
        self.loop = asyncio.get_running_loop()
        self.closed = False

    def check(self):
        if asyncio.get_running_loop() is not self.loop:
            raise RuntimeError("client used on another loop")
        if self.closed:
            raise RuntimeError("client is closed")

    async def read(self, text):
        self.check()
        result = self.loop.create_future()

        def deliver():
            if not result.done():
                result.set_result(text.upper())

        self.loop.call_soon(deliver)
        return await result

    async def aclose(self):
        self.check()
        await asyncio.sleep(0)
        self.closed = True
```

read performs its affinity/closed checks before scheduling delivery. deliver checks done because a caller could cancel the awaiting task before the callback runs; it must not fill a cancelled Future. This local implementation has no transport operation remaining after cancellation. A real request might continue remotely, as the earlier cancellation lesson explains.

```python file=conftest.py
import asyncio
from contextlib import suppress
from types import SimpleNamespace
import pytest_asyncio
from local_client import LocalClient


@pytest_asyncio.fixture
async def client():
    resource = LocalClient()
    try:
        yield resource
    finally:
        if not resource.closed:
            await resource.aclose()


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def shared_client():
    resource = LocalClient()
    try:
        yield resource
    finally:
        await resource.aclose()


@pytest_asyncio.fixture
async def reader():
    ready = asyncio.Event()
    release = asyncio.Event()
    closed = asyncio.Event()
    tokens = []

    async def run():
        try:
            ready.set()
            await release.wait()
            tokens.append("brief")
        finally:
            closed.set()

    task = asyncio.create_task(run(), name="controlled-reader")
    try:
        async with asyncio.timeout(2):
            await ready.wait()
        yield SimpleNamespace(task=task, release=release,
                              closed=closed, tokens=tokens)
    finally:
        if not task.done():
            task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        assert closed.is_set()
```

SimpleNamespace merely groups named fields without a custom class. The reader's output list starts empty; release is initially unset; startup sets ready; the fixture yields only after that handshake. If a test fails while the task waits, pytest resumes the fixture's finally, cancels the waiting task, and waits for its own finally to set closed. If a test already awaited normal completion, teardown awaits that completed task without cancelling it.

The two-second timeout is an illustrative failure guard. Its duration is not measured service performance. More complex owners must define startup failure propagation and shutdown policy deliberately; do not copy this tiny reader into a production supervisor without accounting for noncooperative work and repeated cancellation.

```python file=test_client.py
import asyncio
import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("text, expected", [
    ("notes", "NOTES"), ("", ""), ("a b", "A B"),
])
async def test_read(client, text, expected):
    assert client.loop is asyncio.get_running_loop()
    assert await client.read(text) == expected


@pytest.mark.asyncio
async def test_closed_client_rejects_reads(client):
    await client.aclose()
    with pytest.raises(RuntimeError, match="closed"):
        await client.read("notes")


@pytest.mark.asyncio
async def test_reader_waits_for_release(reader):
    assert reader.tokens == []
    assert not reader.task.done()
    reader.release.set()
    async with asyncio.timeout(2):
        await reader.task
    assert reader.tokens == ["brief"]
    assert reader.closed.is_set()


@pytest.mark.asyncio
async def test_reader_can_be_cancelled(reader):
    assert reader.tokens == []
    reader.task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await reader.task
    assert reader.task.cancelled()
    assert reader.closed.is_set()
    assert reader.tokens == []
```

```python file=test_shared.py
import asyncio
import pytest

pytestmark = pytest.mark.asyncio(loop_scope="module")


async def test_first_consumer(shared_client):
    assert shared_client.loop is asyncio.get_running_loop()
    assert await shared_client.read("one") == "ONE"


async def test_second_consumer(shared_client):
    assert shared_client.loop is asyncio.get_running_loop()
    assert await shared_client.read("two") == "TWO"
```

Neither shared test depends on running first or on another test's mutations. The cache guarantees fixture reuse, and both tests verify that their current loop matches the client's creating loop. Their uppercase assertions still check useful behavior rather than loop identity alone.

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest \
  -p pytest_asyncio.plugin -q
```

Expected result: eight passing cases, six in test_client.py and two in test_shared.py. Parametrization runs each read example as an independent async test. For discovery diagnostics, replace -q with `--collect-only -q`; for fixture ordering use `--setup-show`. A collected item is not evidence that its coroutine body executed successfully.

## 2.4.4.6 Verify teardown even when the test itself fails

A passing cancellation test checks the reader's cleanup mechanism, but it does not alone prove pytest resumes an async fixture after a failing assertion. The appendix creates isolated inner suites, deliberately fails one test, and inspects a marker file written after its owned task has settled. The outer script succeeds only if both the expected failure and cleanup evidence appear.

It also tests the two discovery modes and a deliberate loop mismatch using the fake client's own check. That mismatch probe establishes this client's explicit rejection, not the exact error text every real network library would produce. Awaiting a completed Future or using an unbound primitive may behave differently; that does not establish that live loop-bound resources are portable.

**Independent exercise:** a module-scoped streaming client works in one test but fails in another. A proposed fix adds sleep(0.1) before the second call. What evidence would you inspect first, and what cleanup assertion would you add for an interrupted stream?

**Solution:** inspect fixture scope, fixture loop_scope, test loop_scope, plugin version, mode, and the executing loop identities. Time does not transfer ownership to another loop. Align the client's lifetime and consumer loops, or create a fresh client per test. For the interrupted stream, cancel and await the owned reader, verify its resource-close effect, and add a failing-inner-test probe to show fixture teardown still executes when the test assertion fails.

An async test is a small concurrent program with a test runner around it. Make execution, synchronization, and teardown ownership explicit, and its result becomes easier to trust and far easier to diagnose.

## 2.4.4.7 Appendix: reproducible runner and teardown probes

Save verify_runner.py in the project root. Run it with the prepared Python executable. It uses the installed pinned plugin explicitly and runs five isolated inner suites: strict rejection, auto execution, failed-test cleanup, successful-test cleanup, and incompatible-loop rejection. The intentionally failing inner run must report one failure and leave its cleanup marker; that failure is not hidden in the main eight-case suite.

```python file=verify_runner.py
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

UNMARKED = '''async def test_unmarked():
    assert True
'''

LIFECYCLE = '''import asyncio
from contextlib import suppress
from pathlib import Path
import pytest
import pytest_asyncio

@pytest_asyncio.fixture
async def owned(tmp_path):
    ready = asyncio.Event()
    closed = asyncio.Event()
    async def work():
        try:
            ready.set()
            await asyncio.Event().wait()
        finally:
            closed.set()
    task = asyncio.create_task(work())
    try:
        async with asyncio.timeout(2):
            await ready.wait()
        yield task
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        assert task.done() and closed.is_set()
        Path("settled.txt").write_text("closed", encoding="utf-8")

@pytest.mark.asyncio
async def test_body(owned):
    assert BODY_RESULT
'''

MISMATCH = '''import pytest
import pytest_asyncio
from local_client import LocalClient

@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def client():
    resource = LocalClient()
    try:
        yield resource
    finally:
        await resource.aclose()

@pytest.mark.asyncio(loop_scope="function")
async def test_rejected(client):
    with pytest.raises(RuntimeError, match="another loop"):
        await client.read("notes")
'''


def run(root, name, source, *, mode="strict", code=0, diagnostic="1 passed"):
    case = root / name
    case.mkdir()
    (case / "test_probe.py").write_text(source, encoding="utf-8")
    (case / "local_client.py").write_text(
        Path(__file__).with_name("local_client.py").read_text(), encoding="utf-8")
    (case / "pytest.ini").write_text(
        "[pytest]\nasyncio_mode = " + mode + "\n"
        "asyncio_default_fixture_loop_scope = function\n"
        "asyncio_default_test_loop_scope = function\n"
        "asyncio_debug = true\n", encoding="utf-8")
    environment = os.environ.copy()
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "pytest_asyncio.plugin", "-q"],
        cwd=case, env=environment, capture_output=True, text=True, timeout=20)
    output = result.stdout + result.stderr
    assert result.returncode == code, output
    assert diagnostic in output, output
    return case


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        root = Path(directory)
        run(root, "strict", UNMARKED, code=1, diagnostic="1 failed")
        run(root, "auto", UNMARKED, mode="auto")
        failed = run(root, "failed-body", LIFECYCLE.replace("BODY_RESULT", "False"),
                     code=1, diagnostic="1 failed")
        assert (failed / "settled.txt").read_text() == "closed"
        passed = run(root, "passed-body", LIFECYCLE.replace("BODY_RESULT", "True"))
        assert (passed / "settled.txt").read_text() == "closed"
        run(root, "mismatch", MISMATCH)
    print("5 runner and lifecycle probes passed")
```

The subprocess timeout is an outer diagnostic guard so an inner loop that hangs cannot block this experiment indefinitely. It does not give a production operation a reliable shutdown deadline. No warning-filter setting is presented as a complete task-leak detector: own and await your work, inspect async debug diagnostics, and test the resource-specific close effects that matter.

## Sources

- pytest-asyncio maintainers, [Concepts, release v1.5.0](https://github.com/pytest-dev/pytest-asyncio/blob/v1.5.0/docs/concepts.rst). Exact-release documentation for async test ownership, strict/auto modes, execution loops, and sequential test execution.
- pytest-asyncio maintainers, [Fixture decorator, release v1.5.0](https://github.com/pytest-dev/pytest-asyncio/blob/v1.5.0/docs/reference/decorators/index.rst). Supports separate fixture caching and loop scopes and their compatibility constraint. Explicit scopes in the lesson avoid relying on defaults.
- pytest-asyncio maintainers, [Configuration, release v1.5.0](https://github.com/pytest-dev/pytest-asyncio/blob/v1.5.0/docs/reference/configuration.rst). Supports the mode, debug option, and version-specific fixture/test loop defaults used here.
- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). Supports task ownership, cancellation propagation, finally-based cleanup, and timeout qualifications, with mechanisms developed in the linked async prerequisites.
- pytest-asyncio maintainers, [Release history](https://github.com/pytest-dev/pytest-asyncio/releases). Documents removal of the old event_loop fixture in 1.0 and the 1.5.0 configuration addition; this lesson uses neither legacy override recipes nor prerelease APIs.

Verification: executed on CPython 3.13.11 with pytest 9.0.2 and pytest-asyncio 1.5.0 in a fresh environment. Unrelated entry-point auto-loading was disabled and pytest_asyncio.plugin was explicitly loaded. The guided module passed 1 case; the complete project collected and passed 8 cases with asyncio debug mode enabled. All 5 isolated runner/lifecycle probes passed, including the expected failing inner test and its cleanup marker. Primary references, local links and anchors, numbering, and ASCII diagram widths were checked. Real client libraries, external services, alternate event loops, parallel runners, and noncooperative shutdown were not verified.

Verified on: 2026-12-10
