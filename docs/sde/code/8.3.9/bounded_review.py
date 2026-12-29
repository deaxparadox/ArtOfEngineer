"""Stop repeated or unaffordable reads in a simulated review loop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Read:
    fact: str
    target: str
    revision: str
    simulated_ms: int


def investigate(proposals, max_reads, deadline_ms, finish_ms):
    evidence = {}
    elapsed_ms = 0
    for read in proposals:
        key = (read.fact, read.target, read.revision)
        if key in evidence:
            return "no_progress", evidence
        if len(evidence) >= max_reads:
            return "read_limit", evidence
        if elapsed_ms + read.simulated_ms + finish_ms > deadline_ms:
            return "deadline", evidence
        elapsed_ms += read.simulated_ms
        evidence[key] = {"policy": "site access manager", "badge": "expires Friday"}[read.fact]
    return "finished", evidence


def main():
    policy = Read("policy", "site-a", "W10", 40)
    badge = Read("badge", "visit-17", "badge-v2", 60)

    for proposals, cap, deadline, expected in (
        ((policy, policy), 3, 150, "no_progress"),
        ((policy, badge), 3, 110, "deadline"),
        ((policy, badge), 1, 150, "read_limit"),
        ((policy, badge), 2, 125, "finished"),
    ):
        status, evidence = investigate(proposals, cap, deadline, finish_ms=25)
        assert status == expected
        assert len(evidence) == (2 if status == "finished" else 1)
        print(status, [key[0] for key in evidence])


if __name__ == "__main__":
    main()
