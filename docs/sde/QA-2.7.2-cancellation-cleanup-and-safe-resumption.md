<a id="topic-2-7-2"></a>

# 2.7.2 Cancel ingestion and prove cleanup and safe resumption

The document import has started saving rows when its caller gives up. Perhaps a deployment is shutting the service down; perhaps the caller's deadline expired. The caller wants to retry. Should the second attempt skip the first two documents, delete the database, or replay everything?

None of those decisions follows from the word “cancelled.” A cancellation describes what happened to a local task. To decide what to do next, we must discover which resources stopped and which database changes survived. We will interrupt the worker from 2.7.1 at known points, inspect its actual storage, and run the same deliveries again.

**Scope:** [2.7.2](README.md#topic-2-7-2), cancelling the bounded async ingestion worker during processing and proving resource closure and safe resumption under controlled conditions. This is a separate drill file, continuing [2.7.1](QA-2.7.1-bounded-async-ingestion-worker.md#topic-2-7-1), not a replacement implementation. Creating either lesson does not establish mastery.

**Prerequisites and setup:** retain `ingestion.py` exactly as constructed in 2.7.1. Its `Document`, `prepare`, `store_one`, and `ingest` definitions are required here. Review [2.6.2](QA-2.6.2-cancellation-cleanup-and-timeout-propagation.md#topic-2-6-2) for cooperative cancellation and ownership. The runnable experiment uses CPython 3.13.11, aiosqlite 0.21.0, pytest 9.0.2, and real local SQLite on Linux. No remote service or model is involved; all documents are hypothetical fixtures.

## 2.7.2.1 Stop while the second document is being prepared

Keep the earlier input: a contains `One TWO`, b contains `two Three`, and a appears again unchanged. A successful import acknowledges three deliveries but stores two identities. Begin with one transform worker and one place in each queue so the trace is easy to follow.

Let a commit. Then hold b inside its transform. At this point the database contains a; the third delivery may be buffered, but it has no right to be called complete. If we merely call `task.cancel()` and start another import, the old task may still be releasing its connection or closing its source. We have requested a stop without observing its completion.

An `asyncio.Event` lets the experiment suspend at an explicit point. It is a signal with a set/unset state: `wait()` suspends until `set()` opens it. We need two signals here. `a_committed` records that a's store call completed; `reached` tells the test that b is now held. The unset `never` event keeps b suspended until cancellation, without guessing how long preparation takes.

```python
# Partial transform wrapper; assembled in cancellation_probe.py below.
async def transform(document):
    if document.key == "b" and phase == "transform":
        await a_committed.wait()
        reached.set()
        await never.wait()
    return await prepare(document)
```

The wrapper otherwise delegates to the real preparation function. Waiting for a's commit makes the expected retained state deterministic: it is one committed row, not “probably the first row by now.” Once `reached` opens, the test cancels the import and awaits that same task. `CancelledError` is the expected result of this external cancellation; a successful report would be a bug in the experiment or its subject.

Inside `ingest`, cancellation unwinds the existing ownership structure. Its task group settles the transform and writer tasks. The outer `finally` rolls back any outstanding transaction, the connection context closes the database connection, and `aclosing` closes the owned async generator. Closing order follows nested scopes; these are operations to await, not a promise of instant shutdown.

```text
request cancellation
        |
        v
settle transform and writer tasks
        |
        v
rollback pending transaction -> close connection
        |
        v
finish owned source cleanup -> expose cancellation
```

The source might already be handling cancellation in its own `finally` while the other scopes unwind. The diagram shows the import's enclosing cleanup obligations, not a universal ordering of the first instruction executed in every source or child.

**Try it:** b's transform completed and called `inbox.task_done()` before cancellation. Does that establish that b is stored?

**Answer:** no. That accounting belongs to the input stage; the prepared result might still be waiting for the writer. Even the output queue's `task_done()` runs in a `finally` on failure. Only the successful path through the real store commit establishes a persisted acknowledgment. On cancellation we inspect durable rows rather than converting queue counts into success.

## 2.7.2.2 Move the interruption across the commit boundary

Now let b reach storage. Its insert runs inside the writer's transaction. Until commit, that new row can be rolled back while a's earlier committed transaction remains. To expose this state without changing production code, pass `store_one` a small connection proxy: its `execute` delegates to the real connection, but its `commit` signals the test and waits.

```python
# Partial test-only proxy; complete class is in the probe below.
async def commit(self):
    reached.set()
    await never.wait()
    await self.connection.commit()
```

The proxy pauses after `store_one` executed b's insert and before forwarding commit. Cancelling here leaves a only after the outer rollback. This is stronger evidence than pausing before any SQL: there really was an uncommitted insert to undo.

Move the pause one step later. Call the real `store_one`, await its return, then hold the wrapper before returning to the ingestion writer. b is now committed, but the writer has not executed its subsequent acknowledgment increment. Cancellation produces no success report, yet a fresh connection can see both a and b.

```text
insert b -> commit b -> return from store -> record completion
                |                |
                |                +-- hold wrapper here
                +-- already persisted
```

That is an acknowledgment gap: a stored effect exists before its caller has observed completion. The test widens the gap deliberately to make it reproducible. It does not measure how often production cancellation lands there, nor does it interrupt the SQLite COMMIT instruction itself. A live commit whose result was not observed must be treated as uncertain until storage is inspected or the operation is safely repeated.

| Pause when cancelling b | Rows after cleanup | New rows on replay |
| --- | --- | --- |
| During transformation | a | b |
| Before calling the real store | a | b |
| After insert, before forwarding commit | a | b |
| After real store commits, before acknowledgment | a, b | none |
| During the test's SQLite callback before insert | a | b |

The last row introduces a different concern: a database operation can outlive the coroutine waiting for it. We need to see that happen before claiming the connection is safe to abandon.

## 2.7.2.3 Let the coroutine stop while SQLite is still running

In the pinned aiosqlite implementation, a connection-owned thread takes queued database calls and executes them. Cancelling the coroutine awaiting a call's future does not remove that already queued call. A rollback queued afterward must wait behind the operation still running on that same connection.

We can demonstrate this using SQLite's ability to invoke a registered Python function from SQL. The test registers `hold_for_test`, then executes `SELECT hold_for_test()` before inserting b. The function runs on the database thread and waits on a `threading.Event`. Unlike `asyncio.Event`, this event can block a worker thread; blocking the event-loop thread with it would prevent the experiment from making progress.

```python
# Partial callback; used only by the pinned-driver experiment.
def hold_in_sqlite():
    loop.call_soon_threadsafe(reached.set)
    if not thread_release.wait(4):
        raise RuntimeError("test failed to release SQLite callback")
    return 1
```

`call_soon_threadsafe` schedules the signal on the event loop rather than manipulating an asyncio event directly from the database thread. The four-second wait is a failure guard, not a chosen query duration or a performance requirement.

When the test sees `reached`, it cancels the import. A wrapper around the real rollback sets `rollback_entered` before awaiting it. Once that signal opens, the import must still be unfinished: the earlier SQL callback is holding the connection thread. Only then does the test release the thread event. The query can finish, the queued rollback can run, and connection closure can settle. b was never inserted in this phase, so replay should add it.

This is a real driver-thread experiment, but the callback is a test instrument. It does not exercise an operating-system disk stall, an uninterruptible native extension, or cancellation during the COMMIT instruction. If a real operation never returns, cooperative cleanup may wait indefinitely. Adding a timeout around the wait cannot manufacture a hard stop for the thread.

## 2.7.2.4 Decide what “resume” means before restarting

After the failed attempt settles, we create a fresh source generator and call `ingest` again. We reuse the database, not the old task, generator, or queues. The source in this drill can reproduce all three original deliveries, including the same IDs and exact bodies. An already closed generator cannot be rewound into that source.

Replay starts with a. Its primary key already exists, so the database's `ON CONFLICT(id) DO NOTHING` prevents a second row. Application code then verifies the stored body equals `One TWO`. If b had not committed, replay inserts it. If b had committed, its matching identity/body is another accepted duplicate. The final a is also a duplicate. Both initial outcomes therefore converge to the same two correct rows, while the successful replay acknowledges three deliveries.

This is idempotent persistence: repeating these operations leaves the same stored result. It is not exactly-once execution. Preparation may run again, and a remote embedding call or paid API request inside preparation could run and cost money again. Database uniqueness protects this table's identity; it cannot deduplicate effects in another service. A changed body under the same ID still raises the conflict defined in 2.7.1.

Skipping the first two source positions would lose b in the pre-commit case. Deleting all rows would discard a even though its transaction succeeded. A durable checkpoint could reduce replay work, but advancing it before the associated commit would create another loss window. Multiple transform workers also finish out of source order, so “the last position I saw” cannot by itself represent a contiguous completed prefix.

For this small import, full replay and immutable identities are the simpler recovery policy. Large or non-replayable sources need durable delivery ownership and an explicit checkpoint/acknowledgment protocol. Changes to the preparation algorithm also need the version/reindex policy noted in 2.7.1; replay currently preserves an existing identical body's old derived fields.

**Try it:** the first attempt committed both rows but returned no report. What should the replay report for inserted and acknowledged?

**Answer:** inserted is zero, acknowledged is three. The first count concerns newly created identities in this attempt; the second concerns accepted deliveries whose store operations completed in this successful attempt. Acknowledgment counts are not a durable source cursor.

## 2.7.2.5 Make every closure claim observable

A final row count is necessary but insufficient. A leaked connection could coexist with correct rows. Our probe therefore retains the exact connection used by the interrupted attempt, checks that it rejects a new SQL operation, and verifies its worker thread terminates. The thread join is a version-specific test observation: aiosqlite 0.21.0's Connection inherits `Thread`; this is not a portable production lifecycle API.

The probe also checks the source's `finally` finished and no tasks with the implementation's `ingest-` names remain. This task-name check relies on the known fixed task creation in 2.7.1; it is not a general detector for arbitrary detached work in custom transforms. Querying rows through a new synchronous connection after cleanup keeps the storage evidence separate from the old writer's transaction view.

A separate case holds the source's cleanup itself. Once `source_closing` opens, the import must remain unfinished and `source_closed` must remain unset. Releasing `finish_source_close` permits completion. This catches the tempting implementation that schedules cleanup in the background and reports cancellation before that owned cleanup settles.

We repeat each interruption through a timeout scope as well as explicit `task.cancel()`. The timeout initially has no deadline; after the gate opens, the test reschedules it to the event loop's current time. It therefore exercises deadline-driven cancellation at a known state, without guessing a short sleep duration. The scope exposes `TimeoutError` outside its boundary; explicit external cancellation remains `CancelledError`. Neither path is a successful import.

The experiments assume one cancellation request per attempt, cooperative transforms/source cleanup, no concurrent ordinary failure, and a responsive database operation after the test releases it. Another cancellation during awaited cleanup can interrupt it; cleanup failures can also replace or accompany the original outcome. The stronger retained-owner policy discussed in 2.6.2 is needed when the application must keep ownership after the caller stops awaiting. We do not silently swallow cancellation or shield an entire import and leave it unowned.

## 2.7.2.6 Appendix: complete cancellation and replay probe

Save `cancellation_probe.py` beside the unchanged `ingestion.py` from 2.7.1. This is an executable experiment, not a replacement production worker. It uses `unittest.mock.patch` to substitute observation wrappers temporarily, delegating actual preparation, SQL, commits, rollback, and close to the original implementation. The `BeforeCommit` proxy exposes just the two operations `store_one` uses. Other modes use the real connection directly.

In `run_case`, `phase` selects b's interruption point. `never` holds that point until cancellation. `connections` retains the exact first-attempt connection for closure checks. `before` records the committed rows after cleanup, and the replay's inserted count must equal two minus that retained-row count. The `finally` releases test gates and settles the owned attempt even if an assertion fails. Its emergency cancellation is test teardown, not a repeated-cancellation safety guarantee.

```python file=cancellation_probe.py
import asyncio
from contextlib import asynccontextmanager
import hashlib
import json
import sqlite3
import threading
from unittest.mock import patch
import ingestion
from ingestion import Document, ingest, prepare

VALUES = [Document("a", "One TWO"), Document("b", "two Three"),
          Document("a", "One TWO")]
PHASES = ("transform", "before_store", "before_commit", "after_commit", "thread_sql")


def rows(path):
    connection = sqlite3.connect(path)
    try:
        return connection.execute(
            "SELECT id, body, digest, terms FROM documents ORDER BY id"
        ).fetchall()
    finally:
        connection.close()


async def replay_source():
    for document in VALUES:
        yield document


async def run_case(path, phase, *, use_timeout=False, slow_close=False):
    if phase not in PHASES:
        raise ValueError("unknown interruption phase")
    reached = asyncio.Event()
    a_committed = asyncio.Event()
    rollback_entered = asyncio.Event()
    source_closing, source_closed = asyncio.Event(), asyncio.Event()
    finish_source_close = asyncio.Event()
    if not slow_close:
        finish_source_close.set()
    never = asyncio.Event()
    thread_release = threading.Event()
    connections = []
    real_connect, real_store = ingestion.aiosqlite.connect, ingestion.store_one
    loop = asyncio.get_running_loop()
    timeout_scopes = []

    async def documents():
        try:
            for document in VALUES:
                yield document
            await never.wait()
        finally:
            source_closing.set()
            await finish_source_close.wait()
            source_closed.set()

    @asynccontextmanager
    async def tracked_connect(*args, **kwargs):
        async with real_connect(*args, **kwargs) as connection:
            connections.append(connection)
            original_rollback = connection.rollback
            async def rollback():
                rollback_entered.set()
                await original_rollback()
            connection.rollback = rollback
            yield connection

    async def transform(document):
        if document.key == "b" and phase == "transform":
            await a_committed.wait()
            reached.set()
            await never.wait()
        return await prepare(document)

    class BeforeCommit:
        def __init__(self, connection):
            self.connection = connection

        def execute(self, *args, **kwargs):
            return self.connection.execute(*args, **kwargs)

        async def commit(self):
            reached.set()
            await never.wait()
            await self.connection.commit()

    def hold_in_sqlite():
        loop.call_soon_threadsafe(reached.set)
        if not thread_release.wait(4):
            raise RuntimeError("test failed to release SQLite callback")
        return 1

    async def store(connection, item):
        if item.document.key != "b":
            inserted = await real_store(connection, item)
            a_committed.set()
            return inserted
        if phase == "before_store":
            reached.set()
            await never.wait()
        if phase == "before_commit":
            return await real_store(BeforeCommit(connection), item)
        if phase == "thread_sql":
            await connection.create_function("hold_for_test", 0, hold_in_sqlite)
            async with connection.execute("SELECT hold_for_test()") as cursor:
                await cursor.fetchone()
        inserted = await real_store(connection, item)
        if phase == "after_commit":
            reached.set()
            await never.wait()
        return inserted

    async def import_attempt():
        if use_timeout:
            async with asyncio.timeout(None) as scope:
                timeout_scopes.append(scope)
                await ingest(documents(), path, workers=1, capacity=1,
                             transform=transform)
        else:
            await ingest(documents(), path, workers=1, capacity=1,
                         transform=transform)

    with patch.object(ingestion.aiosqlite, "connect", tracked_connect), \
         patch.object(ingestion, "store_one", store):
        task = asyncio.create_task(import_attempt(), name="import-attempt")
        try:
            await reached.wait()
            if use_timeout:
                timeout_scopes[0].reschedule(loop.time())
            else:
                task.cancel()
            if phase == "thread_sql":
                await rollback_entered.wait()
                assert not task.done()
                thread_release.set()
            if slow_close:
                await source_closing.wait()
                assert not task.done() and not source_closed.is_set()
                finish_source_close.set()
            try:
                await task
            except (asyncio.CancelledError, TimeoutError) as error:
                expected = TimeoutError if use_timeout else asyncio.CancelledError
                assert type(error) is expected
            else:
                raise AssertionError("interrupted import reported success")
        finally:
            thread_release.set()
            finish_source_close.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    assert source_closed.is_set() and rollback_entered.is_set()
    assert len(connections) == 1
    connection = connections[0]
    try:
        await connection.execute("SELECT 1")
    except ValueError:
        pass
    else:
        raise AssertionError("old connection remains usable")
    # Version-specific: Connection inherits Thread in aiosqlite 0.21.0.
    await asyncio.to_thread(connection.join, 1)
    assert not connection.is_alive()
    assert not [t for t in asyncio.all_tasks()
                if t.get_name().startswith("ingest-")]
    before = rows(path)
    expected_ids = ["a", "b"] if phase == "after_commit" else ["a"]
    assert [row[0] for row in before] == expected_ids

    report = await ingest(replay_source(), path, workers=1, capacity=1)
    assert report.accepted == report.prepared == report.acknowledged == 3
    assert report.inserted == 2 - len(before)
    stored = rows(path)
    assert [row[0] for row in stored] == ["a", "b"]
    for key, body, digest, terms in stored:
        assert body == next(d.body for d in VALUES if d.key == key)
        assert digest == hashlib.sha256(body.encode("utf-8")).hexdigest()
        assert json.loads(terms) == sorted(set(body.lower().split()))
    assert not [t for t in asyncio.all_tasks()
                if t.get_name().startswith("ingest-")]
    return len(before), report.inserted
```

Save `test_cancellation.py` beside the probe. Five phases multiplied by two cancellation paths produce ten cases; the eleventh holds source cleanup open. The ten-second outer guard catches broken event handshakes, subject to the same cooperative-runtime limitations.

```python file=test_cancellation.py
import asyncio
import pytest
from cancellation_probe import PHASES, run_case


def run(coro):
    async def guarded():
        async with asyncio.timeout(10):
            return await coro
    return asyncio.run(guarded(), debug=True)


@pytest.mark.parametrize("phase", PHASES)
@pytest.mark.parametrize("use_timeout", [False, True])
def test_cancel_then_replay(tmp_path, phase, use_timeout):
    run(run_case(tmp_path / "index.db", phase, use_timeout=use_timeout))


def test_import_waits_for_source_cleanup(tmp_path):
    run(run_case(tmp_path / "index.db", "transform", slow_close=True))
```

For a small runnable report, save `demo_cancellation.py`:

```python file=demo_cancellation.py
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from cancellation_probe import PHASES, run_case


async def main(directory):
    for phase in PHASES:
        path = Path(directory) / f"{phase}.db"
        async with asyncio.timeout(10):
            retained, inserted = await run_case(path, phase)
        print(f"{phase}: retained={retained}, replay_inserted={inserted}, final=2")


with TemporaryDirectory() as directory:
    asyncio.run(main(directory), debug=True)
```

With Python 3.13 available, use the same pinned dependencies as the previous drill:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install aiosqlite==0.21.0 pytest==9.0.2
.venv/bin/python demo_cancellation.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q test_cancellation.py
```

The demo's expected output is:

```text
transform: retained=1, replay_inserted=1, final=2
before_store: retained=1, replay_inserted=1, final=2
before_commit: retained=1, replay_inserted=1, final=2
after_commit: retained=2, replay_inserted=0, final=2
thread_sql: retained=1, replay_inserted=1, final=2
```

The values are observed row counts from these controlled local runs, not latency measurements. Every final row is checked for its body, exact SHA-256 digest, and expected terms, so two rows with incorrect metadata would not pass. The probe uses assertions as experimental checks; run Python normally, without `-O`, which disables assertions. Do not run these global monkeypatch experiments concurrently in the same interpreter.

## 2.7.2.7 Extend the recovery argument yourself

First predict the result before changing the experiment: pause after b commits, cancel, replay the same three deliveries twice, and inspect the second replay. Which work repeats, and which stored result must remain fixed?

**Solution:** both successful replays prepare and acknowledge three deliveries. Neither inserts a new row because both identities already exist with matching bodies. The final table remains a and b with the same metadata. Transform execution repeats; only its local persistence effect is deduplicated. You can implement this variation by running `ingest(replay_source(), path)` once more after `run_case`, then checking inserted is zero, acknowledged is three, and the four-column stored rows are unchanged.

Now change b's body on replay while keeping its ID. Why is ignoring the duplicate insufficient, and what should a robust ingestion service report?

**Solution:** ignoring identity conflicts would let the caller believe the new content was ingested while the old content remained stored. The existing body comparison must reject the import; the earlier committed body remains. A service needs an explicit revision or conflict policy before accepting such updates. Retrying does not resolve an inconsistent identity assignment.

Finally, replace the local transform with a paid remote operation. The remote service completes it, but cancellation prevents the local row from committing. What additional mechanism would prevent paying for an identical replay?

**Solution:** local SQLite uniqueness cannot prevent a remote request that happens before the local insert. You need a documented remote deduplication/idempotency protocol with stable request identities and suitable retention semantics, or a durable workflow that records and reconciles remote outcomes. Whether either is available depends on the service. This drill proves neither a remote exactly-once guarantee nor safe recovery of an unreplayable source.

Stopping work safely means preserving responsibility until its tasks, connection, and source have settled. Resuming safely means expecting committed work to survive even when its acknowledgment did not, then choosing a replay rule that makes that uncertainty harmless.

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks](https://docs.python.org/3.13/library/asyncio-task.html). The Task cancellation, Task groups, and Timeouts sections support cooperative cancellation, group settlement, and timeout conversion/rescheduling. Tested runtime: CPython 3.13.11; the online 3.13 documentation includes later maintenance updates.
- Python Software Foundation, [contextlib.aclosing](https://docs.python.org/3.13/library/contextlib.html#contextlib.aclosing). Supports deterministic awaited async-generator closure in the enclosing context.
- Omnilib, [aiosqlite 0.21.0 connection implementation](https://github.com/omnilib/aiosqlite/blob/v0.21.0/aiosqlite/core.py). The run, _execute, commit, rollback, close, and create_function implementations support the version-specific queued-call, connection, and worker-thread reasoning. The probe uses this exact package version.
- Python Software Foundation, [sqlite3.Connection.create_function](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Connection.create_function) and [loop.call_soon_threadsafe](https://docs.python.org/3.13/library/asyncio-eventloop.html#asyncio.loop.call_soon_threadsafe). Support registered SQL callbacks and scheduling event-loop work from the database thread.
- SQLite project, [Transaction](https://www.sqlite.org/lang_transaction.html) and [UPSERT](https://www.sqlite.org/lang_upsert.html). Support commit/rollback distinctions and uniqueness-triggered DO NOTHING behavior. Exact body validation and the replay policy are application code; local SQLite version tested: 3.45.1.

Verification: executed on Linux with CPython 3.13.11, aiosqlite 0.21.0, SQLite 3.45.1, and pytest 9.0.2. All 11 cancellation/replay cases passed with asyncio debug enabled and unrelated pytest plugin auto-loading disabled. Running them alongside the unchanged 15 ingestion cases produced 26 passing cases. The demo produced the five outputs shown above. Checks covered external cancellation and timeout at all five gates, awaited source cleanup, rejection of further SQL on the old connection, termination of its driver thread, absence of named ingestion children, committed rows through fresh connections, and replayed body/digest/terms integrity. Primary sources, local links/anchors, numbering, ASCII widths, whitespace, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. Unverified boundaries include cancellation during the actual COMMIT instruction, repeated cancellation of cleanup, concurrent cleanup failures, permanent database stalls, process/power failure, multiple import processes, unreplayable sources, and remote side effects. No timing, throughput, or memory-byte guarantee was measured.

Verified on: 2026-12-10
