"""Resolve prepared interruption decisions at a known playback offset."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Phrase:
    end_ms: int
    text: str


@dataclass(frozen=True)
class PausedResponse:
    generation: int
    played_ms: int
    phrases: tuple[Phrase, ...]


@dataclass(frozen=True)
class Decision:
    active_generation: int
    resume_from_ms: int | None
    heard_prefix: tuple[str, ...]


def resolve_overlap(paused, *, caller_takes_turn):
    if not caller_takes_turn:
        return Decision(paused.generation, paused.played_ms, ())

    heard = tuple(phrase.text for phrase in paused.phrases if phrase.end_ms <= paused.played_ms)
    return Decision(paused.generation + 1, None, heard)


def can_play(chunk_generation, decision):
    return chunk_generation == decision.active_generation


def main():
    phrases = (
        Phrase(320, "For Site A,"),
        Phrase(830, "the site access manager approves Saturday access."),
    )
    paused = PausedResponse(7, 450, phrases)

    interrupt = resolve_overlap(paused, caller_takes_turn=True)
    assert interrupt == Decision(8, None, ("For Site A,",))
    assert not can_play(7, interrupt)
    assert can_play(8, interrupt)
    print("Correction:", interrupt.heard_prefix, "active generation", interrupt.active_generation)

    acknowledgement = resolve_overlap(paused, caller_takes_turn=False)
    assert acknowledgement == Decision(7, 450, ())
    assert can_play(7, acknowledgement)
    print("Acknowledgement: resume from", acknowledgement.resume_from_ms, "ms")

    before_first_phrase = PausedResponse(7, 120, phrases)
    assert resolve_overlap(before_first_phrase, caller_takes_turn=True).heard_prefix == ()


if __name__ == "__main__":
    main()
