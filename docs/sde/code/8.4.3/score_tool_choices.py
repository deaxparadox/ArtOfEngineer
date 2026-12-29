"""Score prepared tool proposals without running any tools."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Proposal:
    name: str
    arguments: dict[str, str]


@dataclass(frozen=True)
class Case:
    label: str
    expected: Proposal | None


def evaluate(case, proposed, available):
    if proposed is None:
        return "correct" if case.expected is None else "missing_call"
    if proposed.name not in available:
        return "unavailable_tool"
    if case.expected is None:
        return "unnecessary_call"
    if proposed.name != case.expected.name:
        return "wrong_tool"
    if proposed.arguments != case.expected.arguments:
        return "wrong_arguments"
    return "correct"


def main():
    available = {"read_weekend_policy", "read_badge_record"}
    policy = Proposal("read_weekend_policy", {"site": "site-a"})
    badge = Proposal("read_badge_record", {"visit": "visit-17"})
    cases = (
        (Case("approver", policy), policy, "correct"),
        (Case("expiry", badge), policy, "wrong_tool"),
        (
            Case("expiry", badge),
            Proposal("read_badge_record", {"visit": "visit-18"}),
            "wrong_arguments",
        ),
        (Case("expiry", badge), None, "missing_call"),
        (Case("rewrite selected excerpt", None), policy, "unnecessary_call"),
        (Case("rewrite selected excerpt", None), None, "correct"),
        (Case("approver", policy), Proposal("prepare_review_draft", {}), "unavailable_tool"),
    )
    for case, proposal, expected in cases:
        result = evaluate(case, proposal, available)
        assert result == expected
        print(f"{case.label}: {result}")


if __name__ == "__main__":
    main()
