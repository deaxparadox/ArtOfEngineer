"""Measure retained, manually annotated passages for three Guide cases."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Scores:
    recall: Fraction | None
    precision: Fraction | None
    reciprocal_rank: Fraction | None


def score_context(ranked, evidence_by_fact):
    present = set(ranked)
    covered = sum(
        bool(present.intersection(witnesses))
        for witnesses in evidence_by_fact.values()
    )
    relevant = set().union(*evidence_by_fact.values())
    recall = Fraction(covered, len(evidence_by_fact)) if evidence_by_fact else None
    precision = (
        Fraction(sum(passage in relevant for passage in ranked), len(ranked))
        if ranked else None
    )
    first_rank = next(
        (rank for rank, passage in enumerate(ranked, start=1) if passage in relevant),
        None,
    )
    reciprocal_rank = None
    if evidence_by_fact:
        reciprocal_rank = Fraction(1, first_rank) if first_rank else Fraction(0)
    return Scores(recall, precision, reciprocal_rank)


def main():
    duration = {"duration": {"C42"}}
    both = {**duration, "approver": {"W9"}}
    lookups = (
        (("C42", "E42", "P42"), duration),
        (("E42", "C42", "W9", "P42"), both),
        (("E42", "P42"), both),
    )
    a, b, c = (score_context(ranked, facts) for ranked, facts in lookups)
    assert a == Scores(Fraction(1), Fraction(1, 3), Fraction(1))
    assert b == Scores(Fraction(1), Fraction(1, 2), Fraction(1, 2))
    assert c == Scores(Fraction(0), Fraction(0), Fraction(0))
    ranks = [a.reciprocal_rank, b.reciprocal_rank, c.reciprocal_rank]
    assert sum(ranks) / len(ranks) == Fraction(1, 2)

    repeated = score_context(("C42", "C42", "E42"), both)
    assert repeated == Scores(Fraction(1, 2), Fraction(2, 3), Fraction(1))
    assert score_context((), both) == Scores(Fraction(0), None, Fraction(0))
    assert score_context((), {}) == Scores(None, None, None)
    print("Three answerable lookups have MRR 1/2. Duplicate slots add no coverage.")


if __name__ == "__main__":
    main()
