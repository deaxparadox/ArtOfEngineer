"""Reconcile and allocate a synthetic daily billing slice for Guide."""

from collections import defaultdict
from dataclasses import dataclass, replace
from fractions import Fraction


@dataclass(frozen=True)
class Charge:
    line_id: str
    category: str
    cents: int
    guide_share: Fraction | None = Fraction(1)


def allocate(charges, billed_cents):
    if len({row.line_id for row in charges}) != len(charges):
        raise ValueError("duplicate billing line")
    if sum(row.cents for row in charges) != billed_cents:
        raise ValueError("line items disagree with billing control total")

    guide = defaultdict(Fraction)
    other = Fraction(0)
    unresolved = 0
    for row in charges:
        if row.guide_share is None:
            unresolved += row.cents
            continue
        if not 0 <= row.guide_share <= 1:
            raise ValueError("allocation share outside [0, 1]")
        guide_cents = row.cents * row.guide_share
        guide[row.category] += guide_cents
        other += row.cents - guide_cents
    return dict(guide), other, unresolved


def main():
    charges = (
        Charge("g1", "serving", 1500),  # completed first model attempts
        Charge("g2", "serving", 300),   # failed first model attempts
        Charge("g3", "serving", 600),   # subsequent model attempts
        Charge("q1", "serving", 200),   # query embeddings
        Charge("r1", "serving", 300),   # reranking
        Charge("t1", "serving", 300),   # separately metered tools
        Charge("i1", "refresh", 400),   # extraction and ingestion
        Charge("i2", "refresh", 400),   # document embeddings
        Charge("i3", "refresh", 100),   # remaining index build work
        Charge("s1", "storage", 400, Fraction(1, 2)),
        Charge("w1-active", "active workers", 800, Fraction(60, 80)),
        Charge("w1-idle", "idle workers", 400, Fraction(3, 4)),
        Charge("u1", "ownership pending", 200, None),
    )
    guide, other, unresolved = allocate(charges, 5900)
    assert guide == {"serving": 3200, "refresh": 900, "storage": 200,
                     "active workers": 600, "idle workers": 300}
    guide_total = sum(guide.values())
    assert (guide_total, other, unresolved) == (5200, 500, 200)
    assert guide_total + other + unresolved == 5900
    print(f"Cents: Guide={guide_total}, other={other}, unresolved={unresolved}")

    reviewed_row = replace(charges[-1], guide_share=Fraction(0))
    final, other, unresolved = allocate((*charges[:-1], reviewed_row), 5900)
    assert final.get("ownership pending", 0) == 0
    assert sum(final.values()) == guide_total
    assert (other, unresolved) == (700, 0)
    print(f"After review: Guide={sum(final.values())}, other={other}, unresolved={unresolved}")

    try:
        allocate(charges[:-1], 5900)
    except ValueError as error:
        assert str(error) == "line items disagree with billing control total"
    else:
        raise AssertionError("accepted an incomplete import")


if __name__ == "__main__":
    main()
