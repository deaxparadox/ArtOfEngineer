<a id="topic-2-3-5"></a>

# 2.3.5 Async database sessions

An async endpoint inserts two documents. The first insert reaches the database, the second fails, and the handler reports an error. Was the first document committed? Another endpoint shares one session between concurrent tasks and gets transaction-state errors. A third returns an ORM object that tries to fetch missing data after the request's session has closed.

These problems concern ownership, not merely where to put `await`. We need to distinguish the application-wide database machinery, one operation's session state, the database transaction, and the values that may safely outlive that session.

**Scope:** [2.3.5 Async database sessions](README.md#topic-2-3-5): SQLAlchemy AsyncEngine, session factories, task-local AsyncSession ownership, flush/commit/rollback, explicit loading, result snapshots, connection capacity, cancellation boundaries, and engine shutdown. The implementation is a small document store with real SQLite integration checks. It does not establish PostgreSQL behavior or provide an authentication, migration, or distributed-transaction system.

**Prerequisites:** async cleanup and task ownership from [2.3.1](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1) and [2.3.2](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2), cancellation boundaries from [2.3.3](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), and basic type annotations from [2.1.15](QA-2.1.15-typing-and-protocol.md#topic-2-1-15). The existing [Python 27.5 SQLAlchemy overview](../python/p2c27.5-sqlalchemy-overview.md) introduced SQL construction and mapping; necessary session and transaction vocabulary is developed here before use.

**Setup:** CPython 3.13.11, SQLAlchemy 2.0.51 with its asyncio extra, and aiosqlite 0.21.0. These are experiment versions, not a claim about the latest releases. Verification uses SQLite 3.45.1 on Linux. Use a new scratch directory and virtual environment, not global or repository dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install 'SQLAlchemy[asyncio]==2.0.51' aiosqlite==0.21.0
```

Commands use POSIX virtual-environment paths; Windows uses `Scripts\python.exe`. Save the complete script and tests in that scratch directory. Partial fragments are labeled. All database files are temporary and disposed before their directories are removed. The SQLite connection setting `autocommit=False` below requires the Python 3.12+ driver support supplied by this setup. No real remote database, application server, or production load is exercised.

## 2.3.5.1 Separate engine, connection, session, and transaction

A **database connection** is an active communication channel to a database. For SQLite it reaches a local database library/file; for a server database it commonly owns a network connection. A **connection pool** reuses such connections and limits how many are available under its configuration.

An SQLAlchemy **engine** combines database/driver configuration with connection-management machinery. AsyncEngine exposes asynchronous access through a compatible dialect and driver. A **dialect** adapts SQL and connection behavior to a database/driver combination. An application can normally share its engine and session factory across operations on the intended event loop; creating an engine for every request creates unnecessary pools and unclear shutdown ownership.

A **session** is a mutable object representing one unit of ORM work. **ORM**, object-relational mapping, means mapping Python objects to database rows. The session tracks loaded objects, pending changes, and transaction state. Its **identity map** associates a mapped class and primary key with a loaded object so repeated access can refer to that same Python instance within the session. It is not a process-wide cache that automatically refreshes every row.

A **transaction** groups database operations under a commit/rollback boundary. **Commit** asks the database to complete those changes; **rollback** abandons uncommitted changes under the database's transaction rules. The session coordinates that work, but the database supplies its actual atomicity and isolation guarantees. A session is not synonymous with a permanently checked-out connection or an already committed transaction.

```text
application owns AsyncEngine and session factory
                   |
                   v
one task owns AsyncSession and unit of work
                   |
                   v
session acquires connection as database work begins
                   |
                   v
transaction commits or rolls back; connection is released
```

Connection acquisition is generally demand-driven. Merely creating a session does not prove that it has reserved a connection; executing database work may acquire one and begin transaction state. A session can span more than one sequential transaction, but keep the unit-of-work boundary explicit rather than allowing a request to hold it indefinitely.

SQLAlchemy's rule is a Session per thread and an AsyncSession per concurrent task. Sharing one AsyncSession through `gather` is not safe merely because all tasks use one loop thread. Their awaits permit interleaving changes to the same session's transaction and object state. Share the factory; have each independently owned operation obtain its own session.

## 2.3.5.2 Put commit responsibility at the operation boundary

Suppose a batch must insert B and C together. If each helper commits its own row, B can remain after C fails. If the batch owns one transaction and helpers only stage/flush changes, an ordinary failure before commit can roll back the batch.

The critical partial boundary is:

```python
# Partial fragment; factory and Document are defined later.
async with factory.begin() as session:
    session.add(Document(key="B", title="Beta"))
    await session.flush()
    session.add(Document(key="C", title="Gamma"))
    await session.flush()
```

`factory` is an `async_sessionmaker`, a configured constructor for new sessions. Its `begin()` context creates a session and transaction together. On normal exit it commits; on an exception it rolls back; it also closes the session. The code must not report successful completion until that context has exited successfully, because commit itself can fail.

`add` records a pending ORM object and is not awaited. **Flush** sends pending changes as SQL within the current transaction; it is awaited because it can require database I/O. A successful flush is not a successful commit. The first row can have reached SQLite while remaining uncommitted and therefore subject to rollback when the second flush fails.

SQLAlchemy can also **autoflush**, meaning flush pending changes before certain queries or operations. A database error may therefore surface at a later query rather than the line that first changed the Python object. The explicit flushes here make the write boundaries visible; a production batch may flush once rather than once per row when the intended behavior permits it.

The related contexts have different contracts:

| Expression | Ownership supplied | Commit on ordinary exit? |
| --- | --- | --- |
| `async with factory() as session` | Session lifetime | No automatic commit |
| `async with session.begin()` | Transaction on that session | Yes, if it exits successfully |
| `async with factory.begin() as session` | New session plus transaction | Yes, if it exits successfully |

Closing a session releases its transactional resources and rolls back outstanding transactional work; it does not silently commit it. Conversely, explicitly committing halfway through a multi-step operation creates a real boundary that later rollback cannot undo.

Sessions normally use **autobegin**: a first operation can create logical transaction state automatically. A query before an explicit `session.begin()` can therefore leave the session already in a transaction. Do not wrap an arbitrarily reused session in begin and assume it is idle. Create the operation boundary before its database work, or deliberately complete the earlier transaction.

### 2.3.5.2.1 Recover from a failed flush deliberately

A constraint failure such as a duplicate primary key becomes SQLAlchemy IntegrityError. A **primary key** identifies a row uniquely; the database enforces its uniqueness. After a flush fails, a session being reused manually needs an explicit rollback before further work, even if the driver already rolled back the failed database transaction. SQLAlchemy must also reset its own transaction state.

The preferred operation-owned context handles that rollback while the exception escapes. Catch IntegrityError outside the context if the surrounding policy needs to translate it, so the transaction manager first sees the failure and unwinds. Catching it inside and continuing to issue queries in the failed session invites PendingRollbackError instead of recovery.

Do not label every IntegrityError “duplicate document.” It can represent a different integrity constraint, such as an invalid required value. The example reports the category for teaching and verifies resulting state; a real API should classify the actual expected constraint through the database/driver's documented diagnostics without exposing internal SQL or sensitive parameters.

**Try it:** B was flushed, C then violates a constraint, and the operation-owned transaction rolls back. Can a new session see B as a successfully committed row?

**Answer:** not from this failed transaction. B's flush was provisional. The integration test uses a real second session after rollback to check that absence, rather than infer atomicity from an exception message alone.

## 2.3.5.3 Know which attribute access can require database work

An ORM object can contain already loaded values and values that would require another query. **Expiration** marks an attribute for reloading; **lazy loading** delays loading related data until access. Ordinary `row.title` syntax has no explicit await, so relying on it to initiate unexpected I/O is problematic in async code.

SQLAlchemy recommends `expire_on_commit=False` for many AsyncSession patterns so already loaded values remain accessible after commit. It does not fetch every relationship, prevent staleness, or make a detached object a live database view. A **detached** object is no longer associated with its session; unloaded values cannot magically obtain a new owner and connection.

Use explicit loading where the operation needs it. `await session.refresh(row, ["title"])` reloads a named attribute under the async session. For relationships, SQLAlchemy offers eager-loading strategies and AsyncAttrs awaitable attribute access; choose them according to the query shape and make the intended I/O visible. An unexpected MissingGreenlet error can signal attempted I/O outside the async bridge expected by the ORM, not a request to wrap every ORM object in `to_thread`.

The partial identity/refresh experiment is:

```python
# Partial fragment within an owned session.
first = await session.get(Document, "A")
second = await session.get(Document, "A")
assert first is second
await session.refresh(first, ["title"])
```

`get` retrieves by primary key and can use the session's identity map when appropriate. The identity assertion concerns two references held in this session, not every object representing A across the application. `refresh` deliberately asks for database state rather than assuming a previously loaded title is perpetually current.

Our read helper will copy loaded key/title values into a frozen dataclass before leaving the session. That **snapshot value** has no ORM loading behavior and can safely be inspected after the session closes. It does not guarantee future freshness or authorize access to the document; those are separate contracts.

Not every method needs await. `session.add` stages state; `session.get`, `flush`, `commit`, `rollback`, and `refresh` may perform I/O and are awaited. Buffered query results can expose ordinary synchronous accessors after the awaited execution has obtained data. Streaming results have a different consumption/lifetime interface; check it before treating a returned result as a fully buffered list.

## 2.3.5.4 Build a small store with a real rollback boundary

The database contains Documents identified by short string keys. SQLAlchemy's `Mapped[str]` annotations describe mapped Python attributes; `mapped_column` supplies their schema mapping. `DeclarativeBase` gives the model a shared metadata collection describing its tables. These are ORM declarations, not runtime validation of arbitrary request bodies.

We want primary-key uniqueness and nonempty bounded key/title values enforced by the database. SQLite does not enforce a String length parameter as a portable application-length validator, so the model includes explicit check constraints for these lengths as well as non-null columns. Whitespace-only titles are allowed by this narrow schema; richer business validation belongs above it. There is no tenant or permission model in this exercise.

The operation accepts a small list/tuple of at most eight trusted key/title pairs. Each row is explicitly flushed, and the returned snapshots leave the function only after commit. A duplicate key on the second row must roll back the first row, and a later operation using a fresh session must still work.

### 2.3.5.4.1 Complete runnable implementation

Save as `async_documents.py`. Run `.venv/bin/python async_documents.py` after installing the dependencies. Schema creation is for the temporary example; production schema evolution needs migrations rather than running create_all as a deployment strategy.

```python
import asyncio
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import CheckConstraint, String, URL, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("length(key) BETWEEN 1 AND 32", name="document_key_length"),
        CheckConstraint("length(title) BETWEEN 1 AND 128", name="document_title_length"),
    )
    key: Mapped[str] = mapped_column(String(32), primary_key=True, nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)


@dataclass(frozen=True)
class DocumentView:
    key: str
    title: str


def make_database(path):
    engine = create_async_engine(
        URL.create("sqlite+aiosqlite", database=str(path)),
        connect_args={"autocommit": False},
        pool_size=2,
        max_overflow=0,
        pool_timeout=1,
    )
    factory = async_sessionmaker(engine, expire_on_commit=False)
    return engine, factory


async def initialize(engine):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


async def create_batch(factory, entries):
    if not isinstance(entries, (list, tuple)) or len(entries) > 8:
        raise ValueError("provide at most eight key/title pairs in a list or tuple")
    entries = tuple(entries)
    views = []
    async with factory.begin() as session:
        for key, title in entries:
            row = Document(key=key, title=title)
            session.add(row)
            await session.flush()
            views.append(DocumentView(row.key, row.title))
    return views


async def get_document(factory, key):
    async with factory() as session:
        row = await session.get(Document, key)
        if row is None:
            return None
        return DocumentView(row.key, row.title)


async def list_documents(factory):
    async with factory() as session:
        rows = (await session.scalars(select(Document).order_by(Document.key))).all()
        return [DocumentView(row.key, row.title) for row in rows]


async def main():
    with TemporaryDirectory() as directory:
        engine, factory = make_database(Path(directory) / "documents.db")
        try:
            await initialize(engine)
            print("committed:", await create_batch(factory, [("A", "Alpha")]))
            try:
                await create_batch(factory, [("B", "Beta"), ("A", "Duplicate")])
            except IntegrityError:
                print("batch failed: IntegrityError")
            print("B after rollback:", await get_document(factory, "B"))
            await create_batch(factory, [("C", "Gamma")])
            async with asyncio.TaskGroup() as group:
                first = group.create_task(get_document(factory, "A"))
                second = group.create_task(get_document(factory, "C"))
            print("parallel read titles:", [first.result().title, second.result().title])
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main(), debug=True)
```

`URL.create` constructs the SQLite URL from the path without manually interpolating URL punctuation. `autocommit=False` explicitly selects Python's non-legacy SQLite transaction control; this is a driver setting for the stated versions, not SQLAlchemy's old ORM autocommit behavior. It avoids silently relying on legacy differences in when SQLite starts transactions for reads and schema operations. Other databases/drivers require their own configuration.

The configured file-backed SQLite pool permits two connections and no overflow. `pool_timeout=1` limits a pool-checkout wait under this pool's rules; it is not a one-second SQL statement timeout, commit deadline, or hard response-time guarantee. The numerical values are fixture limits, not production sizing advice.

`initialize` uses `connection.run_sync` to adapt SQLAlchemy's metadata operation through its async connection bridge. It does not start a general-purpose worker thread for arbitrary blocking code. Using that bridge to call unrelated synchronous network functions could still block the loop; use the offloading lesson's appropriate boundary instead.

`create_batch` builds its snapshot list inside the transaction but returns only after the context has committed and closed. If a flush or commit fails, the ordinary return is not reached. The shape/type cap is only a local batching bound; the pair values are trusted test inputs, and this is not a complete request-validation or authorization interface.

A read starts its own session and can begin a read transaction. Leaving `get_document` closes that session and releases its resources even if the result is None. Calling it from two Tasks gives those Tasks different sessions through the shared factory. Those independent reads are not one shared atomic snapshot across the two operations.

Expected output, with the first long value wrapped for readability, is:

```text
committed:
[DocumentView(key='A', title='Alpha')]
batch failed: IntegrityError
B after rollback: None
parallel read titles: ['Alpha', 'Gamma']
```

The script prints the first label and value on one line. B's absence is the crucial observation: its insert was flushed, but the duplicate A caused the batch transaction to roll back. C's later success demonstrates a new operation is not trapped in the failed session's state.

## 2.3.5.5 Keep database waits and cancellation within their real guarantees

An async interface allows the loop to make other progress while the driver waits; it does not make a slow query fast or remove database locks. aiosqlite supplies its asyncio interface through a worker thread and request queue for each connection. It is useful for this local integration exercise, not evidence that SQLite has a network-native nonblocking protocol. SQLite still permits only one writer at a time under its documented write-serialization model.

A long remote model call inside an open database transaction can hold a pooled connection and database resources while the application waits elsewhere. Move unrelated external work outside the transaction when the business invariant allows it. When a database update and an external effect must be coordinated, define a recovery protocol rather than hold a transaction open and assume cancellation provides atomicity across systems.

The cancellation test in the appendix inserts and flushes B, then waits on an Event before commit. Cancelling at that controlled point allows the transaction/session contexts to unwind; a new session verifies B is absent. This is evidence about ordinary cooperative unwinding before commit on this stack. It does not establish the outcome of cancellation during a networked commit, driver failure, process loss, or repeated cancellation interrupting cleanup.

A disconnect or timeout during commit can leave the application's knowledge incomplete even if the database completed the transaction. Do not blindly retry a non-idempotent operation based only on the local exception. Use the database/client's documented transaction state, operation identity, and reconciliation strategy, as the timeout lesson explained.

Pool exhaustion, database statement timeouts, lock waits, and application request deadlines also have different exception and clock boundaries. SQLAlchemy's pool TimeoutError is its own library exception type, not simply the built-in TimeoutError raised by an asyncio timeout scope. Preserve phase information in diagnostics instead of labelling every delay “slow SQL.”

**Try it:** a helper reads a document through an owned session, then awaits a 30-second provider request before closing that session. Even though the provider call is truly async, what capacity might still be occupied?

**Answer:** the read transaction can still hold a database connection and associated transaction resources. The loop remains able to run, but unrelated requests can run out of database capacity. Copy needed loaded values, close the read scope when appropriate, and separate the provider wait from database work unless the business contract requires a different design.

## 2.3.5.6 Match the session lifetime to the application operation

For independent work, create separate sessions. For changes that must commit together, keep one transaction owner and execute the associated session operations in a controlled sequential unit of work. Splitting each insert into a different task/session makes those commits independent; TaskGroup does not merge them into one database transaction.

Likewise, a long-lived session can retain stale identity-map state and an unclear transaction boundary. A short-lived session does not automatically guarantee the required isolation: database isolation levels, locking, optimistic conflict checks, and schema constraints still determine concurrent correctness. The later database chapter develops those mechanisms; “one session per task” is a state-ownership rule, not a lost-update prevention strategy.

An ORM object is also not a response serialization plan. Copy or explicitly load the needed values before closing the operation. `expire_on_commit=False` addresses one expiration behavior but neither eliminates all lazy loads nor ensures that values are current after other transactions commit. A deliberate snapshot object makes the application boundary clearer.

Dispose the engine with await during application shutdown after sessions/results have settled. Do not normally move a pooled AsyncEngine across unrelated event loops without following the documented disposal/pool rules. The tests create each engine inside its own test loop, close sessions there, and dispose it before deleting the SQLite file. Merely letting a garbage collector discover an async engine is not an explicit awaited shutdown contract.

**Independent exercise:** two TaskGroup children each open their own session and commit a required row. The second child fails after the first commits. The team expects TaskGroup cancellation to remove the first row. Identify the incorrect guarantee and propose the appropriate local transaction shape if both rows live in one database.

**Solution:** the TaskGroup coordinates task lifetimes, not independent database commits. A committed first transaction is not undone by cancelling its sibling. Put the two required writes under one operation-owned transaction and perform that session's work sequentially, letting any failure unwind that transaction before success is reported. If the writes cross databases or external services, a single local session does not supply the wider atomicity contract.

A session owns a conversation and its mutable ORM state; a transaction defines which database changes succeed together. Async code becomes dependable when those boundaries are explicit and the database's guarantees are kept distinct from the scheduler's.

## 2.3.5.7 Appendix: real database integration checks

Save as `test_async_documents.py`. Run `.venv/bin/python -W error::RuntimeWarning -m unittest -v test_async_documents.py`. Each test has a separate file-backed SQLite database, its own engine and loop, and real session/transaction operations. No database operation is mocked. Pool waiting is tested by holding both configured connections, without asserting an exact elapsed duration.

```python
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy.exc import (
    IntegrityError, InvalidRequestError, MissingGreenlet, PendingRollbackError,
    TimeoutError as PoolTimeoutError,
)

