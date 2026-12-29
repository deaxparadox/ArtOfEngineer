"""Select recovery outcomes from prepared failure evidence."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    outcome: str
    remaining_ms: int
    alternate_eligible: bool
    alternate_ms: int
    confirmed_facts: tuple[str, ...] = ()
    effect_id: str | None = None


def recover(case, finish_ms=25):
    if case.outcome == "write_unknown":
        if case.effect_id is None:
            return "investigate_manually", None
        return "reconcile", case.effect_id
    if case.outcome == "denied":
        return "denied", None
    if (
        case.outcome == "read_unavailable"
        and case.alternate_eligible
        and case.alternate_ms + finish_ms <= case.remaining_ms
    ):
        return "alternate_read", None
    if case.confirmed_facts:
        return "supported_partial", case.confirmed_facts
    if case.outcome == "no_evidence":
        return "missing_evidence", None
    return "unavailable", None


def main():
    policy = ("W10: site access manager",)
    cases = (
        (Case("read_unavailable", 120, True, 80), ("alternate_read", None)),
        (
            Case("read_unavailable", 90, True, 80, policy),
            ("supported_partial", policy),
        ),
        (Case("read_unavailable", 120, False, 30), ("unavailable", None)),
        (
            Case("write_unknown", 120, True, 30, policy, "intent-17"),
            ("reconcile", "intent-17"),
        ),
        (Case("denied", 120, True, 30), ("denied", None)),
    )
    for case, expected in cases:
        result = recover(case)
        assert result == expected
        print(result)
    assert recover(Case("write_unknown", 0, False, 0)) == ("investigate_manually", None)
    assert recover(Case("no_evidence", 120, True, 80)) == ("missing_evidence", None)


if __name__ == "__main__":
    main()
