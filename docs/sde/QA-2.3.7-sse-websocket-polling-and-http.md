<a id="topic-2-3-7"></a>

# 2.3.7 SSE vs WebSocket vs polling vs plain HTTP

A generated answer takes several seconds. Returning it all at once is simple, but the user sees nothing while it is being produced. Sending pieces improves feedback, until a reconnect repeats text or a proxy buffers the whole response. Adding a WebSocket changes the transport but does not automatically solve either failure.

Choose the interaction before the transport: one completed result, occasional status checks, a server-to-client event feed, or an ongoing two-way conversation. Then define framing, completion, recovery, and ownership of the work behind the connection.

**Scope:** [2.3.7 SSE vs WebSocket vs polling vs plain HTTP](README.md#topic-2-3-7): interaction models, SSE framing and EventSource, WebSocket messages, polling trade-offs, reconnect/replay, async streaming lifetimes, deployment boundaries, and an evidence-based connection to your SSE work. Broader architecture belongs to [5.3.12](README.md#topic-5-3-12). The example uses fixed completed-job data so protocol behavior is inspectable without inventing a model provider's guarantees.

**Prerequisites:** coroutine execution from [2.3.1](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1), task ownership and cancellation from [2.3.2](QA-2.3.2-tasks-gather-and-taskgroup.md#topic-2-3-2) and [2.3.3](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), and bounded work from [2.3.6](QA-2.3.6-semaphores-queues-and-backpressure.md#topic-2-3-6). Necessary HTTP vocabulary is introduced below. All service scenarios are hypothetical; no unprovided project implementation or production measurement is assumed.

**Setup:** CPython 3.13.11 on Linux, Starlette 0.47.3, Uvicorn 0.35.0, HTTPX 0.28.1, and websockets 16.0. These are tested versions, not latest-version recommendations. Install in a new scratch directory's virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install starlette==0.47.3 uvicorn==0.35.0 httpx==0.28.1 websockets==16.0
```

The appendix starts a real loopback server and exercises HTTP and WebSocket connections. A browser client is shown separately but browser execution, proxy deployments, authentication, and real model-provider cancellation are not claimed as tested. The demo binds locally and implements one public fixture job; it is not a multi-user production service.

## 2.3.7.1 Recognize that three of these choices are HTTP patterns

**HTTP**, the Hypertext Transfer Protocol, exchanges requests and responses. A request identifies an operation and target; a response carries a status, metadata **headers**, and an optional body. A GET normally retrieves a representation; a POST commonly submits work or data. HTTP 200 denotes success, while HTTP 400 denotes a bad request in our demo.

“Plain HTTP” here means waiting for one complete application result, usually a JSON body. **JSON**, JavaScript Object Notation, is a data representation, not a streaming-delivery guarantee. A client that parses one final JSON document generally needs that document to be complete before using it as such.

Polling also uses HTTP: the client repeatedly asks for current state. **Short polling** returns promptly on each request. **Long polling** holds a request until an update or waiting limit, then the client opens another request. Long polling changes the waiting pattern; it does not create a permanently bidirectional message channel.

**Server-sent events**, or **SSE**, use a long-lived HTTP response with a specified text event format. The server sends application events toward the client. The client can still make ordinary requests separately, such as a POST asking to cancel a job. SSE's one-way event feed does not mean the entire application is incapable of client commands.

A **WebSocket** connection carries framed messages in both directions after its opening handshake, the initial negotiation that establishes the connection. The base protocol's HTTP/1.1 handshake uses an upgrade; HTTP/2 has a separate standardized bootstrapping mechanism. Do not assume every deployment must use the same HTTP/1.1 handshake path or that every proxy supports the required path.

| Need | Good starting option | Contract still needed |
| --- | --- | --- |
| One completed result | One HTTP response | Deadline and retry/idempotency policy |
| Occasional current status | Polling | Interval, capacity, and stale-state policy |
| Incremental server events | SSE or another HTTP stream | Event format, completion, reconnect/replay |
| Frequent two-way messages | WebSocket | Application message protocol and recovery |

SSE is not the only way to stream HTTP. A fetch client can read a streamed POST response and parse another agreed format, or parse SSE itself. Native EventSource, the browser API for SSE, is a particular client interface with its own constraints. Separate the wire format from the browser convenience API.

For a simple generated answer, one request and response may be entirely adequate. For a background job that clients check occasionally, polling may be easier to operate than a long-lived stream. Neither choice is inherently less professional than WebSocket; it must match the required interaction and failure model.

## 2.3.7.2 Expose why polling can be sufficient or wasteful

Suppose a job is created, then moves from pending to complete. A polling client requests `/status` periodically until the status says the result is ready, then obtains `/result`. Our fixture returns an already completed state; a real application needs the actual job-state store and authorization checks.

```text
client -> GET status -> server
client <- pending   <- server
       wait interval
client -> GET status -> server
client <- complete  <- server
client -> GET result -> server
```

The interval trades request volume against update delay. For an illustrative 1,000 clients polling once per second, the steady request rate is roughly 1,000 status requests per second, excluding retries and variation. A change occurring just after a poll can remain unseen until the next one. Those are workload estimates, not a benchmark or a guarantee that a particular server handles that load.

A status snapshot may only need the latest value. It can skip intermediate states by design. An event history has a different contract: if the application must preserve every transition, asking only for current state is not sufficient. HTTP conditional requests can reduce unchanged response data when supported, but do not remove the client's repeated-request pattern.

Long polling reduces empty responses when updates are infrequent, at the cost of holding requests and managing their deadlines. Reconnect gaps and duplicate observations still need identity/cursor rules. A long request is not automatically a reliable event subscription.

**Try it:** a page needs only “running” or “finished,” and users check it a few times per minute. Does it require a socket that remains open throughout the job?

**Answer:** not from those requirements. Polling can supply that state with a suitable interval and capacity budget. A need for low-delay updates or every intermediate event would change the decision.

## 2.3.7.3 Construct one SSE event before streaming several

An SSE response uses the `text/event-stream` media type and UTF-8 text. A media type tells the recipient how to interpret the body. The basic application frame contains field lines and a blank line that terminates the event:

```text
id: 1
event: delta
data: {"text":"Hello"}

```

`id` is a stream event identifier chosen by the application. `event` selects a named event type; without it the default type is message. `data` supplies the event's text content. JSON is our chosen content inside data, not a requirement imposed on all SSE streams. Our delta event means a newly available text piece; it is not a promise that one event equals one model token. Several data lines in one event are joined with newline characters by the SSE parser.

A line beginning with a colon is a comment. Servers often use comments as heartbeats to send activity during an otherwise quiet stream. A heartbeat does not mean the model generated a token, and it can help only if it actually passes through buffering layers. The finite demo has no idle interval requiring heartbeat scheduling.

HTTP or network read chunks are not application events. One read can contain half a UTF-8 character, half an event, or several complete events. An SSE client must decode and parse incrementally according to the format, not run `json.loads` on every arbitrary received chunk.

We can avoid accidental field injection by restricting event types and encoding payloads as a single JSON data line. This partial fragment shows the intended boundary:

```python
# Partial encoder fragment; validation is in the complete function.
data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
frame = f"id: {event_id}\nevent: {kind}\ndata: {data}\n\n"
return frame.encode("utf-8")
```

For a payload containing an actual newline in its text, JSON represents that newline with an escape inside the data line. It cannot introduce a second event field merely by supplying that text. `ensure_ascii=False` permits UTF-8 characters; `allow_nan=False` rejects nonstandard JSON numeric constants. Encoding for this protocol is not the same thing as safely rendering text as HTML; the browser example uses textContent.

### 2.3.7.3.1 EventSource reconnect is not durable replay

Native browser EventSource opens an SSE request and normally reconnects after an interrupted connection under its processing rules. When an event ID has been recorded, reconnection can send it as `Last-Event-ID`. The server must implement the meaning of that cursor. EventSource does not invent retained history or tell the server how to recover lost events.

Our fixture defines three ordered events, IDs one through three. Reconnecting with last ID one returns events two and three. IDs are scoped to this one fixture feed. A real job feed must bind the cursor to the job and authorized user and define retention, stale cursors, ordering, and duplicates. If history expired, define a resynchronization or explicit failure path instead of pretending no events were lost.

Separate creating generation work from subscribing to its events. A common design creates a job with POST, then subscribes through a job-specific GET feed. A reconnecting GET should not accidentally create a second job just because the transport reopened; define any restart behavior deliberately and give job creation its own retry/idempotency policy. The fixed fixture implements only subscription and completed-state reads, not that creation endpoint.

Even a valid last-seen ID is not a durable acknowledgement that a business effect was committed by the browser application. A crash or retry can cause repeated observations. Use event identity and an appropriate client update policy; do not claim exactly-once delivery from reconnect alone.

The named `done` event below is an application convention, not an SSE reserved termination marker. The browser listener closes its EventSource when done arrives. Merely closing a successful finite response can otherwise cause the browser to reconnect. HTTP 204, No Content, is the standard response used to tell EventSource to stop reconnecting; the fixture returns it when the cursor is already at the terminal event.

Native EventSource takes a URL and a credentials option; it does not expose arbitrary request headers or a POST body through that constructor. An authenticated application may use an appropriate cookie-based design or another streaming client with explicit headers. **CORS**, cross-origin resource sharing, controls browser access across origins; it is not a substitute for authorization. Avoid putting long-lived secrets in query strings that can appear in logs.

## 2.3.7.4 Use WebSocket when both directions need an ongoing message protocol

A WebSocket can send and receive application messages on one connection. It distinguishes text and binary messages; underlying frames may fragment messages. A library's message-level receive operation is not the same abstraction as arbitrary TCP reads. **TCP** is the reliable ordered byte transport underlying the base WebSocket protocol, not an application replay store.

```text
client -> command/message -> server
client <- event/message  <- server
client -> another message -> server
```

A chat interface with occasional cancel commands can still use SSE plus separate HTTP requests. A frequently interactive session with ongoing client updates may justify WebSocket. The latter needs message types, validation, correlation between commands and replies, limits, and a recovery policy; the transport supplies none of those business meanings automatically.

WebSocket's base API does not provide EventSource-style automatic reconnection and replay semantics. Libraries may add reconnection, but the application still needs to decide whether to resume a prior session, start a new one, or reconcile an uncertain command. Ping/pong control frames help detect connection responsiveness; they do not certify that an application job committed successfully.

The complete demo uses a text echo command to prove two-way exchange. It does not implement cancellation of a generation. A separate oversized-message path closes with code 1009, meaning message too big, and a binary input closes with 1003, unsupported data for this text-only demo. Production limits must also bound bytes before/while receiving; our 128-character application check happens after the library has received a message.

**Predict a misconception:** moving an SSE feed to WebSocket removes duplicate updates after reconnect. Which new mechanism made that true?

**Answer:** none follows from changing transports. You still need event identity, retained state/history where appropriate, and an application recovery rule. A new connection alone does not identify which old events were durably applied.

## 2.3.7.5 Build a local comparison service

The fixture's answer is `Hello world`. Plain HTTP returns it as one JSON result; polling reads a completed status; SSE emits two deltas and a done event. The fixed history permits a simple replay experiment without pretending a running provider can resume from arbitrary token positions.

Starlette supplies response and WebSocket interfaces. Uvicorn is the server that carries real connections and calls the application through **ASGI**, the Asynchronous Server Gateway Interface. ASGI defines request/connection messages between server and application; it is not the browser's wire protocol.

The complete encoder validates its field values before constructing framing. The SSE route validates its resume cursor before returning a streaming response, because it can still choose HTTP 400 at that point. Once a streaming response has begun, a later application failure cannot simply replace its already-sent status with a fresh HTTP 500 response. Define an in-band error event or an incomplete-stream failure policy, and keep a missing done marker distinct from successful completion. HTTP 500 denotes a server error; it is not an SSE event type.

### 2.3.7.5.1 Complete runnable implementation

Save as `stream_demo.py`. Start the local service with:

```bash
.venv/bin/python -m uvicorn stream_demo:app --host 127.0.0.1 --port 8000 --ws websockets-sansio
```

The server owns the loop; do not wrap this ASGI app in an unrelated asyncio.run. The following file is complete:

```python
import asyncio
import json

from starlette.applications import Starlette
from starlette.responses import JSONResponse, PlainTextResponse, Response, StreamingResponse
from starlette.routing import Route, WebSocketRoute
from starlette.websockets import WebSocketDisconnect

EVENTS = (
    (1, "delta", {"text": "Hello"}),
    (2, "delta", {"text": " world"}),
    (3, "done", {"state": "completed"}),
)


def encode_event(event_id, kind, payload):
    if type(event_id) is not int or event_id < 1:
        raise ValueError("event ID must be a positive integer")
    if kind not in {"delta", "done"}:
        raise ValueError("unsupported demo event type")
    data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return f"id: {event_id}\nevent: {kind}\ndata: {data}\n\n".encode("utf-8")


def parse_cursor(raw):
    if not 1 <= len(raw) <= 10 or any(character not in "0123456789" for character in raw):
        raise ValueError("invalid cursor")
    value = int(raw)
    if not 0 <= value <= len(EVENTS):
        raise ValueError("invalid cursor")
    return value


async def result(request):
    return JSONResponse({"job": "demo", "text": "Hello world"})


async def status(request):
    return JSONResponse({"job": "demo", "state": "completed", "result": "/result"})


async def events(request):
    try:
        after = parse_cursor(request.headers.get("last-event-id", "0"))
    except ValueError:
        return PlainTextResponse("invalid cursor", status_code=400)
    if after == len(EVENTS):
        return Response(status_code=204)

    async def body():
        for event_id, kind, payload in EVENTS:
            if event_id > after:
                yield encode_event(event_id, kind, payload)
                await asyncio.sleep(0.01)

    return StreamingResponse(body(), media_type="text/event-stream")


async def socket_echo(websocket):
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                return
            text = message.get("text")
            if text is None:
                await websocket.close(code=1003)
                return
            if len(text) > 128:
                await websocket.close(code=1009)
                return
            await websocket.send_json({"echo": text})
    except WebSocketDisconnect:
        pass


def create_app():
    return Starlette(routes=[
        Route("/result", result),
        Route("/status", status),
        Route("/events", events),
        WebSocketRoute("/socket", socket_echo),
    ])


app = create_app()
```

`StreamingResponse` consumes the async generator and sends its yielded bytes through ASGI. Its short sleeps simulate spacing between fixture events; they are not a delivery-latency measurement and do not force a proxy to flush. The generator retains only a cursor over a fixed three-event history. A real per-client subscriber buffer needs the bounds and slow-consumer policy developed in 2.3.6.

`parse_cursor` accepts ASCII decimal values from zero through three, including leading zeros within the length bound. It rejects signs, non-ASCII digits, and out-of-range cursors. This is the fixture's closed cursor contract, not a general SSE requirement that IDs be integers or consecutive.

The echo route accepts a persistent connection and can handle more than one client message before closing. It does not authenticate, check browser Origin, or operate a real job. A browser Origin identifies the page's scheme, host, and port. A production endpoint must authorize the connection and relevant messages and validate permitted origins where applicable; browser WebSocket security is not made equivalent to ordinary CORS merely by using the same host.

### 2.3.7.5.2 Connect a browser to the SSE feed

This browser JavaScript fragment assumes a same-origin page already containing an element with ID `answer`. It uses the browser's SSE parser instead of splitting raw network chunks:

```javascript
const output = document.getElementById("answer");
const source = new EventSource("/events");
source.addEventListener("delta", (event) => {
  output.textContent += JSON.parse(event.data).text;
});
source.addEventListener("done", () => source.close());
source.onerror = () => {
  // A transport error may be followed by reconnection.
  // Do not mark the generation complete here.
};
```

The first delta appends `Hello`, the second appends ` world`, and done closes the source. This minimal page does not deduplicate events or persist cursors, so it is not a demonstration of exactly-once UI updates. A production page needs its defined reconnect/replay policy, particularly if appending repeated deltas would corrupt the displayed answer.

A browser's transport error notification is also not a definitive model-provider failure. The network may reconnect while the job continues, or a backend may have closed an incomplete stream. Separate connection state, job state, and displayed partial content.

## 2.3.7.6 Follow a disconnect through the whole system

The relevant ownership chain is longer than the response generator:

```text
browser -> proxy -> ASGI server -> response iterator
                                      |
                                      v
                         bounded queue / model client
                                      |
                                      v
                              remote generation
```

ASGI defines disconnect notification and send-error behavior, but exact observation timing depends on server/framework versions and concurrent send/receive activity. The tested Starlette implementation has its own StreamingResponse disconnect handling. That local behavior does not prove a remote provider cancelled generation or stopped charging after the browser left.

If a response iterator owns a provider stream, give its exit an explicit close/cancellation path, normally through an appropriate async context/finally contract. If a durable job intentionally survives the viewer, transfer ownership to the job supervisor rather than accidentally abandoning it with the connection. The finite fixture has no provider resource to close; the appendix does not claim a production disconnect-cleanup test.

Deployment can also hide correct streaming. A **reverse proxy** accepts client traffic and forwards it to an application server; it may buffer response data, compression can add buffering, and an idle timeout may close a quiet connection. Tune and test the actual server/proxy path. Application yields, ASGI sends, bytes arriving at the browser, and UI updates are four different observation points. A successful unit test that collects the entire body proves neither incremental browser display nor acceptable deployed latency. Measure time to the first usable event separately from time to final completion, and identify whether timestamps refer to the application, client receipt, or rendering; those boundaries can have different delays.

SSE and WebSocket connections both consume long-lived resources. A slow client can require transport-level flow control plus a bounded application buffer or disconnection policy. Awaiting server send can limit one buffer boundary, but it does not cap an unbounded producer queue or certify that the browser displayed the message. The backpressure lesson's ownership model still applies across this chain.

## 2.3.7.7 Relate the mechanism to your SSE streaming work

Reconstruct your own implementation from its code, configuration, and traces. The curriculum mentions SSE experience, but this lesson has no supplied endpoint or production trace for that work; the fixture above is not evidence of your implementation or its guarantees.

**Independent exercise:** take one actual stream from your project and explain its lifetime from request admission to terminal state. Identify the client API, request method, event schema, stream/job identity, done/error contract, disconnect owner, and replay policy. For each claimed behavior, name the code path, primary documentation, or reproducible observation that supports it.

**Worked reasoning:** if the client used fetch with a POST body and parsed SSE, describe that explicitly rather than claiming native EventSource did the POST. If an upstream provider emitted deltas, explain how you transformed and framed them; do not equate provider read chunks with browser events. If no retained event log existed, describe reconnect as restart or unsupported resume rather than claim Last-Event-ID alone recovered generation. If disconnect cleanup was observed only in the application, qualify any claim about remote cancellation or billing.

A convincing account distinguishes what you implemented, what the framework supplied, what you measured through the deployed proxy, and what the provider contract actually guarantees. The same evidence should drive the transport choice: SSE for the required one-way feed can be enough, while WebSocket should earn its additional protocol/lifecycle responsibilities through real two-way requirements.

Choose a delivery pattern for the interaction the user needs, then make completion and recovery explicit. Streaming becomes reliable through framing and ownership across the whole path, not through the name of the connection API.

## 2.3.7.8 Appendix: real loopback transport checks

Save as `test_stream_demo.py`. Run `.venv/bin/python -W error::RuntimeWarning -m unittest -v test_stream_demo.py`. These tests use an actual Uvicorn server on an ephemeral loopback port, HTTPX streaming, and a WebSocket client. They do not substitute an in-process ASGI transport that might buffer the response. The test SSE collector handles only our encoder's single-data-line fixture format; it is not a general EventSource implementation.

```python
import asyncio
import json
import socket
import unittest

import httpx
import uvicorn
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosedError

from stream_demo import create_app, encode_event


async def collect_demo_events(response):
    records = []
    fields = {}
    async for line in response.aiter_lines():
        if line == "":
            if "data" in fields:
                records.append((int(fields["id"]), fields["event"], json.loads(fields["data"])))
            fields = {}
        else:
            field, value = line.split(": ", 1)
            fields[field] = value
    return records


class StreamDemoTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.socket = socket.socket()
        self.socket.bind(("127.0.0.1", 0))
        self.socket.listen(128)
        self.socket.setblocking(False)
        self.port = self.socket.getsockname()[1]
        config = uvicorn.Config(create_app(), log_level="error", access_log=False,
                                lifespan="off", ws="websockets-sansio")
        self.server = uvicorn.Server(config)
        self.server_task = asyncio.create_task(self.server.serve(sockets=[self.socket]))
        async with asyncio.timeout(5):
            while not self.server.started:
                if self.server_task.done():
                    await self.server_task
                    raise RuntimeError("server stopped during startup")
                await asyncio.sleep(0.01)
        self.client = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port}",
                                        trust_env=False, timeout=5)

    async def asyncTearDown(self):
        await self.client.aclose()
        self.server.should_exit = True
        try:
            async with asyncio.timeout(5):
                await self.server_task
        finally:
            self.socket.close()

    async def test_encoder_escapes_payload_and_uses_utf8(self):
        payload = {"text": "Héllo\nnext\rline"}
        frame = encode_event(1, "delta", payload)
        lines = frame.decode("utf-8").splitlines()
        self.assertEqual(lines[:2], ["id: 1", "event: delta"])
        self.assertEqual(json.loads(lines[2][6:]), payload)
        self.assertTrue(frame.endswith(b"\n\n"))
        self.assertEqual(len(lines), 4)

    async def test_encoder_rejects_invalid_fields(self):
        for event_id, kind in [(True, "delta"), (0, "delta"), (1, "delta\nid: 7")]:
            with self.subTest(event_id=event_id, kind=kind):
                with self.assertRaises(ValueError):
                    encode_event(event_id, kind, {"text": "x"})

    async def test_complete_result_and_status(self):
        result = await self.client.get("/result")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["text"], "Hello world")
        status = await self.client.get("/status")
        self.assertEqual(status.json()["state"], "completed")
        self.assertEqual(status.json()["result"], "/result")

    async def test_sse_order_types_and_completion(self):
        async with self.client.stream("GET", "/events") as response:
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
            records = await collect_demo_events(response)
        self.assertEqual([record[:2] for record in records],
                         [(1, "delta"), (2, "delta"), (3, "done")])
        self.assertEqual("".join(data["text"] for _, kind, data in records if kind == "delta"),
                         "Hello world")

    async def test_resume_skips_previous_fixture_event(self):
        async with self.client.stream("GET", "/events", headers={"Last-Event-ID": "1"}) as response:
            records = await collect_demo_events(response)
        self.assertEqual([record[0] for record in records], [2, 3])

    async def test_invalid_cursor_is_rejected_before_streaming(self):
        response = await self.client.get("/events", headers={"Last-Event-ID": "bogus"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.text, "invalid cursor")

    async def test_terminal_cursor_stops_reconnection(self):
        response = await self.client.get("/events", headers={"Last-Event-ID": "3"})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")

    async def test_websocket_exchanges_multiple_messages(self):
        async with connect(f"ws://127.0.0.1:{self.port}/socket", proxy=None) as websocket:
            for text in ["first", "second"]:
                await websocket.send(text)
                self.assertEqual(json.loads(await websocket.recv()), {"echo": text})

    async def test_websocket_rejects_oversized_text(self):
        async with connect(f"ws://127.0.0.1:{self.port}/socket", proxy=None) as websocket:
            await websocket.send("x" * 129)
            with self.assertRaises(ConnectionClosedError) as caught:
                await websocket.recv()
            self.assertEqual(caught.exception.rcvd.code, 1009)

    async def test_websocket_rejects_binary_in_text_demo(self):
        async with connect(f"ws://127.0.0.1:{self.port}/socket", proxy=None) as websocket:
            await websocket.send(b"binary")
            with self.assertRaises(ConnectionClosedError) as caught:
                await websocket.recv()
            self.assertEqual(caught.exception.rcvd.code, 1003)


if __name__ == "__main__":
    unittest.main()
```

The five-second startup/shutdown/client limits are test-harness safeguards, not measured service-level guarantees. The SSE check verifies framing and streaming consumption through a real connection but does not assert a particular packet/chunk boundary or prove incremental rendering through a browser/proxy. The terminal-cursor test verifies HTTP 204; actual native EventSource reconnection behavior is supported by the specification rather than browser execution here.

## Sources

- WHATWG, [HTML Living Standard: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html). Defines UTF-8/event framing, EventSource, credentials, reconnection, Last-Event-ID, and HTTP 204 termination. The example's delta/done schema and replay history are application conventions.
- IETF, [RFC 6455: The WebSocket Protocol](https://www.rfc-editor.org/rfc/rfc6455.html), December 2011, and [RFC 8441: Bootstrapping WebSockets with HTTP/2](https://www.rfc-editor.org/rfc/rfc8441.html), September 2018. Support two-way framing, opening/security/close-code semantics, and the qualification about HTTP/2 deployment.
- IETF, [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html), June 2022. Supports request/response semantics, methods, status meanings, and conditional requests; polling workload arithmetic is illustrative application reasoning.
- ASGI maintainers, [HTTP and WebSocket ASGI Message Format, sub-specification 2.5](https://asgi.readthedocs.io/en/stable/specs/www.html), June 2024. Supports application/server message boundaries, disconnect notification, and version-dependent send-error behavior.
- Starlette maintainers, [Response implementation at 0.47.3](https://raw.githubusercontent.com/encode/starlette/0.47.3/starlette/responses.py), [response documentation at 0.47.3](https://raw.githubusercontent.com/encode/starlette/0.47.3/docs/responses.md), and [WebSocket documentation at 0.47.3](https://raw.githubusercontent.com/encode/starlette/0.47.3/docs/websockets.md). Support the pinned response iteration, framework disconnect behavior, and application WebSocket APIs used here.
- HTTPX maintainers, [Async streaming responses](https://www.python-httpx.org/async/#streaming-responses). Supports the test client's streaming context and incremental response iterators. Local execution pins HTTPX 0.28.1; no claim about a browser parser follows from this client test.

- NGINX authors, [proxy_buffering directive](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering), and Starlette maintainers, [middleware documentation at 0.47.3](https://raw.githubusercontent.com/encode/starlette/0.47.3/docs/middleware.md). Support the separate proxy-buffering and streaming-compression boundaries. Neither configuration path is exercised by the direct-loopback tests.

Verification: all ten real-loopback transport tests passed on Linux with CPython 3.13.11, Starlette 0.47.3, Uvicorn 0.35.0 using websockets-sansio, HTTPX 0.28.1, and websockets 16.0. Dependencies were installed only in a temporary virtual environment. RuntimeWarning was configured as an error. Tests cover UTF-8/JSON framing, invalid encoder fields and cursors, complete HTTP results/status, SSE event order/completion, fixture replay, terminal HTTP 204, multiple WebSocket messages, and text/binary close policies. All 11 primary-source URLs returned HTTP 200; source fragments, local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 61 QA files were checked. Study checkboxes and earlier lessons are unchanged. Remaining execution/evidence gaps: native browser EventSource behavior and rendering, proxy/compression paths, production disconnect cleanup, real provider cancellation/billing, and the reader's specific SSE implementation were not verified locally. The browser fragment, standards-based behavior, and project-reconstruction exercise are explicitly distinguished from executed transport tests; no production latency or durable-replay guarantee is claimed.

Verified on: 2026-12-10
