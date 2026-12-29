from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class Turn:
    first_audible_ms: int | None
    usable: bool


def meets_turn_target(turn, threshold_ms):
    return (
        turn.usable and turn.first_audible_ms is not None
        and turn.first_audible_ms <= threshold_ms
    )


def main():
    turns = [
        Turn(450, True), Turn(510, True), Turn(590, True), Turn(620, True),
        Turn(680, True), Turn(700, True), Turn(730, True), Turn(780, True),
        Turn(920, True), Turn(None, False),
    ]
    observed = sorted(turn.first_audible_ms for turn in turns if turn.first_audible_ms is not None)
    p95 = observed[ceil(0.95 * len(observed)) - 1]
    good = sum(meets_turn_target(turn, 800) for turn in turns)
    allowed_bad = len(turns) - ceil(0.90 * len(turns))
    bad = len(turns) - good

    interruption_tail_ms = [40, 110, None]
    stopped = sum(tail is not None and tail <= 75 for tail in interruption_tail_ms)
    assert (good, allowed_bad, bad, p95, stopped) == (8, 1, 2, 920, 1)
    assert not meets_turn_target(Turn(500, False), 800)
    print(f"usable within deadline: {good}/{len(turns)}; missed {bad}, allowed {allowed_bad}")
    print(f"observed first-audible p95: {p95} ms over {len(observed)} observations")
    print(f"verified stop within 75 ms: {stopped}/{len(interruption_tail_ms)}")


if __name__ == "__main__":
    main()
