"""Rehearse Guide's read-only pre-stream outage policy with simulated clocks."""

from dataclasses import dataclass


SEND_RESERVE_MS = 150
PRIMARY_CAP_MS = 700
FALLBACK_MIN_MS = 650


@dataclass(frozen=True)
class Provider:
    result: str
    service_ms: int

    def call(self, timeout_ms):
        if self.service_ms > timeout_ms:
            return "timeout", timeout_ms
        return self.result, self.service_ms


def answer(remaining_ms, primary, fallback, *, fallback_allowed):
    work_ms = remaining_ms - SEND_RESERVE_MS
    if work_ms <= 0:
        return 503, "deadline", 0

    result, waited_ms = primary.call(min(work_ms, PRIMARY_CAP_MS))
    if result == "ok":
        return 200, "primary", waited_ms
    if result == "bad_config":
        return 500, "configuration", waited_ms

    left_ms = work_ms - waited_ms
    if not fallback_allowed or left_ms < FALLBACK_MIN_MS:
        return 503, "unavailable", waited_ms

    result, fallback_ms = fallback.call(left_ms)
    waited_ms += fallback_ms
    if result == "ok":
        return 200, "fallback", waited_ms
    if result == "bad_config":
        return 500, "configuration", waited_ms
    return 503, "unavailable", waited_ms


def main():
    healthy = Provider("ok", 420)
    slow = Provider("ok", 3_000)
    unavailable = Provider("unavailable", 80)
    fallback = Provider("ok", 600)
    bad_config = Provider("bad_config", 60)

    assert answer(2_450, healthy, fallback, fallback_allowed=True) == (200, "primary", 420)
    assert answer(2_450, unavailable, fallback, fallback_allowed=True) == (200, "fallback", 680)
    recovered = answer(2_450, slow, fallback, fallback_allowed=True)
    assert recovered == (200, "fallback", 1_300)
    short = answer(1_300, slow, fallback, fallback_allowed=True)
    assert short == (503, "unavailable", 700)
    assert answer(150, healthy, fallback, fallback_allowed=True) == (503, "deadline", 0)
    assert answer(2_450, unavailable, fallback, fallback_allowed=False) == (503, "unavailable", 80)
    assert answer(2_450, bad_config, fallback, fallback_allowed=True) == (500, "configuration", 60)
    assert answer(2_450, slow, slow, fallback_allowed=True) == (503, "unavailable", 2_300)
    print(f"Primary timeout with fallback: {recovered}")
    print(f"Primary timeout with insufficient budget: {short}")


if __name__ == "__main__":
    main()
