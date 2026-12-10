<a id="topic-2-5-5"></a>

# 2.5.5 Sync and async client lifecycles

A backend creates an HTTP client inside every request handler. Connections cannot remain useful across those short lifetimes. Someone makes the client global, but an async test reuses it across separate event loops. Another handler returns the first line of a streamed response without closing it, and later requests run out of pool capacity.

“Reuse clients” is incomplete advice. A client needs a lifetime owner, each response needs a consumption/close boundary, and shutdown must wait for users before releasing their shared dependency. This lesson makes those boundaries observable using HTTPX and a real local HTTP connection pool.

**Scope:** [2.5.5 Sync and async client lifecycles](README.md#topic-2-5-5): reusable sync/async HTTP clients, borrowed clients, buffered versus streamed responses, pool limits and timeouts, event-loop/process ownership, cancellation, and shutdown order. The principles extend to other clients only after checking their actual APIs and guarantees.

**Prerequisites:** [2.5.4 Resource cleanup](QA-2.5.4-resource-cleanup.md#topic-2-5-4), [2.3.3 Cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), [2.3.6 Backpressure](QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6), and [2.4.4 Async test scopes](QA-2.4.4-pytest-asyncio.md#topic-2-4-4). An HTTP response contains a status, headers, and a body; streaming reads the body incrementally rather than collecting it all before returning control.

**Setup:** CPython 3.13.11, Linux, HTTPX 0.28.1, httpcore 1.0.9, AnyIO 4.16.0, pytest 9.0.2. HTTPX uses httpcore for its ordinary connection transport; AnyIO supplies async concurrency primitives used by that stack. Installation needs network access; the experiments contact only a temporary loopback server. No credentials, TLS endpoint, provider, or database is used.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install httpx==0.28.1 httpcore==1.0.9 anyio==4.16.0 pytest==9.0.2
```

These pins describe the verified API/backend versions, not a fully hashed environment; use [2.5.2](QA-2.5.2-reproducible-environments.md#topic-2-5-2) for that stronger reconstruction workflow. Tests are ordinary pytest functions; async tests deliberately own one asyncio.run call each.

## 2.5.5.1 Match reuse to an explicit owner

A **connection pool** retains and allocates underlying connections across requests. A client also holds defaults such as headers, cookies, authentication, and timeouts. Reusing a suitably scoped client can reuse a connection when the server and protocol permit it; constructing a fresh client for every call discards that opportunity. No particular latency improvement is claimed here.

For a short script, a with block around several requests is a useful sync owner. For an async service, an application startup/shutdown scope can own an AsyncClient used by many tasks in that runtime. A helper receiving the client is a borrower; it closes responses it creates but does not close the shared client.

Start with one independent client-lifetime check using a controlled transport:

```python
import httpx


def handler(request):
    return httpx.Response(200, text="notes")


with httpx.Client(transport=httpx.MockTransport(handler)) as client:
    assert client.get("https://example.invalid/title").text == "notes"
    assert not client.is_closed
assert client.is_closed
```

The call returns a buffered response: its body has been read, so text is available. Leaving the outer scope closes the client. This first check establishes HTTPX object lifetime only; MockTransport has no real network pool, so it cannot establish connection reuse or pool exhaustion. We will use an actual loopback server for those claims.

| Resource | Typical owner | Borrower obligation |
| --- | --- | --- |
| Sync Client | Script/service lifecycle appropriate to its use | Do not close the shared client |
| AsyncClient | One async application/runtime lifecycle | Await operations; remain within compatible runtime lifetime |
| Streaming Response | The operation consuming its body | Consume or close it before releasing that operation's scope |
| Background request task | Task group or explicit supervisor | Settle before its shared client is closed |

Reuse must respect identity and mutable state. A client holding one user's cookies or default authorization is not automatically safe as another tenant's shared client. Choose application/service clients with appropriate credentials and per-request data, or separate owners where identities require isolation. Avoid mutating shared defaults concurrently.

**Try it:** a helper enters `with client:` around an injected shared Client. Is it merely borrowing for that call?

**Answer:** no. Entering/leaving the client context invokes its lifecycle protocol, and HTTPX does not permit reopening a closed client. A borrower should use the existing client directly and manage the responses it creates.

## 2.5.5.2 Separate response lifetime from client lifetime

Normal client.get reads the response body before returning. In contrast, client.stream enters a scope where headers are available but the body is not automatically consumed. For a file-sized body or token stream, this can bound retained data. It also makes closure the consumer's explicit responsibility.

Suppose a response contains `first\nsecond\n` and we only need first. Returning from inside the response's with block still exits that block, closing the response stream. Returning an iterator backed by that response after the block has exited instead hands the caller an object whose resource lifetime has ended.

Develop the sync borrowing helper first:

```python
# Partial fragment; the full module follows below.
def first_line(client):
    with client.stream("GET", "/text") as response:
        response.raise_for_status()
        for line in response.iter_lines():
            return line
    return ""
```

The response scope owns the stream. raise_for_status turns an unsuccessful HTTP status into HTTPStatusError; that exception also leaves the scope through cleanup. The first return exits after one line, without closing the borrowed client. An empty body reaches the final return.

The async version changes the operations that need asynchronous progress: async with enters/exits the stream, async for receives lines, and client requests are awaited. It is not valid to replace an async context with ordinary with or call aclose without awaiting it.

If an interface genuinely transfers an open response to another consumer, that interface must transfer the close obligation too. HTTPX's manual async streaming uses send(..., stream=True) and requires a later awaited response.aclose. Prefer the scoped stream API unless there is a concrete need for that longer lifetime.

## 2.5.5.3 Watch a held stream occupy a one-connection pool

A **pool timeout** is the limit on waiting to acquire a pool connection, separate from connect/read/write timeouts. Set max_connections=1 and open a response without consuming its body. A second request on the same HTTP/1.1 client has no available connection. With a finite pool timeout, it raises PoolTimeout.

```text
client pool: one connection
  |
  +--> response A open, body not consumed
  |
  +--> request B waits -> PoolTimeout

close response A
  |
  +--> request C can acquire usable capacity
```

The server may already have sent all bytes; that alone does not mean the client has consumed and released its response stream. Our experiment holds the scope open without reading. It checks that another request fails while capacity is occupied and succeeds after the stream closes.

Closing a partially read response may discard its connection rather than make that same socket reusable. The guarantee we test after early exit is available capacity, not preservation of the earlier connection. A separate buffered-request test observes reuse through the server's recorded client port.

A pool limit bounds connections in that pool, not the total number of waiting tasks, total memory, or requests per second. HTTP/2 can multiplex several streams over one connection, so connection counts are not a universal bound on concurrent requests. Admission limits, queues, and caller deadlines remain application responsibilities. Multiple client instances or worker processes also have separate budgets.

HTTPX's read timeout limits waiting for data during a read phase; it is not a total response-duration limit. A peer that keeps sending data can keep a long stream alive beyond a single timeout number. Choose an overall deadline separately where required, and retain the cancellation/cleanup qualifications from 2.3.3. None of these controls guarantees cancellation of remote work already accepted.

## 2.5.5.4 Complete reusable client helpers

Save lifecycle_clients.py in the scratch project. Factory functions construct an unshared client; their callers own its close boundary. The helpers borrow that client. A two-second phase timeout and a 0.05-second pool timeout are illustrative local-test settings, not production recommendations or measured service targets.

```python file=lifecycle_clients.py
import httpx


def sync_client(base_url):
    return httpx.Client(
        base_url=base_url, trust_env=False,
        timeout=httpx.Timeout(2.0, pool=0.05),
        limits=httpx.Limits(max_connections=1, max_keepalive_connections=1),
    )


def async_client(base_url):
    return httpx.AsyncClient(
        base_url=base_url, trust_env=False,
        timeout=httpx.Timeout(2.0, pool=0.05),
        limits=httpx.Limits(max_connections=1, max_keepalive_connections=1),
    )


def fetch_text(client, path="/text"):
    response = client.get(path)
    response.raise_for_status()
    return response.text


def first_line(client, path="/text"):
    with client.stream("GET", path) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            return line
    return ""


async def fetch_text_async(client, path="/text"):
    response = await client.get(path)
    response.raise_for_status()
    return response.text


async def first_line_async(client, path="/text"):
    async with client.stream("GET", path) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            return line
    return ""
```

trust_env=False excludes environment-derived proxy/certificate configuration from this controlled example; TLS is not exercised by the plain-HTTP server. The client limit is intentionally tiny so misuse becomes visible. There are no retries, hidden background tasks, or global client instances in this module.

A short async service owner can compose these helpers as follows. This partial example assumes base_url is supplied by its caller; it is not an HTTP framework lifespan implementation:

```python
# Partial ownership pattern using the complete helpers above.
async def run_batch(base_url):
    async with async_client(base_url) as client:
        async with asyncio.TaskGroup() as group:
            first = group.create_task(fetch_text_async(client))
            second = group.create_task(fetch_text_async(client))
        return [first.result(), second.result()]
```

The task group settles its children before the outer client context closes. A real service should stop admitting work, settle its owned request/background tasks according to policy, close outstanding streams, and then await client shutdown while its runtime is still alive. Closing the shared client first and hoping its users recover reverses that dependency order.

## 2.5.5.5 Verify the real transport boundary

Create conftest.py below. The fixture binds only 127.0.0.1 on an automatically assigned port. Its tiny HTTP/1.1 server supplies accurate Content-Length headers, allowing persistent connections. /text returns two lines, /empty an empty body, and /error HTTP 503, meaning Service Unavailable. This is a local test harness, not a production server design.

```python file=conftest.py
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from types import SimpleNamespace
import pytest


@pytest.fixture
def origin():
    peers = []
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            with lock:
                peers.append(self.client_address[1])
            status = 503 if self.path == "/error" else 200
            body = b"" if self.path == "/empty" else b"first\nsecond\n"
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            try:
                self.wfile.write(body)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass

        def handle(self):
            try:
                super().handle()
            except ConnectionResetError:
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        yield SimpleNamespace(url=f"http://127.0.0.1:{server.server_port}", peers=peers)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        assert not thread.is_alive()
```

The server records the peer port before returning each response. Two completed sequential requests using the same recorded port provide evidence of reuse for this controlled connection. The test does not infer reuse from timing. Closing an unread response can reset the server connection, so the harness handles that expected peer behavior without printing a misleading test-server traceback.

The fixture's serving thread stops after clients leave their scopes. Handler threads are the standard ThreadingHTTPServer's daemon handlers; this harness does not claim to implement an exhaustive thread shutdown audit. Tests bind ephemeral local ports and do not modify external services.

Save these tests as test_lifecycles.py:

```python file=test_lifecycles.py
import asyncio
import httpx
import pytest
from lifecycle_clients import (
    sync_client, async_client, fetch_text, first_line,
    fetch_text_async, first_line_async,
)


def test_sync_buffered_reuse_and_owner_close(origin):
    with sync_client(origin.url) as client:
        assert fetch_text(client) == "first\nsecond\n"
        assert fetch_text(client) == "first\nsecond\n"
        assert not client.is_closed
        assert len(origin.peers) == 2 and origin.peers[0] == origin.peers[1]
    assert client.is_closed
    with pytest.raises(RuntimeError, match="closed"):
        client.get("/text")


def test_sync_early_return_releases_capacity(origin):
    with sync_client(origin.url) as client:
        assert first_line(client) == "first"
        assert fetch_text(client) == "first\nsecond\n"
        assert not client.is_closed


def test_sync_empty_response(origin):
    with sync_client(origin.url) as client:
        assert first_line(client, "/empty") == ""
        assert fetch_text(client) == "first\nsecond\n"


def test_sync_status_failure_closes_stream(origin):
    with sync_client(origin.url) as client:
        with pytest.raises(httpx.HTTPStatusError) as caught:
            first_line(client, "/error")
        assert caught.value.response.status_code == 503
        assert caught.value.response.is_closed
        assert fetch_text(client) == "first\nsecond\n"


def test_async_buffered_reuse_and_owner_close(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            assert await fetch_text_async(client) == "first\nsecond\n"
            assert await fetch_text_async(client) == "first\nsecond\n"
            assert len(origin.peers) == 2 and origin.peers[0] == origin.peers[1]
            assert not client.is_closed
        assert client.is_closed
        with pytest.raises(RuntimeError, match="closed"):
            await client.get("/text")
    asyncio.run(scenario(), debug=True)


def test_held_async_response_exhausts_pool_then_recovers(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            async with client.stream("GET", "/text") as held:
                assert not held.is_closed
                with pytest.raises(httpx.PoolTimeout):
                    await client.get("/text")
            assert held.is_closed
            assert await fetch_text_async(client) == "first\nsecond\n"
    asyncio.run(scenario(), debug=True)


def test_async_early_return_releases_capacity(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            assert await first_line_async(client) == "first"
            assert await first_line_async(client, "/empty") == ""
            assert await fetch_text_async(client) == "first\nsecond\n"
            assert not client.is_closed
    asyncio.run(scenario(), debug=True)


def test_async_status_failure_closes_stream(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            with pytest.raises(httpx.HTTPStatusError) as caught:
                await first_line_async(client, "/error")
            assert caught.value.response.is_closed
            assert await fetch_text_async(client) == "first\nsecond\n"
    asyncio.run(scenario(), debug=True)


def test_cancelled_stream_consumer_releases_capacity(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            entered = asyncio.Event()
            responses = []
            async def consumer():
                async with client.stream("GET", "/text") as response:
                    responses.append(response)
                    entered.set()
                    await asyncio.Event().wait()
            task = asyncio.create_task(consumer())
            try:
                async with asyncio.timeout(2):
                    await entered.wait()
                assert not responses[0].is_closed
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
                assert responses[0].is_closed
                assert await fetch_text_async(client) == "first\nsecond\n"
            finally:
                if not task.done():
                    task.cancel()
                await asyncio.gather(task, return_exceptions=True)
    asyncio.run(scenario(), debug=True)


def test_task_group_settles_before_shared_client_closes(origin):
    async def scenario():
        async with async_client(origin.url) as client:
            async with asyncio.TaskGroup() as group:
                tasks = [group.create_task(fetch_text_async(client)) for _ in range(2)]
            assert [task.result() for task in tasks] == ["first\nsecond\n"] * 2
            assert all(task.done() for task in tasks)
            assert not client.is_closed
        assert client.is_closed
    asyncio.run(scenario(), debug=True)
```

The cancellation test waits until headers have been received and the response scope is active before cancelling. Awaiting the consumer establishes settlement; response.is_closed and a successful subsequent request establish the local cleanup/capacity result. This is one cooperative cancellation with the pinned HTTPX/httpcore/AnyIO stack. It is not a proof of safe shutdown under repeated cancellation, a stuck transport, or process termination.

The two-task test uses one client with one connection. Its very small responses allow both tasks to finish; it does not assert that network transfers overlap. More realistic load tests need representative bodies, concurrency limits, and separate latency/throughput measurements. A 0.05-second pool timeout intentionally causes one failure in the held-response experiment; the suite asserts the exception category, not exact elapsed time.

Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q` from the project root. Expected result: ten passing cases, four sync and six async. Asyncio debug mode is enabled in async scenarios. There are no mocked network pools in these ten cases.

## 2.5.5.6 Keep runtime and shutdown boundaries honest

An AsyncClient can be shared among tasks in its supported async runtime. Do not infer that a client with live pooled connections can be carried across independent asyncio.run invocations, threads running unrelated event loops, or worker processes. A new asyncio.run owns a new loop; closing the old one does not transfer its transports to the next loop. Some trivial fake-transport calls may appear to work across loops because they create no loop-bound socket state. That is not evidence of a supported real-client lifetime.

HTTPX documents Client sharing between threads and AsyncClient sharing between tasks. Those API-level allowances do not make arbitrary caller mutation of cookies, headers, or credential state race-free. Construct worker/process-owned clients after the appropriate runtime/process boundary; do not treat a copied reference or a pre-fork connection pool as independent ownership.

A synchronous client call blocks its calling thread while it waits. Using it directly inside an async request handler can block the event loop. Prefer AsyncClient where the surrounding code is async; deliberate thread offloading has its own cancellation and ownership constraints from [2.3.4](QA-2.3.4-blocking-calls-and-run-in-executor.md#topic-2-3-4). Do not close a client while an offloaded operation is still using it just because its awaiting task was cancelled.

Compare the database ownership rules in [2.3.5 Async database sessions](QA-2.3.5-async-database-sessions.md#topic-2-3-5): sharing a transport client is not permission to share a mutable transaction/session among independent tasks. When a provider SDK wraps an injected HTTP client, inspect whether it borrows or closes that client; do not assume wrapper ownership from its constructor argument alone.

A client object becoming closed does not mean a remote write was rolled back, a model stopped generating, or billing stopped. Shutdown may prevent future local use while the remote outcome remains uncertain. Client pool close, response close, application retry policy, and external idempotency are separate contracts.

**Independent exercise:** an async application shares one client across requests. A handler returns a generator using response.aiter_lines after leaving its response context. On shutdown the application closes the client, then cancels its background readers. Identify the lifetime mistakes and a better ordering.

**Solution:** the returned generator depends on a response whose scope has already ended. Keep consumption inside the response scope or explicitly transfer ownership to a streaming response wrapper that closes it when consumption ends. At shutdown, stop admission, settle/cancel and await owned readers while their dependencies remain available, close remaining owned responses, then await the client close before its runtime ends. Add tests of early consumer exit and cancellation with the actual client stack; mock strings cannot establish pool release.

A reusable client is useful only while its owner keeps it alive and its borrowers release what they acquire. Make the client, response, task, and runtime lifetimes fit together, and connection reuse becomes a controlled resource policy rather than a source of intermittent leaks.

## Sources

- Encode, [HTTPX: Clients](https://www.python-httpx.org/advanced/clients/), [Async support](https://www.python-httpx.org/async/), and [HTTPX 0.28.1 client implementation](https://github.com/encode/httpx/blob/0.28.1/httpx/_client.py). Support pooling, sync/async context ownership, stream closure, closed-client behavior, and documented thread/task sharing. Version-sensitive behavior is tested on 0.28.1.
- Encode, [HTTPX: Resource limits](https://www.python-httpx.org/advanced/resource-limits/) and [Timeouts](https://www.python-httpx.org/advanced/timeouts/). Support connection/keepalive budgets and distinct connect/read/write/pool timeouts; configured values here are illustrative.
- Encode, [HTTPX: Mock transports](https://www.python-httpx.org/advanced/transports/#mock-transports). Supports the guided non-network lifetime check; real connection assertions use the separate local server.
- Python Software Foundation, [Python 3.13: http.server](https://docs.python.org/3.13/library/http.server.html). Supports the threaded loopback harness and HTTP/1.1 Content-Length requirement. The server is used only for testing.

Verification: executed on Linux with CPython 3.13.11, HTTPX 0.28.1, httpcore 1.0.9, AnyIO 4.16.0, and pytest 9.0.2 in a fresh virtual environment. The guided MockTransport lifetime check passed. All 10 real-loopback HTTP/1.1 cases passed, with collection confirming 4 sync and 6 async cases; async scenarios ran with asyncio debug enabled. Tests observed connection reuse through peer ports, owner closure/closed-client rejection, early/empty/error stream cleanup, held-response PoolTimeout and recovery, single-cancellation cleanup, and task settlement before client close. All 7 primary URLs and applicable fragments, relative links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. TLS, HTTP/2, proxies, remote-provider effects, cross-loop/process misuse, repeated cancellation, and exhaustive handler-thread shutdown were not exercised or claimed as verified.

Verified on: 2026-12-10
