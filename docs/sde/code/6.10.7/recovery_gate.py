"""Evaluate Guide's recovery check using synthetic, observed-window records."""

from dataclasses import dataclass, replace
from fractions import Fraction


TERMINAL_TARGET = Fraction(999, 1000)
TIMELY_TARGET = Fraction(95, 100)
MAX_MODEL_STARTS = Fraction(105, 100)
MIN_ELIGIBLE = 1_000
MAX_QUEUE_AGE_S = 30


@dataclass(frozen=True)
class Window:
    name: str
    eligible: int
    terminal_success: int
    timely_success: int
    model_starts: int
    oldest_pending_s: int
    probes_passed: bool


def ready(window):
    return (
        window.eligible >= MIN_ELIGIBLE
        and window.probes_passed
        and Fraction(window.terminal_success, window.eligible) >= TERMINAL_TARGET
        and Fraction(window.timely_success, window.eligible) >= TIMELY_TARGET
        and Fraction(window.model_starts, window.eligible) <= MAX_MODEL_STARTS
        and window.oldest_pending_s <= MAX_QUEUE_AGE_S
    )


def burn_rate(successes, eligible, target):
    bad_fraction = Fraction(eligible - successes, eligible)
    return bad_fraction / (1 - target)


def main():
    windows = (
        Window("fault", 1000, 900, 850, 1800, 240, True),
        Window("contained", 1000, 997, 966, 1060, 165, True),
        Window("probe", 1000, 1000, 978, 1020, 25, True),
        Window("old queue", 1000, 999, 975, 1020, 92, True),
        Window("ramp 1", 1000, 999, 971, 1010, 24, True),
        Window("ramp 2", 1000, 1000, 980, 1010, 21, True),
    )
    incident = windows[0]
    terminal_burn = burn_rate(incident.terminal_success, incident.eligible, TERMINAL_TARGET)
    timely_burn = burn_rate(incident.timely_success, incident.eligible, TIMELY_TARGET)
    assert terminal_burn == 100 and timely_burn == 3
    print(f"Fault-window burn rates: terminal={terminal_burn}x, timely={timely_burn}x")

    streak = 0
    observed = []
    for window in windows:
        streak = streak + 1 if ready(window) else 0
        observed.append(streak)
        print(f"{window.name}: consecutive passing windows={streak}")

    assert observed == [0, 0, 1, 0, 1, 2]
    assert not ready(replace(windows[-1], probes_passed=False))
    assert not ready(Window("too little traffic", 50, 50, 50, 50, 0, True))


if __name__ == "__main__":
    main()
