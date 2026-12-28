"""Compare Guide's synthetic HTTP statuses and client-visible outcomes."""

from collections import Counter
from dataclasses import dataclass
from typing import Literal

TARGET_MS = 8_000


@dataclass(frozen=True)
class Terminal:
    kind: Literal["complete", "interrupted", "rejected"]
    elapsed_ms: int


@dataclass(frozen=True)
class Counts:
    attempts: int
    header_5xx: int
    complete: int
    on_time: int
    interrupted: int
    rejected: int
    unknown: int


def summarize(status_by_attempt: dict[int, int], terminal_by_attempt: dict[int, Terminal]) -> Counts:
    if terminal_by_attempt.keys() - status_by_attempt.keys():
        raise ValueError("terminal record outside the selected arrival cohort")

    outcomes: Counter[str] = Counter()
    on_time = 0
    for attempt_id in status_by_attempt:
        terminal = terminal_by_attempt.get(attempt_id)
        if terminal is None:
            outcomes["unknown"] += 1
            continue
        outcomes[terminal.kind] += 1
        if terminal.kind == "complete" and terminal.elapsed_ms <= TARGET_MS:
            on_time += 1

    return Counts(
        attempts=len(status_by_attempt),
        header_5xx=sum(500 <= status < 600 for status in status_by_attempt.values()),
        complete=outcomes["complete"],
        on_time=on_time,
        interrupted=outcomes["interrupted"],
        rejected=outcomes["rejected"],
        unknown=outcomes["unknown"],
    )


def main() -> None:
    statuses = {attempt_id: 200 for attempt_id in range(999)}
    statuses[999] = 503
    baseline = {attempt_id: Terminal("complete", 2_000) for attempt_id in range(999)}
    baseline[999] = Terminal("rejected", 100)

    incident = baseline.copy()
    for attempt_id in range(941, 949):
        incident[attempt_id] = Terminal("complete", 9_000)
    for attempt_id in range(949, 999):
        incident[attempt_id] = Terminal("interrupted", 5_000)

    missing_events = {key: event for key, event in incident.items() if event.kind != "interrupted"}
    expected = {
        "Baseline": (baseline, Counts(1000, 1, 999, 999, 0, 1, 0)),
        "Incident": (incident, Counts(1000, 1, 949, 941, 50, 1, 0)),
        "Missing events": (missing_events, Counts(1000, 1, 949, 941, 0, 1, 50)),
    }
    for label, (events, expected_counts) in expected.items():
        counts = summarize(statuses, events)
        assert counts == expected_counts
        print(
            f"{label}: HTTP 5xx {counts.header_5xx}/{counts.attempts}, "
            f"complete {counts.complete}, on time {counts.on_time}, "
            f"interrupted {counts.interrupted}, unknown {counts.unknown}"
        )


if __name__ == "__main__":
    main()
