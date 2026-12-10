<a id="topic-2-7-1"></a>

# 2.7.1 Implement a bounded async ingestion worker

The document service can now control how many jobs exist. The next requirement is an import that reads documents, prepares searchable metadata, and saves it. A transform finishing does not mean the document reached storage. If storage slows down, completed transforms can become the new unbounded backlog.

We will build the whole path and make both waiting places explicit. A bounded input queue feeds fixed transform workers; a bounded output queue feeds one database writer. The import is successful only after the writer has committed every acknowledged document and the owned tasks have stopped.

**Scope:** [2.7.1 Implement a bounded async ingestion worker](README.md#topic-2-7-1): incremental input, bounded queues and worker population, deterministic preparation, real SQLite persistence, duplicate identity policy, ordered draining, and failure evidence. The separate [2.7.2 drill](README.md#topic-2-7-2) will cancel this implementation during processing and verify closure and safe resumption. Writing this solution does not mark either drill mastered.

**Prerequisites:** [2.3.6 Queue accounting](QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6), [2.6.3 Task bounds](QA-2.6.3-bounded-concurrency-and-task-leaks.md#topic-2-6-3), [2.6.2 Cancellation ownership](QA-2.6.2-cancellation-cleanup-and-timeout-propagation.md#topic-2-6-2), and the real database evidence in [2.4.5](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5). A transaction groups database changes until commit or rollback; a cursor carries one SQL operation's result.

**Setup:** CPython 3.13.11, Linux, aiosqlite 0.21.0, pytest 9.0.2. Python 3.13 queue shutdown is required. aiosqlite executes SQLite operations on a connection-owned thread through an async interface; it does not make synchronous SQL execute on the event-loop thread. All source documents are hypothetical local fixtures. No model, vector database, remote API, or throughput benchmark is used.

## 2.7.1.1 Decide what one ingested document means

Start with three input deliveries: a with body `One TWO`, b with `two Three`, and a again with `One TWO`. We want two stored identities. Each stores its original body, a SHA-256 content digest, and sorted unique lowercase whitespace-separated terms. For a the terms are `one` and `two`; for b they are `three` and `two` in sorted order.

This is deliberately simple preparation, not an embedding model or a production tokenizer. The digest records the exact UTF-8 body bytes. Duplicate identity is checked against the stored body itself, not a claim that hash collisions are impossible.

An ID identifies immutable content in this drill. Repeating a with the same body is allowed and changes nothing. Repeating a with another body is an error. Without that rule, concurrent transforms could complete out of input order and make “last source occurrence wins” false. Choosing immutable identities avoids hiding that ordering problem behind an upsert.

**Try it:** the second a contains `one two` instead. Are its terms enough to establish that this is the same document?

**Answer:** no. Its normalized terms match, but the original body differs. This drill rejects that identity conflict. A real revisioned document system would need an explicit revision/conflict policy rather than silently selecting whichever transform finished last.

## 2.7.1.2 Put a bound on both sides of preparation

The simplest real pipeline is a producer, transforms, and a writer. The producer is the caller's ingestion task, not one task per input. It awaits each queue insertion before requesting more input. Workers similarly await output admission before taking another document.

```text
owned source -> bounded inbox -> W transform workers
                                      |
                                      v
                              bounded write queue
                                      |
                                      v
                           one writer -> SQLite commit
```

Use two transform workers and one place in each queue. If both workers wait in preparation, the inbox can hold one more document and the producer can hold one while awaiting put. Pulling the next document now stops. If instead the writer stalls, its queue fills, workers keep their prepared documents while waiting to enqueue, and the pressure eventually reaches that same producer.

For input capacity I, output capacity O, and W workers, the local pipeline can hold up to I + O + W + 2 document positions: inbox entries, output entries, one per worker, one held by the writer, and one held by the producer. These are job positions, not independent payload copies or a byte/RSS guarantee. The source's own buffering and a custom transform's allocations remain outside that count.

We cap IDs and body size before admission to keep each default job reasonably small. That check does not prevent an upstream reader from first allocating an oversized body; a real file/network reader must enforce its own incremental size limit. Workers must finish their owned work before returning and must not independently cancel their worker task or detach children; TaskGroup does not treat a child-only cancellation as an ordinary failure that stops its siblings.

## 2.7.1.3 Give each queue acknowledgment a precise meaning

When a transform takes a document, inbox.get removes it from the waiting buffer. Its unfinished-work count remains until task_done. We acknowledge that input after the transform has placed its result in the write queue. The input stage is then complete, but persistence may still be pending.

The writer acknowledges its queue entry only after the per-document transaction commits. Consequently, draining the input queue is not the final success condition. We must also stop the transforms, close output admission, drain writer accounting, and await the writer.

```python
# Partial worker structure; complete definitions follow below.
document = await inbox.get()
try:
    prepared = await transform(document)
    await writes.put(prepared)
finally:
    inbox.task_done()
```

The finally pairs one successful get with one task_done even if processing fails. That pairing maintains queue accounting; it is not a declaration that a failed transform succeeded. The TaskGroup propagates failures and cancels its remaining work, so no successful report is returned on that path.

On normal input exhaustion, inbox.shutdown prevents further puts while allowing queued items to drain. After all transforms stop, writes.shutdown permits the writer to finish its remaining entries and then exit on QueueShutDown. Immediate shutdown would discard waiting work and is not this success path.

## 2.7.1.4 Write one transaction at a time without pretending the whole import is atomic

One writer owns all ingestion SQL use of one connection. This avoids multiple tasks interleaving transaction steps on that connection. aiosqlite serializes individual database calls, but that alone would not make several tasks' multi-call transaction logic independent.

The writer inserts a new row using parameter binding. On an existing ID, it leaves the row unchanged, reads its stored body, and checks the immutable-identity rule. It commits an accepted new or duplicate delivery, then increments acknowledgment counts. A conflict raises before commit; the outer cleanup rolls back the outstanding transaction.

A successful commit for a does not roll back if b later fails. The database can contain an acknowledged prefix or subset after a failed import. Transform completion order is not source order. Our report counts accepted deliveries, prepared deliveries, committed acknowledgments, and newly inserted rows separately; the three-input example should report 3 / 3 / 3 / 2.

Trace a first: inserting ID a with body One TWO returns an inserted-row count of one, then commit permits acknowledgment. On replay, DO NOTHING returns zero inserted rows; the stored body still equals One TWO, so commit permits another acknowledgment without a new row. A changed body fails that comparison, leaving the original committed row intact.

The repeat-safe identity rule is groundwork for recovery, not a completed proof of cancellation safety. A cancellation can occur near a commit/acknowledgment boundary, and an async database call can remain queued/running in its worker thread after a coroutine stops waiting. The next drill will investigate that boundary with this actual implementation.

## 2.7.1.5 Construct the worker and its store

Save ingestion.py in a fresh project. Document and Prepared are frozen records. Custom transforms are trusted collaborators: they must preserve the Document identity/body, return bounded prepared output, and obey the worker lifecycle rule. The default transform is small CPU work; declaring it async does not parallelize that computation or make a large CPU operation suitable for the event loop.

```python file=ingestion.py
import asyncio
from contextlib import aclosing
from dataclasses import dataclass
import hashlib
import json
import re
from types import AsyncGeneratorType
import aiosqlite


@dataclass(frozen=True)
class Document:
    key: str
    body: str


@dataclass(frozen=True)
class Prepared:
    document: Document
    digest: str
    terms_json: str


@dataclass
class Report:
    accepted: int = 0
    prepared: int = 0
    acknowledged: int = 0
    inserted: int = 0
    active: int = 0
    peak_active: int = 0
    peak_inbox: int = 0
    peak_writes: int = 0


class ContentConflict(ValueError):
    pass


def validate(document):
    if not isinstance(document, Document):
        raise ValueError("source must yield Document records")
    if not isinstance(document.key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", document.key):
        raise ValueError("invalid document key")
    if not isinstance(document.body, str) or not document.body.strip():
        raise ValueError("document body must not be blank")
    if len(document.body.encode("utf-8")) > 4096:
        raise ValueError("document body exceeds 4096 UTF-8 bytes")


async def prepare(document):
    digest = hashlib.sha256(document.body.encode("utf-8")).hexdigest()
    terms = sorted(set(document.body.lower().split()))
    return Prepared(document, digest, json.dumps(terms, ensure_ascii=False))


async def store_one(connection, item):
    document = item.document
    async with connection.execute(
        "INSERT INTO documents(id, body, digest, terms) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(id) DO NOTHING",
        (document.key, document.body, item.digest, item.terms_json),
    ) as cursor:
        inserted = cursor.rowcount
    if not inserted:
        async with connection.execute("SELECT body FROM documents WHERE id = ?",
                                      (document.key,)) as cursor:
            existing = await cursor.fetchone()
        if existing is None or existing[0] != document.body:
            raise ContentConflict("document ID already has different content")
    await connection.commit()
    return inserted


async def ingest(source, database, *, workers=2, capacity=2, transform=prepare):
    if not isinstance(source, AsyncGeneratorType):
        raise TypeError("source must be an owned native async generator")
    async with aclosing(source):
        if type(workers) is not int or not 1 <= workers <= 32:
            raise ValueError("workers must be an integer from 1 through 32")
        if type(capacity) is not int or not 1 <= capacity <= 1024:
            raise ValueError("capacity must be an integer from 1 through 1024")
        inbox, writes = asyncio.Queue(capacity), asyncio.Queue(capacity)
        report = Report()
        async with aiosqlite.connect(database, autocommit=False) as connection:
            try:
                async with connection.execute(
                    "CREATE TABLE IF NOT EXISTS documents ("
                    "id TEXT NOT NULL PRIMARY KEY, body TEXT NOT NULL, "
                    "digest TEXT NOT NULL, terms TEXT NOT NULL)"
                ):
                    pass
                await connection.commit()

                async def worker():
                    while True:
                        try:
                            document = await inbox.get()
                        except asyncio.QueueShutDown:
                            return
                        report.active += 1
                        report.peak_active = max(report.peak_active, report.active)
                        try:
                            item = await transform(document)
                            if not isinstance(item, Prepared) or item.document != document:
                                raise ValueError("transform must preserve the Document")
                            report.prepared += 1
                            await writes.put(item)
                            report.peak_writes = max(report.peak_writes, writes.qsize())
                        finally:
                            report.active -= 1
                            inbox.task_done()
                            document = item = None

                async def writer():
                    while True:
                        try:
                            item = await writes.get()
                        except asyncio.QueueShutDown:
                            return
                        try:
                            report.inserted += await store_one(connection, item)
                            report.acknowledged += 1
                        finally:
                            writes.task_done()
                            item = None

                async with asyncio.TaskGroup() as group:
                    writer_task = group.create_task(writer(), name="ingest-writer")
                    worker_tasks = [group.create_task(worker(), name=f"ingest-transform:{index}")
                                    for index in range(workers)]
                    async for document in source:
                        validate(document)
                        await inbox.put(document)
                        report.accepted += 1
                        report.peak_inbox = max(report.peak_inbox, inbox.qsize())
                    inbox.shutdown()
                    await inbox.join()
                    await asyncio.gather(*worker_tasks)
                    writes.shutdown()
                    await writes.join()
                    await writer_task
                return report
            finally:
                await connection.rollback()
```

The caller's task produces input and later coordinates draining. Exactly W transform tasks and one writer task are created, independent of the document count. Each awaited SQL/cursor operation is performed sequentially by the writer, rather than creating a task per insert and pushing an uncontrolled backlog into the database driver's internal queue.

The connection uses Python 3.12+'s explicit autocommit=False behavior, forwarded by the pinned aiosqlite version. Schema setup commits before worker admission. After the task group settles, finally rolls back the remaining transaction; already committed document rows stay committed. The connection's async context then closes it. This schema setup is not a production migration system, and an incompatible preexisting schema should fail rather than be assumed supported.

Workers clear their document/item locals after handing off or failing, and the writer clears its item after acknowledgment accounting. This avoids retaining a previous prepared payload while a worker starts its next document. The database driver, source, and custom transform still need their own buffering limits; the local position count is not a claim about every referenced byte.

The report returns only on successful group completion. active counts workers holding a document through transformation and output admission, not merely code currently using CPU. Queue peaks are observations in this run, not independently enforced byte limits. If transform or storage fails, the group reports an exception; a partially populated report is not returned as success.

## 2.7.1.6 Run the three-delivery example against a real database

Save demo.py beside ingestion.py:

```python file=demo.py
import asyncio
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from ingestion import Document, ingest


async def documents():
    yield Document("a", "One TWO")
    yield Document("b", "two Three")
    yield Document("a", "One TWO")


async def main(path):
    report = await ingest(documents(), path, workers=2, capacity=1)
    assert (report.accepted, report.prepared, report.acknowledged, report.inserted) == (3, 3, 3, 2)
    print("accepted 3; prepared 3; acknowledged 3; inserted 2")


with TemporaryDirectory() as directory:
    path = Path(directory) / "index.db"
    asyncio.run(main(path), debug=True)
    connection = sqlite3.connect(path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 2
        assert connection.execute("SELECT terms FROM documents WHERE id='a'").fetchone()[0] == '["one", "two"]'
    finally:
        connection.close()
```

The final query uses a new connection after ingestion returns. It observes committed rows rather than a writer's uncommitted local view. Three acknowledgments and two rows are consistent: the repeated a delivery was accepted without inserting a second identity. Those counts say nothing about model quality or vector retrieval; this exercise stores deterministic metadata only.

## 2.7.1.7 Appendix: verify flow control and stored evidence

Save test_ingestion.py. The first backpressure test blocks both transforms; the second blocks the writer before a real store operation. In each case, an event signals that the source reached the expected held-document position. Assertions inspect state while the pipeline is still stalled, then release it and verify completion. No arbitrary sleep determines when to inspect.

```python file=test_ingestion.py
import asyncio
import hashlib
import json
from pathlib import Path
import sqlite3
import pytest
import ingestion
from ingestion import Document, ContentConflict, ingest, prepare


def run(scenario):
    async def guarded():
        async with asyncio.timeout(5):
            await scenario()
    asyncio.run(guarded(), debug=True)


async def source(values):
    for value in values:
        yield value


def rows(path):
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT id, body, digest, terms FROM documents ORDER BY id").fetchall()
    finally:
        connection.close()


def assert_no_ingestion_tasks():
    assert not [task for task in asyncio.all_tasks() if task.get_name().startswith("ingest-")]


def test_committed_duplicate_delivery(tmp_path):
    path = tmp_path / "index.db"
    async def scenario():
        report = await ingest(source([Document("a", "One TWO"), Document("b", "two Three"),
                                      Document("a", "One TWO")]), path, capacity=1)
        assert (report.accepted, report.prepared, report.acknowledged, report.inserted) == (3, 3, 3, 2)
        assert report.active == 0 and report.peak_active <= 2
        assert report.peak_inbox <= 1 and report.peak_writes <= 1
        assert_no_ingestion_tasks()
    run(scenario)
    stored = rows(path)
    assert len(stored) == 2
    assert stored[0][2] == hashlib.sha256(b"One TWO").hexdigest()
    assert json.loads(stored[0][3]) == ["one", "two"]


def test_empty_import(tmp_path):
    async def scenario():
        report = await ingest(source([]), tmp_path / "index.db")
        assert report.accepted == report.acknowledged == 0
        assert_no_ingestion_tasks()
    run(scenario)


@pytest.mark.parametrize("options", [{"workers": 0}, {"workers": True},
                                    {"capacity": 0}, {"capacity": True}])
def test_invalid_capacity_options(tmp_path, options):
    async def scenario():
        with pytest.raises(ValueError):
            await ingest(source([]), tmp_path / "index.db", **options)
        assert_no_ingestion_tasks()
    run(scenario)


@pytest.mark.parametrize("document", [Document("bad/key", "body"), Document("a", " "),
                                      Document("a", "x" * 4097)])
def test_invalid_document(tmp_path, document):
    async def scenario():
        with pytest.raises(ExceptionGroup) as caught:
            await ingest(source([document]), tmp_path / "index.db")
        assert any(isinstance(error, ValueError) for error in caught.value.exceptions)
        assert_no_ingestion_tasks()
    run(scenario)


def test_transform_backpressure_reaches_source(tmp_path):
    async def scenario():
        started, held = asyncio.Event(), asyncio.Event()
        release = asyncio.Event()
        pulled = []
        active = 0
        async def documents():
            for index in range(12):
                pulled.append(index)
                if len(pulled) == 4:
                    held.set()
                yield Document(str(index), "body")
        async def transform(document):
            nonlocal active
            active += 1
            if active == 2:
                started.set()
            await release.wait()
            return await prepare(document)
        task = asyncio.create_task(ingest(documents(), tmp_path / "index.db",
                                          workers=2, capacity=1, transform=transform))
        try:
            await started.wait()
            await held.wait()
            assert pulled == [0, 1, 2, 3] and not task.done()
            children = [t for t in asyncio.all_tasks() if t.get_name().startswith("ingest-")]
            assert len(children) == 3
        finally:
            release.set()
            report = await task
        assert report.acknowledged == 12
        assert_no_ingestion_tasks()
    run(scenario)


def test_writer_backpressure_reaches_source(tmp_path, monkeypatch):
    original = ingestion.store_one
    async def scenario():
        release, held = asyncio.Event(), asyncio.Event()
        pulled = []
        async def blocked_store(connection, item):
            await release.wait()
            return await original(connection, item)
        monkeypatch.setattr(ingestion, "store_one", blocked_store)
        async def documents():
            for index in range(12):
                pulled.append(index)
                if len(pulled) == 6:
                    held.set()
                yield Document(str(index), "body")
        task = asyncio.create_task(ingest(documents(), tmp_path / "index.db", workers=2, capacity=1))
        try:
            await held.wait()
            assert len(pulled) == 6 and not task.done()
        finally:
            release.set()
            report = await task
        assert report.acknowledged == 12
        assert_no_ingestion_tasks()
    run(scenario)


def test_transform_failure_closes_source_and_settles_group(tmp_path):
    async def scenario():
        closed = []
        async def documents():
            try:
                for index in range(10):
                    yield Document(str(index), "body")
            finally:
                closed.append(True)
        async def broken(document):
            raise RuntimeError("transform failed")
        with pytest.raises(ExceptionGroup) as caught:
            await ingest(documents(), tmp_path / "index.db", transform=broken)
        assert any(isinstance(error, RuntimeError) for error in caught.value.exceptions)
        assert closed == [True]
        assert_no_ingestion_tasks()
    run(scenario)


def test_source_failure_settles_group(tmp_path):
    async def scenario():
        async def documents():
            yield Document("a", "body")
            raise LookupError("source failed")
        with pytest.raises(ExceptionGroup) as caught:
            await ingest(documents(), tmp_path / "index.db")
        assert any(isinstance(error, LookupError) for error in caught.value.exceptions)
        assert_no_ingestion_tasks()
    run(scenario)


def test_conflicting_immutable_identity_preserves_stored_body(tmp_path):
    path = tmp_path / "index.db"
    async def scenario():
        await ingest(source([Document("a", "original")]), path)
        with pytest.raises(ExceptionGroup) as caught:
            await ingest(source([Document("a", "changed")]), path)
        assert any(isinstance(error, ContentConflict) for error in caught.value.exceptions)
        assert_no_ingestion_tasks()
    run(scenario)
    assert rows(path)[0][1] == "original"


def test_completed_import_can_be_replayed_without_new_rows(tmp_path):
    path = tmp_path / "index.db"
    async def scenario():
        documents = [Document("a", "first"), Document("b", "second")]
        first = await ingest(source(documents), path)
        second = await ingest(source(documents), path)
        assert first.inserted == 2
        assert second.inserted == 0 and second.acknowledged == 2
        assert_no_ingestion_tasks()
    run(scenario)
    assert len(rows(path)) == 2
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install aiosqlite==0.21.0 pytest==9.0.2
.venv/bin/python demo.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

The expected demo output is `accepted 3; prepared 3; acknowledged 3; inserted 2`. The suite contains fifteen cases, including the four capacity-option and three invalid-document cases. It uses real database writes, fresh connections for stored-state inspection, and controlled stalls to check both backpressure paths. Asyncio debug mode and a five-second cooperative guard are enabled; no processing-rate or memory-byte threshold is asserted.

## 2.7.1.8 Finish the drill by defending the boundaries

The schema does not record a preparation-algorithm version. Changing tokenization or derived metadata requires an explicit reindex/version policy: replaying an identical body currently leaves its existing derived fields unchanged.

The single writer makes transaction ownership clear and can become the throughput bottleneck. Increasing transform workers will not fix a saturated writer; it can merely fill the output queue sooner. Batching commits may reduce overhead but changes acknowledgment granularity and recovery behavior. Measure the actual workload before changing that policy.

The database records completed deliveries; it does not durably own the in-memory inbox or source cursor. A failed process can lose buffered work. Completed-import replay is tested here, but safe replay after cancellation or a commit acknowledgment race still needs evidence. A replayable source, immutable identity, and fresh task/queue lifetimes give the next drill a concrete starting point without pretending that proof is already complete.

**Independent exercise:** use two workers with two inbox places and one output place. The writer holds one row and stalls. How many document positions can this local pipeline retain before producer backpressure stops additional input? Which returned count would establish committed processing on a successful run?

**Solution:** at most 2 + 1 + 2 + 2 = 7 positions under the stated model: inbox, output queue, two workers, the writer, and one producer-held item. A successful report's acknowledged count records deliveries whose store operation committed before acknowledgment. accepted and prepared alone are insufficient. That count remains distinct from inserted because identical repeated IDs can be acknowledged without creating rows.

The ingestion worker is complete when its waiting work, transaction owner, and acknowledgment boundaries are all visible. Keep those boundaries explicit, and a later cancellation test can investigate a real recovery question instead of merely hoping that every queue eventually empties.

## Sources

- Python Software Foundation, [Python 3.13: asyncio queues](https://docs.python.org/3.13/library/asyncio-queue.html). Supports bounded put/get behavior, task_done/join accounting, and non-immediate shutdown semantics.
- Python Software Foundation, [Python 3.13: Task groups](https://docs.python.org/3.13/library/asyncio-task.html#task-groups). Supports grouped failure propagation, sibling settlement, and the child-cancellation qualification used in the worker contract.
- Omnilib, [aiosqlite documentation](https://aiosqlite.omnilib.dev/en/stable/) and [aiosqlite 0.21.0 connection implementation](https://github.com/omnilib/aiosqlite/blob/v0.21.0/aiosqlite/core.py). Support the async cursor/connection lifecycle, per-connection worker thread, and forwarding of SQLite connection options; local behavior is exercised with 0.21.0.
- Python Software Foundation, [Python 3.13: sqlite3 transaction control](https://docs.python.org/3.13/library/sqlite3.html#sqlite3.Connection.autocommit), and SQLite project, [UPSERT](https://www.sqlite.org/lang_upsert.html). Support explicit transaction handling and the DO NOTHING duplicate path; immutable-body validation is application code.

Verification: executed on Linux with CPython 3.13.11, aiosqlite 0.21.0, SQLite 3.45.1, and pytest 9.0.2 in a fresh virtual environment. The complete demo reported 3 accepted, 3 prepared, 3 acknowledged, and 2 inserted deliveries/rows as expected. All 15 cases passed with asyncio debug enabled and unrelated plugin auto-loading disabled; collection confirmed the expected cases. Tests inspected committed rows through fresh connections, stalled transforms and the real writer path to check producer backpressure, checked fixed child-task population, failure settlement/source closure, immutable-content conflicts, and completed-import replay. All 6 primary reference URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Cancellation during processing, close/commit acknowledgment races, and safe restart after cancellation remain for 2.7.2. Crash recovery, multiple import processes, model quality, throughput, and byte/RSS limits were not verified.

Verified on: 2026-12-10
