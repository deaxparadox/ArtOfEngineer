<a id="topic-2-5-4"></a>

# 2.5.4 Resource cleanup

A document job creates a scratch directory, opens several inputs, and writes an intermediate result. It works on the happy path. When the second input is missing, the first handle remains open. When decoding fails later, the temporary result remains behind. Someone adds cleanup, but removes the directory before closing the output that still uses it.

The problem is ownership across a changing lifecycle. Each successful acquisition creates an obligation; failures must discharge obligations already established, and dependent resources must stop before their dependencies disappear. We will turn that reasoning into a real file bundle, then examine what changes when cleanup itself can fail or await.

**Scope:** [2.5.4 Resource cleanup](README.md#topic-2-5-4): owned versus borrowed resources, partial acquisition, reverse dependency order, explicit close/ownership transfer, cleanup failures, async generators/stacks, cancellation, and limits under process termination. Concrete sync/async client lifecycles continue in [2.5.5](README.md#topic-2-5-5).

**Prerequisites:** [2.1.14 Context managers](QA-2.1.14-context-managers.md#topic-2-1-14), [2.2.2 Memory management](QA-2.2.2-memory-management-and-garbage-collection.md#topic-2-2-2), and [2.3.3 Timeouts and cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3). The earlier context-manager lesson establishes the protocol and dynamic file groups. Here we extend that understanding to a dependent workspace/output bundle, borrowing, ownership transfer, and asynchronous teardown.

**Setup:** CPython 3.13.11, Linux, pytest 9.0.2; standard-library runtime dependencies only. Use a new scratch directory. All examples use local temporary files or controlled in-memory lifecycle models. No production files, network clients, or remote transactions are involved.

## 2.5.4.1 Assign an owner to each obligation

A **resource** is something whose usable lifetime requires management beyond retaining a Python value: a file handle, temporary directory, lock, connection, or background task. The **owner** must release it or explicitly transfer that duty. A **borrower** may use it for an agreed interval but does not acquire the right to close it.

If a function opens a file internally and returns its text, it can own and close the handle before returning. If it receives an already-open destination, closing that destination would surprise the caller, which might still need to append another result. State that distinction in the interface rather than relying on which object happens to go out of scope first.

Start with an independent script demonstrating borrowed output:

```python
from io import StringIO


def write_title(destination, title):
    destination.write(title + "\n")


with StringIO() as destination:
    write_title(destination, "Backend notes")
    assert not destination.closed
    destination.write("Index entry\n")
    assert destination.getvalue() == "Backend notes\nIndex entry\n"
assert destination.closed
```

write_title borrows the stream for one call. The outer with block owns its lifetime, allowing the second write and closing it afterward. Adding a with statement around destination inside write_title would prematurely end the caller's lifetime. A context-manager protocol tells you how an object behaves on exit; it does not decide which function is entitled to invoke that exit.

**Try it:** a factory returns a live stream instead of its text. Has it eliminated cleanup responsibility?

**Answer:** no. It needs a documented ownership transfer or a context-managed API keeping the usable interval explicit. Returning a live object without defining who closes it leaves the obligation unresolved.

## 2.5.4.2 Register cleanup when acquisition succeeds

Our bundle needs a temporary directory, a variable number of input files, and an output file inside the directory. The directory must survive while the output is open. The consumer receives borrowed access to those objects only inside the manager's scope.

ExitStack records exit operations as resources are successfully entered. Register the directory first, then each input, then the output. Unwinding occurs in reverse registration order, a **last-in, first-out** discipline. The output closes first, followed by the inputs in reverse acquisition order, and then the directory is removed.

```text
acquire:
  workspace -> input A -> input B -> output

release:
  output -> input B -> input A -> workspace
```

The order follows the dependencies: a file in the workspace must stop using it before removal. The input handles do not depend on one another, so their reverse order is simply a consistent policy. Resources with more complicated dependency graphs may need a more explicit shutdown plan.

Develop the first acquisition step before adding the rest:

```python
# Partial fragment; full imports and manager appear below.
with ExitStack() as owner:
    directory = Path(owner.enter_context(TemporaryDirectory(dir=parent)))
    sources = [owner.enter_context(open_input(path)) for path in paths]
```

Each successful enter adds a cleanup obligation immediately. If opening input B fails, the stack already owns input A and the directory, so both are unwound even though setup never reaches the yield. A cleanup loop placed only after the whole list comprehension would never have been established on that path.

There is an important boundary: if a context manager's __enter__ raises, its __exit__ is not automatically called for that failed entry. The manager itself must release anything it acquired internally before raising. ExitStack protects earlier successful entries, not every hidden partial action inside a broken factory. Likewise, a generator-based manager must establish cleanup around any fallible setup it performs before yield.

**Predict it:** if the second input is missing, does the consumer receive a half-built bundle?

**Answer:** no. Setup raises before yield. The first handle is closed and the directory is removed during unwinding. This is all-or-nothing acquisition of local usable resources, not a database transaction or rollback of external business effects.

## 2.5.4.3 Complete dependent file bundle

Create cleanup_bundle.py in a fresh project. The paths collection must be finite and reasonably sized: this example opens all inputs at once and reads each complete file. Large or unbounded inputs need a different resource budget and streaming strategy, as discussed in [2.1.7](QA-2.1.7-read-large-files-without-loading-them-fully.md#topic-2-1-7).

```python file=cleanup_bundle.py
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO


@dataclass(frozen=True)
class Bundle:
    directory: Path
    inputs: tuple[TextIO, ...]
    output: TextIO


@contextmanager
def managed_bundle(paths, *, parent=None, open_input=None):
    if open_input is None:
        def open_input(path):
            return Path(path).open("r", encoding="utf-8")
    with ExitStack() as owner:
        directory = Path(owner.enter_context(TemporaryDirectory(dir=parent)))
        inputs = tuple(owner.enter_context(open_input(path)) for path in paths)
        output = owner.enter_context((directory / "joined.txt").open("w+", encoding="utf-8"))
        yield Bundle(directory, inputs, output)


def join_into(inputs, destination):
    for source in inputs:
        destination.write(source.read())
    destination.flush()
```

managed_bundle owns every resource it constructs. open_input is an optional injectable acquisition function for focused tests; its returned context manager must have ordinary non-suppressing file semantics. The default creates real UTF-8 text handles. The output mode w+ permits writing and subsequent reading within the scope. The tuple keeps the input collection stable, while the file objects themselves retain their ordinary mutable position and closed state.

join_into borrows its inputs and destination. With files containing `alpha\n` and `beta\n`, it reads alpha, advances that input to its end, writes it to the output, then repeats for beta. It flushes buffered output but does not close any borrowed handle. The consumer seeks back to position zero before reading the combined text.

Flush is not a power-loss durability guarantee. The output is temporary and removed at scope exit; this helper does not publish a durable artifact, commit a database transaction, or undo writes made to a separately supplied destination. If results must outlive the scope, copy them to an explicitly owned destination before exit or design an ownership-transfer/publication API.

Save this small runnable demonstration as demo.py:

```python file=demo.py
from pathlib import Path
from tempfile import TemporaryDirectory
from cleanup_bundle import managed_bundle, join_into


with TemporaryDirectory() as root:
    root = Path(root)
    first, second = root / "a.txt", root / "b.txt"
    first.write_text("alpha\n", encoding="utf-8")
    second.write_text("beta\n", encoding="utf-8")
    with managed_bundle([first, second], parent=root) as bundle:
        join_into(bundle.inputs, bundle.output)
        bundle.output.seek(0)
        assert bundle.output.read() == "alpha\nbeta\n"
        directory = bundle.directory
    assert bundle.output.closed
    assert all(source.closed for source in bundle.inputs)
    assert not directory.exists()
print("joined inputs; handles closed; workspace removed")
```

The reference named bundle still exists after exit, but its handles are closed and its workspace no longer exists. Python object reachability does not extend the resource lifetime promised by the scope. The printed result describes these observed checks, not a measurement of operating-system resource counts.

## 2.5.4.4 Transfer the obligation deliberately, and preserve failure evidence

Sometimes successful setup must hand live resources to another owner. ExitStack.pop_all moves the registered exits into a new stack without running them. The new stack must be retained and closed; discarding it does not automatically invoke its callbacks. Transfer is a lifecycle change, not a way to cancel cleanup without consequence.

```python
from contextlib import ExitStack

events = []
with ExitStack() as setup_owner:
    setup_owner.callback(events.append, "released")
    lifetime_owner = setup_owner.pop_all()
assert events == []
lifetime_owner.close()
assert events == ["released"]
lifetime_owner.close()
assert events == ["released"]
```

The second close finds no remaining callbacks on this stack. That does not prove every resource API is safe to close twice. **Idempotent cleanup** means repeated invocation has the same intended effect as one invocation; use it only when the resource's actual contract supports it.

What if closing output raises? ExitStack still attempts the remaining registered exits, but a later cleanup failure can become the outward exception while earlier failure information remains in exception chaining. This is not an automatic ExceptionGroup containing every failure. Examine the cause/context chain and decide your reporting policy deliberately.

Returning from a finally block or broadly suppressing exceptions can erase the original failure. Exit methods can also intentionally suppress an active exception by returning a true value. callback-style cleanup registered with stack.callback cannot suppress an exception by its return value; an exit function registered with push follows the exit protocol and can. Avoid suppression unless continued execution remains correct under the documented contract.

**Try it:** an upload fails, and its local close also fails. Would reporting “upload succeeded; cleanup warning” be justified?

**Answer:** no. Neither cleanup nor a diagnostic log changes the failed operation's outcome. Preserve the operational failure and cleanup evidence, then use the external service's reconciliation/idempotency rules if the remote outcome is uncertain. Closing a socket does not roll back a remote upload.

## 2.5.4.5 Cleanup that needs to await has another interruption point

Use async with when entering or releasing a resource requires await. AsyncExitStack combines synchronous and asynchronous cleanup obligations; await enter_async_context registers a successful async entry, and await aclose performs asynchronous unwinding. An ordinary ExitStack cannot await a coroutine merely because a callback returns one.

Early exit from an async generator deserves explicit ownership too. async for followed by break is not a general guarantee that the generator's async cleanup has completed at that line. contextlib.aclosing invokes and awaits aclose at scope exit, keeping the close operation in the enclosing task's context. In the tests below, the generator sets a closed flag in finally; after leaving aclosing, that flag must already be set.

Cancellation changes the failure path, not the ownership obligation. A first cancellation can enter finally, which may await release. A second cancellation can interrupt that await before release finishes. AsyncExitStack schedules the unwind; it does not make awaited cleanup uninterruptible. Broadly catching BaseException or creating a shielded task without retaining an owner merely hides the unfinished work.

We will use a small controlled lease to observe those boundaries. A **lease** here is a temporary right to use an in-memory resource, represented by a context manager; it is not a distributed lease with expiry or renewal. The events let tests distinguish main-work entry, cleanup entry, and permission to finish cleanup.

```python file=async_cleanup.py
from contextlib import asynccontextmanager


@asynccontextmanager
async def controlled_lease(events, cleanup_started, cleanup_release):
    events.append("acquired")
    try:
        yield
    finally:
        events.append("cleanup started")
        cleanup_started.set()
        await cleanup_release.wait()
        events.append("released")
```

Until cleanup_release is set, released cannot appear. If the task is cancelled again while waiting, the release step can be abandoned. Real resource owners need a policy for that possibility: bounded resource-specific close, a supervised cleanup lifetime, or eventual recovery by the remote system. Local scope management cannot promise cleanup through repeated cancellation, a blocked interpreter, or abrupt termination.

The next tests deliberately demonstrate both successful single-cancellation cleanup and interrupted cleanup. The latter is a passing experiment about a limitation, not a claim that an actual connection was safely released.

## 2.5.4.6 Appendix: exercise the lifecycle boundaries

Save the following two test files beside cleanup_bundle.py and async_cleanup.py. They inspect real handle state and directory existence for the bundle. In-memory traces are used only for the framework and cancellation mechanisms where they make the ordering visible.

```python file=test_bundle.py
from contextlib import ExitStack, contextmanager
from io import StringIO
import pytest
from cleanup_bundle import managed_bundle, join_into


def test_normal_bundle(tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("alpha\n", encoding="utf-8")
    with managed_bundle([path], parent=tmp_path) as bundle:
        join_into(bundle.inputs, bundle.output)
        bundle.output.seek(0)
        assert bundle.output.read() == "alpha\n"
    assert bundle.output.closed and bundle.inputs[0].closed
    assert not bundle.directory.exists()


def test_body_failure_cleans_resources(tmp_path):
    failure = RuntimeError("processing failed")
    with pytest.raises(RuntimeError) as caught:
        with managed_bundle([], parent=tmp_path) as bundle:
            raise failure
    assert caught.value is failure
    assert bundle.output.closed and not bundle.directory.exists()


def test_partial_setup_closes_first_input(tmp_path):
    path = tmp_path / "input.txt"
    path.write_text("alpha", encoding="utf-8")
    opened = []
    def tracked_open(path):
        stream = path.open(encoding="utf-8")
        opened.append(stream)
        return stream
    with pytest.raises(FileNotFoundError):
        with managed_bundle([path, tmp_path / "absent.txt"], parent=tmp_path,
                            open_input=tracked_open):
            raise AssertionError("setup must not yield")
    assert len(opened) == 1 and opened[0].closed
    assert set(tmp_path.iterdir()) == {path}


def test_decode_failure_cleans_all_resources(tmp_path):
    good, bad = tmp_path / "good.txt", tmp_path / "bad.txt"
    good.write_text("alpha", encoding="utf-8")
    bad.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        with managed_bundle([good, bad], parent=tmp_path) as bundle:
            join_into(bundle.inputs, bundle.output)
    assert all(stream.closed for stream in (*bundle.inputs, bundle.output))
    assert not bundle.directory.exists()


def test_join_borrows_streams():
    with StringIO("alpha") as source, StringIO() as destination:
        join_into([source], destination)
        assert not source.closed and not destination.closed
        destination.write(" beta")
        assert destination.getvalue() == "alpha beta"


def test_callbacks_run_in_reverse_order():
    events = []
    with ExitStack() as owner:
        owner.callback(events.append, "directory")
        owner.callback(events.append, "input")
        owner.callback(events.append, "output")
    assert events == ["output", "input", "directory"]


def test_failed_enter_does_not_register_its_exit():
    events = []
    class Broken:
        def __enter__(self):
            events.append("enter attempted")
            raise ValueError("setup failed")
        def __exit__(self, *details):
            events.append("broken exit")
    with pytest.raises(ValueError, match="setup failed"):
        with ExitStack() as owner:
            owner.callback(events.append, "earlier released")
            owner.enter_context(Broken())
    assert events == ["enter attempted", "earlier released"]


def test_cleanup_failure_preserves_chain_and_attempts_remaining_exit():
    events = []
    body_failure, close_failure = ValueError("body"), OSError("close")
    def broken_close():
        events.append("broken close")
        raise close_failure
    with pytest.raises(OSError) as caught:
        with ExitStack() as owner:
            owner.callback(events.append, "earlier released")
            owner.callback(broken_close)
            raise body_failure
    assert caught.value is close_failure
    assert caught.value.__context__ is body_failure
    assert events == ["broken close", "earlier released"]


def test_pop_all_transfers_cleanup():
    events = []
    with ExitStack() as owner:
        owner.callback(events.append, "released")
        successor = owner.pop_all()
    assert events == []
    successor.close()
    successor.close()
    assert events == ["released"]
```

```python file=test_async_cleanup.py
import asyncio
from contextlib import aclosing, asynccontextmanager, AsyncExitStack
import pytest
from async_cleanup import controlled_lease


def test_early_generator_exit_is_closed_before_scope_returns():
    async def scenario():
        events = []
        async def tokens():
            try:
                yield "first"
                yield "second"
            finally:
                events.append("closed")
        async with aclosing(tokens()) as stream:
            async for token in stream:
                assert token == "first"
                break
            assert events == []
        assert events == ["closed"]
    asyncio.run(scenario(), debug=True)


def test_async_stack_releases_before_earlier_resource():
    async def scenario():
        events = []
        @asynccontextmanager
        async def resource(name):
            events.append("open " + name)
            try:
                yield
            finally:
                await asyncio.sleep(0)
                events.append("close " + name)
        with pytest.raises(ValueError, match="body"):
            async with AsyncExitStack() as owner:
                await owner.enter_async_context(resource("first"))
                await owner.enter_async_context(resource("second"))
                raise ValueError("body")
        assert events == ["open first", "open second", "close second", "close first"]
    asyncio.run(scenario(), debug=True)


@pytest.mark.parametrize("cancel_again", [False, True])
def test_cancellation_during_cleanup(cancel_again):
    async def scenario():
        events = []
        entered, cleanup_started, cleanup_release = (asyncio.Event() for _ in range(3))
        async def job():
            async with controlled_lease(events, cleanup_started, cleanup_release):
                entered.set()
                await asyncio.Event().wait()
        task = asyncio.create_task(job())
        try:
            async with asyncio.timeout(2):
                await entered.wait()
                task.cancel()
                await cleanup_started.wait()
            assert not task.done()
            if cancel_again:
                task.cancel()
            else:
                cleanup_release.set()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert task.cancelled()
            expected = ["acquired", "cleanup started"]
            if not cancel_again:
                expected.append("released")
            assert events == expected
        finally:
            cleanup_release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    asyncio.run(scenario(), debug=True)
```

The cancellation test waits for actual lifecycle signals before acting. It checks no elapsed-time ceiling. Its local finally retrieves the task outcome so the experiment itself does not leave a waiting task. Setting cleanup_release afterward cannot restart a finally block already interrupted by the second cancellation; that is precisely why an explicit resource-specific policy matters.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
.venv/bin/python demo.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expected results: the demonstration prints `joined inputs; handles closed; workspace removed`, and thirteen cases pass: nine synchronous and four asynchronous cases. Asyncio debug mode is enabled in the async tests. The Broken context manager is a trace-only model, so demonstrating its entry failure does not deliberately leak a real resource.

## 2.5.4.7 Know where local cleanup stops

Do not rely on garbage collection or __del__ to release a scarce resource at the end of a request. Object finalization timing is not the explicit ownership interval your application needs, and reference cycles, shutdown state, and implementation differences complicate it. weakref.finalize is useful as a fallback for appropriate objects, but its callback must not retain the object it is supposed to observe. It is not a replacement for an owner that closes a live resource deterministically.

Normal unwinding can run finally and context exits. Abrupt termination, a killed process, or machine failure may bypass application cleanup. The operating system can reclaim process-local handles after process death, but cannot perform your application-specific remote rollback or delete every named temporary artifact according to business policy. Use suitable leases, expiry, durable ownership records, or a reconciliation worker when recovery must survive the process. Those mechanisms require their own external guarantees.

Avoid letting cleanup silently convert failure into success. Treat a failed close or unfinished cancellation as evidence requiring an explicit outcome and recovery policy. Closing a transaction wrapper may commit, roll back, or merely release a connection depending on its documented API; the word close alone establishes none of those business effects.

**Independent exercise:** a caller borrows a database session, opens an HTTP response stream, and launches a consumer task. On shutdown it closes the shared session first, drops the task reference, then hopes garbage collection closes the stream. Identify the ownership and ordering defects.

**Solution:** the borrower must not close a session owned by a wider scope. The stream needs an explicit owner, and the consumer task needs cancellation/settlement or normal completion before dependencies it still uses are released. Dropping the task reference does not establish completion. Give the operation a scope that owns its stream and task, retain the wider session owner, and define what happens if asynchronous close fails or is interrupted. Test the actual client APIs in the next lifecycle unit rather than assuming they behave like these local models.

Cleanup is an obligation created by successful acquisition, not a hopeful epilogue after useful work. Keep its owner and failure boundary visible, and both normal execution and recovery become easier to reason about.

## Sources

- Python Software Foundation, [Python 3.13: contextlib](https://docs.python.org/3.13/library/contextlib.html) and [TemporaryDirectory](https://docs.python.org/3.13/library/tempfile.html#tempfile.TemporaryDirectory). Support temporary workspace lifetime, ExitStack registration/order, pop_all ownership transfer, callback/exit behavior, AsyncExitStack, and aclosing. The lesson tests these mechanisms directly.
- Python Software Foundation, [Python 3.13: with statement](https://docs.python.org/3.13/reference/compound_stmts.html#the-with-statement). Supports the boundary between successful entry and guaranteed exit invocation during ordinary language-level execution.
- Python Software Foundation, [Python 3.13: Coroutines and Tasks, cancellation](https://docs.python.org/3.13/library/asyncio-task.html#task-cancellation). Supports cancellation propagation, task settlement, and finally-based cleanup; the repeated-cancellation experiment establishes the local interruption result.
- Python Software Foundation, [Python 3.13: finalizer objects](https://docs.python.org/3.13/library/weakref.html#finalizer-objects). Supports finalizer lifecycle/retention caveats and shutdown limitations. No garbage-collection timing guarantee is used by the implementation.

Verification: executed on Linux with CPython 3.13.11 and pytest 9.0.2, with unrelated plugin auto-loading disabled. Both independent guided checks and the complete file-bundle demonstration passed. All 13 tests passed, with collection confirming 9 synchronous and 4 asynchronous cases; async tests ran with asyncio debug enabled. Checks covered actual file closure/workspace removal, setup and decoding failure, borrowing, callback order, failed entry, exception chaining, ownership transfer, early async-generator close, and single versus repeated cancellation. All 5 primary references and applicable fragments, relative links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. Real client shutdown, Windows behavior, abrupt termination, power-loss durability, and external reconciliation were not exercised or claimed as verified.

Verified on: 2026-12-10
