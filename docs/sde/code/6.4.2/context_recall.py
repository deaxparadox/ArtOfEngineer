"""Locate missing, human-labeled evidence in Guide's synthetic trace."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Coverage:
    covered: int
    missing: tuple[str, ...]

    @property
    def recall(self) -> float | None:
        total = self.covered + len(self.missing)
        return self.covered / total if total else None


def measure(
    stage_ids: tuple[str, ...], evidence_by_fact: dict[str, frozenset[str]]
) -> Coverage:
    present = set(stage_ids)
    missing = tuple(
        fact for fact, alternatives in evidence_by_fact.items()
        if present.isdisjoint(alternatives)
    )
    return Coverage(len(evidence_by_fact) - len(missing), missing)


def main() -> None:
    expected = {
        "contractor validity": frozenset({"C42"}),
        "weekend approver": frozenset({"W9", "W9-copy"}),
    }
    stages = (
        ("First search", ("E42", "C42", "P42"), (1, ("weekend approver",))),
        ("Initial context", ("E42", "P42"), (0, ("contractor validity", "weekend approver"))),
        ("Keep contractor passage", ("C42", "P42"), (1, ("weekend approver",))),
        ("Follow manual reference", ("C42", "W9"), (2, ())),
    )
    for name, passages, (covered, missing) in stages:
        result = measure(passages, expected)
        assert result == Coverage(covered, missing)
        print(f"{name}: recall={result.recall:.0%}, missing={result.missing}")

    assert measure(("C42", "W9-copy", "W9-copy"), expected).recall == 1.0
    assert measure(("C42-heading", "W9"), expected).missing == ("contractor validity",)
    assert measure(("C42", "W8"), expected).recall == 0.5
    assert measure((), {}).recall is None


if __name__ == "__main__":
    main()
