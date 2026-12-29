from dataclasses import dataclass

FRAME_MS = 100


@dataclass(frozen=True)
class Endpoint:
    last_voice_ms: int
    committed_ms: int


def endpoints(frames, silence_limit_ms):
    found = []
    last_voice = None
    quiet_ms = 0

    for index, kind in enumerate(frames, start=1):
        end_ms = index * FRAME_MS
        if kind == "speech":
            last_voice = end_ms
            quiet_ms = 0
        elif kind == "unknown":
            quiet_ms = 0
        elif kind == "quiet":
            if last_voice is None:
                continue
            quiet_ms += FRAME_MS
            if quiet_ms >= silence_limit_ms:
                found.append(Endpoint(last_voice, end_ms))
                last_voice = None
                quiet_ms = 0
        else:
            raise ValueError("unsupported frame class")
    return found


def main():
    utterance = ["speech"] * 3 + ["quiet"] * 5 + ["speech"] * 2 + ["quiet"] * 7
    fast = endpoints(utterance, 400)
    patient = endpoints(utterance, 700)
    assert fast == [Endpoint(300, 700), Endpoint(1_000, 1_400)]
    assert patient == [Endpoint(1_000, 1_700)]
    gap = ["speech"] + ["quiet"] * 3 + ["unknown"] + ["quiet"] * 2
    assert endpoints(gap, 400) == []
    print("400 ms: commits at", [event.committed_ms for event in fast])
    print("700 ms: commits at", [event.committed_ms for event in patient])
    print("missing-audio fixture did not trigger a silence endpoint")


if __name__ == "__main__":
    main()
