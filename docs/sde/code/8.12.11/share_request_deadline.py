from dataclasses import dataclass


@dataclass
class Clock:
    now_ms: int = 0


class TemporaryProviderError(Exception):
    pass


@dataclass
class Provider:
    name: str
    duration_ms: int
    fail: bool = False
    calls: int = 0

    def route(self, clock, timeout_ms):
        self.calls += 1
        if self.duration_ms > timeout_ms:
            clock.now_ms += timeout_ms
            raise TimeoutError(f"{self.name} exceeded attempt timeout")
        clock.now_ms += self.duration_ms
        if self.fail:
            raise TemporaryProviderError(self.name)
        return "lookup_policy"


def request_route(clock, deadline_ms, providers, *, response_margin_ms, min_attempt_ms, cap_ms):
    for provider in providers:
        available = deadline_ms - clock.now_ms - response_margin_ms
        if available < min_attempt_ms:
            break
        try:
            return provider.route(clock, min(available, cap_ms))
        except (TemporaryProviderError, TimeoutError):
            continue
    return "unavailable"


def main():
    clock = Clock(100)  # Admission and preparation have already consumed 100 ms.
    primary, fallback = Provider("primary", 400, True), Provider("alternate", 180)
    result = request_route(clock, 900, [primary, fallback],
                           response_margin_ms=100, min_attempt_ms=150, cap_ms=500)
    assert result == "lookup_policy" and clock.now_ms == 680

    second_clock = Clock(100)
    slow, unused = Provider("slow", 900), Provider("alternate", 180)
    result = request_route(second_clock, 800, [slow, unused],
                           response_margin_ms=100, min_attempt_ms=150, cap_ms=500)
    assert result == "unavailable" and second_clock.now_ms == 600 and unused.calls == 0
    print("alternate completed at", clock.now_ms, "ms")
    print("insufficient remaining time; alternate starts:", unused.calls)


if __name__ == "__main__":
    main()
