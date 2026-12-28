<a id="topic-6-10-2"></a>
# 6.10.2 Partial stream failure

The contractor sees “Your badge lasts seven days after issuance.” The spinner stops, and the Saturday approver never appears. Guide's proxy recorded HTTP 200, the status for a successful HTTP request, when the server opened the response. That status arrived before the rest of the answer existed. The ground truth for this drill is whether the client received the event that confirms the whole answer finished.

## 6.10.2.1 Find the last event seen at each boundary

**Streaming** sends parts of a response while the work is in progress. In Guide's fixture, a **delta** carries an added piece of text and a **terminal event** records the whole attempt's completion or failure. A **heartbeat** is a liveness message during an idle interval. It adds no answer text. In the [6.2.5 outcome reconciliation](QA-6.2.5-flat-error-rate-despite-the-symptom.md#topic-6-2-5), terminal counts explained why HTTP metrics missed user failures. Here, single-request event order identifies where to start diagnosis.

```text
Provider events -> Guide response writer -> Client display
delta 1, delta 2    delta 1, delta 2         delta 1
completed           completed queued        no terminal event
```

Correlate the provider, proxy, application, and client records by logical request and stream attempt. In the example above, the provider finished, and the client only saw the first delta. Check whether the application write finished and whether the proxy buffered or dropped events. A server record that a terminal event was enqueued or accepted by its local transport gives progress at that boundary. A client receipt gives evidence of delivery. If the provider record stops after one delta, examine its error or timeout first. If both the client and provider show completion and the approver is missing, the question becomes output completeness under [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3).

Compare time to first delta, time since last substantive delta, and elapsed time to a terminal event. These answer different operational questions. A heartbeat can prevent some idle proxies from closing a connection. It can also keep a stalled stream open, so an overall deadline still applies. Check response framing. With **server-sent events** (SSE), a text event normally ends at a blank line. An interrupted final event may never be delivered to the parser's listener. A captured fragment of that event still gives no proof of terminal delivery.

## 6.10.2.2 Keep displayed text provisional until completion

Before the HTTP response is committed, Guide can use the pre-stream failure policy from [6.10.1](QA-6.10.1-model-provider-outage.md#topic-6-10-1). After the 200 and body bytes are sent, use the application protocol. Send a typed terminal failure if the connection can still carry it. A client that sees the connection close without a terminal event records an interruption and marks the displayed prefix incomplete. This is enough to preserve the difference between a useful preview and a finished answer. An adapter for OpenAI Responses, for example, can map `response.completed` to the successful terminal event. A provider event that finishes one text part does not establish completion for the entire response.

This partial fragment stores the string fragments in `parts`. `"".join(parts)` concatenates them in order when the consumer reaches a terminal outcome.

```python
if event.kind == "delta":
    parts.append(event.text)
elif event.kind == "completed":
    return Outcome("completed", "".join(parts), True)
```

After the badge sentence, `parts` contains one string and remains provisional. A heartbeat leaves the list alone. When the iterator ends at that point, the function reaches the final `missing_terminal` outcome. A raised `ConnectionError` takes a separate path. Both leave `finalized` false. With a second delta followed by `completed`, `parts` has the badge and approver clauses and `finalized` becomes true.

## 6.10.2.3 Inject loss after the first visible sentence

Run `python code/6.10.2/stream_outcome.py` with Python 3.13. `disconnect_after` uses `yield` to make its first event available and resumes at the exception the next time the consumer requests an event. The fixture processes decoded events for one attempt in order. It demonstrates the outcome contract while leaving HTTP framing, transport cleanup, and concurrent retries to the integration that owns them. [stream_outcome.py](code/6.10.2/stream_outcome.py)

```python file=stream_outcome.py
"""Consume Guide's local, already-decoded stream events for one attempt."""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    kind: str
    text: str = ""


@dataclass(frozen=True)
class Outcome:
    status: str
    displayed_text: str
    finalized: bool


def consume(events: Iterable[Event]) -> Outcome:
    parts = []
    try:
        for event in events:
            if event.kind == "delta":
                parts.append(event.text)
            elif event.kind == "completed":
                return Outcome("completed", "".join(parts), True)
            elif event.kind == "failed":
                return Outcome("upstream_failed", "".join(parts), False)
            elif event.kind != "heartbeat":
                raise ValueError(f"Unknown Guide event: {event.kind}")
    except ConnectionError:
        return Outcome("disconnected", "".join(parts), False)

    return Outcome("missing_terminal", "".join(parts), False)


def disconnect_after(first):
    yield first
    raise ConnectionError("injected disconnect")


def main():
    first = Event("delta", "Your badge lasts seven days after issuance.")
    second = Event("delta", " The shift supervisor approves Saturday access.")
    heartbeat = Event("heartbeat")
    complete = consume((first, heartbeat, second, Event("completed")))
    truncated = consume((first, heartbeat))
    failed = consume((first, Event("failed")))
    disconnected = consume(disconnect_after(first))

    assert complete == Outcome("completed", first.text + second.text, True)
    assert truncated == Outcome("missing_terminal", first.text, False)
    assert failed == Outcome("upstream_failed", first.text, False)
    assert disconnected == Outcome("disconnected", first.text, False)
    assert consume(()) == Outcome("missing_terminal", "", False)
    print("Status after visible text:")
    for outcome in (complete, truncated, failed, disconnected):
        print(f"{outcome.status}: finalized={outcome.finalized}")


if __name__ == "__main__":
    main()
```

The executed fixture classifies only `completed` as finalized. The same visible prefix is classified as missing-terminal, upstream-failed, or disconnected depending on what the reader observed. In an integration test, drop a connection after the first complete event and verify both the client marker and the application outcome. Check that upstream work is canceled where supported and tracked until its slot is released. Some providers or intermediary services can continue after a caller disconnects. Distinguish local cancellation from confirmation that upstream work stopped.

## 6.10.2.4 Try it when the reply mentions a draft

Guide displayed “Draft D-41 is ready” but disconnected before the application completion event. The browser can reconnect, and the user is about to click retry. What do you permit?

**Worked answer.** Mark the attempt incomplete at the client. Check the authoritative draft state using the original operation identity. A repeated intent can be associated with that operation's existing verified result, where the tool and application support it. Treat a reconnect as continuation only if your application can replay the exact same authorized stream after an event cursor. An `EventSource` browser can send `Last-Event-ID` to report its last dispatched event ID on reconnection. The server still has to supply the retained events and enforce that cursor's identity and permissions. If continuation is unavailable, an eligible read-only request can start a separately labeled attempt within its retry policy. Appending a fresh generation to the previous prefix can duplicate or contradict it. The next drill follows what happens when reconnects and retries multiply across layers.

## Sources

- [Streaming API responses](https://developers.openai.com/api/docs/guides/streaming-responses#read-the-responses). Documents OpenAI Responses text deltas, completion, and incomplete or failed responses.
- [HTML Standard, Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html). WHATWG specifies EventSource reconnect behavior, event IDs, and handling of incomplete SSE framing.
- [HTTP & WebSocket ASGI Message Format, response start](https://asgi.readthedocs.io/en/latest/specs/www.html#response-start-send-event). ASGI HTTP sub-specification 2.5 describes response start, body messages, and disconnect behavior at the server interface.

Verified on: 2026-12-28