from async_documents import (
    Document, DocumentView, create_batch, get_document, initialize,
    list_documents, make_database,
)


class AsyncDocumentTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory = TemporaryDirectory()
        self.engine, self.factory = make_database(Path(self.directory.name) / "test.db")
        await initialize(self.engine)

    async def asyncTearDown(self):
        await self.engine.dispose()
        self.directory.cleanup()

    async def test_commit_and_snapshot_survive_session_close(self):
        views = await create_batch(self.factory, [("A", "Alpha")])
        self.assertEqual(views, [DocumentView("A", "Alpha")])
        self.assertEqual(await get_document(self.factory, "A"), views[0])
        self.assertIsNone(await get_document(self.factory, "missing"))

    async def test_later_duplicate_rolls_back_earlier_flush(self):
        await create_batch(self.factory, [("A", "Original")])
        with self.assertRaises(IntegrityError):
            await create_batch(self.factory, [("B", "Beta"), ("A", "Duplicate")])
        self.assertIsNone(await get_document(self.factory, "B"))
        self.assertEqual(await get_document(self.factory, "A"), DocumentView("A", "Original"))
        await create_batch(self.factory, [("C", "Gamma")])
        self.assertEqual([row.key for row in await list_documents(self.factory)], ["A", "C"])

    async def test_database_check_constraint_rolls_back_batch(self):
        with self.assertRaises(IntegrityError):
            await create_batch(self.factory, [("B", "Beta"), ("C", "")])
        self.assertEqual(await list_documents(self.factory), [])

    async def test_session_close_is_not_commit(self):
        async with self.factory() as session:
            session.add(Document(key="A", title="Uncommitted"))
            await session.flush()
        self.assertIsNone(await get_document(self.factory, "A"))

    async def test_identity_map_is_session_local(self):
        await create_batch(self.factory, [("A", "Alpha")])
        async with self.factory() as first_session:
            first = await first_session.get(Document, "A")
            again = await first_session.get(Document, "A")
            self.assertIs(first, again)
        async with self.factory() as second_session:
            other = await second_session.get(Document, "A")
            self.assertIsNot(first, other)

    async def test_expired_attribute_requires_explicit_async_loading(self):
        await create_batch(self.factory, [("A", "Alpha")])
        async with self.factory() as session:
            row = await session.get(Document, "A")
            session.expire(row, ["title"])
            with self.assertRaises(MissingGreenlet):
                _ = row.title
            await session.refresh(row, ["title"])
            self.assertEqual(row.title, "Alpha")

    async def test_failed_flush_requires_rollback_before_reuse(self):
        await create_batch(self.factory, [("A", "Alpha")])
        async with self.factory() as session:
            session.add(Document(key="A", title="Duplicate"))
            with self.assertRaises(IntegrityError):
                await session.flush()
            with self.assertRaises(PendingRollbackError):
                await session.get(Document, "A")
            await session.rollback()
            self.assertEqual((await session.get(Document, "A")).title, "Alpha")

    async def test_read_autobegins_before_explicit_begin(self):
        async with self.factory() as session:
            await session.get(Document, "missing")
            self.assertTrue(session.in_transaction())
            with self.assertRaises(InvalidRequestError):
                async with session.begin():
                    pass
            await session.rollback()

    async def test_cancellation_before_commit_rolls_back(self):
        staged = asyncio.Event()
        never_release = asyncio.Event()

        async def writer():
            async with self.factory.begin() as session:
                session.add(Document(key="B", title="Beta"))
                await session.flush()
                staged.set()
                await never_release.wait()

        task = asyncio.create_task(writer())
        await staged.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertIsNone(await get_document(self.factory, "B"))
        await create_batch(self.factory, [("C", "Gamma")])

    async def test_schema_length_boundaries(self):
        await create_batch(self.factory, [("K" * 32, "T" * 128)])
        for key, title in [("K" * 33, "Title"), ("B", "T" * 129)]:
            with self.subTest(key_length=len(key), title_length=len(title)):
                with self.assertRaises(IntegrityError):
                    await create_batch(self.factory, [(key, title)])
        self.assertEqual(await list_documents(self.factory),
                         [DocumentView("K" * 32, "T" * 128)])

    async def test_concurrent_read_helpers_create_distinct_sessions(self):
        await create_batch(self.factory, [("A", "Alpha"), ("C", "Gamma")])
        created = []

        def tracked_factory():
            session = self.factory()
            created.append(session)
            return session

        async with asyncio.TaskGroup() as group:
            first = group.create_task(get_document(tracked_factory, "A"))
            second = group.create_task(get_document(tracked_factory, "C"))
        self.assertEqual([first.result().title, second.result().title], ["Alpha", "Gamma"])
        self.assertEqual(len(created), 2)
        self.assertIsNot(created[0], created[1])

    async def test_pool_checkout_capacity_is_distinct_from_query_time(self):
        async with self.engine.connect(), self.engine.connect():
            with self.assertRaises(PoolTimeoutError):
                async with self.engine.connect():
                    pass
        self.assertEqual(await list_documents(self.factory), [])


