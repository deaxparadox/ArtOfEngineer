"""Compare first-audio budgets on a synthetic voice timeline."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Timing:
    endpoint_ms: int
    transcript_ready_ms: int
    policy_read_ms: int
    first_token_ms: int
    remainder_of_phrase_ms: int
    first_tts_chunk_ms: int
    delivery_and_playout_ms: int


@dataclass(frozen=True)
class Timeline:
    turn_ready_ms: int
    policy_ready_ms: int
    model_started_ms: int
    phrase_ready_ms: int
    audio_ready_ms: int
    first_playout_ms: int


def plan(timing, *, prefetch_policy):
    turn_ready = max(timing.endpoint_ms, timing.transcript_ready_ms)
    policy_start = 0 if prefetch_policy else turn_ready
    policy_ready = policy_start + timing.policy_read_ms
    model_start = max(turn_ready, policy_ready)
    phrase_ready = model_start + timing.first_token_ms + timing.remainder_of_phrase_ms
    audio_ready = phrase_ready + timing.first_tts_chunk_ms
    return Timeline(
        turn_ready, policy_ready, model_start, phrase_ready,
        audio_ready, audio_ready + timing.delivery_and_playout_ms,
    )


def main():
    timing = Timing(
        endpoint_ms=230, transcript_ready_ms=300, policy_read_ms=180,
        first_token_ms=110, remainder_of_phrase_ms=65,
        first_tts_chunk_ms=125, delivery_and_playout_ms=90,
    )
    budget_ms = 750
    cases = (
        ("serial lookup", timing, False, Timeline(300, 480, 480, 655, 780, 870)),
        ("prefetch", timing, True, Timeline(300, 180, 300, 475, 600, 690)),
        (
            "earlier endpoint", replace(timing, endpoint_ms=140), True,
            Timeline(300, 180, 300, 475, 600, 690),
        ),
        (
            "slower prefetch", replace(timing, policy_read_ms=410), True,
            Timeline(300, 410, 410, 585, 710, 800),
        ),
    )
    for label, data, prefetch, expected in cases:
        observed = plan(data, prefetch_policy=prefetch)
        assert observed == expected
        budget_result = "within budget" if observed.first_playout_ms <= budget_ms else "late"
        print(f"{label}: {observed.first_playout_ms} ms, {budget_result}")


if __name__ == "__main__":
    main()
