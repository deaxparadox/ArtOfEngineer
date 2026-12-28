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