if __name__ == "__main__":
    unittest.main()
```

The expired-attribute test deliberately creates the implicit-I/O failure before refreshing explicitly; it is not a recommended loading pattern. The cancellation test signals after a successful flush and cancels at an unrelated Event wait, so it does not claim cancellation was tested during a driver call or commit. The pool test checks SQLAlchemy's configured checkout limit, not SQLite query speed.

## Sources

- SQLAlchemy authors, [Asyncio extension at release 2.0.51](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_0_51/doc/build/orm/extensions/asyncio.rst). Supports async engine/session APIs, one session per concurrent task, explicit loading, expiration policy, run_sync, and awaited engine disposal. Version-pinned because the live 2.0 documentation has advanced beyond the tested patch.
- SQLAlchemy authors, [Session Basics at release 2.0.51](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_0_51/doc/build/orm/session_basics.rst). Supports identity maps, transaction framing, flush versus commit, failed-flush rollback, autobegin, and session-close behavior.
- SQLAlchemy authors, [SQLite dialect documentation/source at release 2.0.51](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_0_51/lib/sqlalchemy/dialects/sqlite/base.py) and [SQLite/aiosqlite dialect source at release 2.0.51](https://raw.githubusercontent.com/sqlalchemy/sqlalchemy/rel_2_0_51/lib/sqlalchemy/dialects/sqlite/aiosqlite.py). Support explicit driver transaction control and file-backed async pool behavior for the tested version.
- aiosqlite authors, [aiosqlite README at v0.21.0](https://raw.githubusercontent.com/omnilib/aiosqlite/v0.21.0/README.rst). Supports its per-connection worker-thread/request-queue design and asyncio interface. It does not establish remote database behavior.
- Python Software Foundation, [Python 3.13 sqlite3 transaction control](https://docs.python.org/3.13/library/sqlite3.html#transaction-control-via-the-autocommit-attribute). Supports the non-legacy autocommit setting and its Python-version requirement.
- SQLite authors, [Isolation In SQLite](https://www.sqlite.org/isolation.html). Supports committed visibility and serialized writing, qualifying what the local integration example can demonstrate. The [Datatypes In SQLite](https://www.sqlite.org/datatype3.html) documentation supports the explicit qualification that a VARCHAR length argument alone is not enforced as a length limit.

Verification: the complete example and all 12 real-database integration tests passed on Linux with CPython 3.13.11, SQLAlchemy 2.0.51, aiosqlite 0.21.0, greenlet 3.5.6, and SQLite 3.45.1. Dependencies were installed only in a temporary virtual environment. RuntimeWarning was configured as an error. Verified behavior includes committed snapshots, rollback of earlier flushed rows, database length constraints and their boundaries, no commit on session close, session-local identity, explicit refresh after implicit-I/O failure, failed-session rollback, autobegin, distinct per-task read sessions, controlled pre-commit cancellation, and pool-checkout exhaustion/reuse. The example output matches the display above. All eight primary-source URLs returned HTTP 200, with linked fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 59 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the SQLite example. PostgreSQL/remote-driver behavior, cancellation during commit or driver I/O, process loss, repeated cleanup cancellation, and production load were not exercised; no wider guarantee is inferred from these local results.

Verified on: 2026-12-10
