from random import Random


def retry_delay(now_ms, deadline_ms, retry_index, retry_after_ms, rng, reserve_ms=120):
    ceiling_ms = min(400, 50 * 2 ** retry_index)
    jitter_ms = rng.randint(0, ceiling_ms)
    delay_ms = max(jitter_ms, retry_after_ms or 0)
    if now_ms + delay_ms + reserve_ms > deadline_ms:
        return None
    return delay_ms


def main():
    rng = Random(5)
    shared_quota = retry_delay(100, 850, 0, 200, rng)
    no_hint = retry_delay(300, 850, 1, None, rng)
    too_late = retry_delay(700, 850, 2, 200, rng)
    assert shared_quota == 200
    assert 0 <= no_hint <= 100
    assert too_late is None
    print(f"provider delay={shared_quota} ms; jittered delay={no_hint} ms")
    print("last retry:", too_late)


if __name__ == "__main__":
    main()
