"""Exercise an observation-driven loop with scripted proposals."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    kind: str
    value: str


def propose(history):
    if not history:
        return "read_policy"
    if history[-1] == Observation("policy", "badge proof required"):
        return "read_badge"
    return "finish"


def investigate(propose_action, policy, badge, max_reads):
    readers = {
        "read_policy": lambda: Observation("policy", policy),
        "read_badge": lambda: Observation("badge", badge),
    }
    history = []
    while True:
        action = propose_action(tuple(history))
        if action == "finish":
            return "collect_finished", tuple(history)
        if action not in readers:
            return "invalid_proposal", tuple(history)
        if len(history) >= max_reads:
            return "read_limit", tuple(history)
        history.append(readers[action]())


def main():
    required = "badge proof required"
    finished, history = investigate(propose, required, "expires Friday", 2)
    assert finished == "collect_finished"
    assert history == (
        Observation("policy", required),
        Observation("badge", "expires Friday"),
    )
    print(finished, history)

    finished, history = investigate(propose, "review policy only", "unused", 2)
    assert finished == "collect_finished" and len(history) == 1
    print(finished, history)

    assert investigate(propose, required, "expires Friday", 1)[0] == "read_limit"
    assert investigate(lambda _: "create_draft", required, "", 2) == (
        "invalid_proposal", (),
    )
    assert len(investigate(lambda _: "read_policy", required, "", 2)[1]) == 2


if __name__ == "__main__":
    main()
