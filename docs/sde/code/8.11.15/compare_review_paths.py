from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    roster: tuple[str, ...]
    partner_roster: tuple[str, ...]
    partner_reference: bool
    suggestion: str
    expected_visit: str | None


@dataclass(frozen=True)
class Outcome:
    visit: str | None
    reads: int
    model_calls: int


def find_review(case, *, use_model):
    route = case.suggestion if use_model else "roster"
    if route == "roster":
        records = case.roster
    elif route == "partner_roster" and case.partner_reference:
        records = case.partner_roster
    else:
        return Outcome(None, 0, int(use_model))

    if len(records) != 1:
        return Outcome(None, 1, int(use_model))

    # The fixture's second read is the trusted Site A W10 policy.
    return Outcome(records[0], 2, int(use_model))


def main():
    cases = (
        Case("explicit", ("visit-17",), (), False, "roster", "visit-17"),
        Case("partner alias", (), ("visit-17",), True, "partner_roster", "visit-17"),
        Case("ambiguous", ("visit-17", "visit-18"), (), False, "roster", None),
        Case("outside scope", (), (), False, "partner_roster", None),
    )
    totals = {}
    for label, use_model in (("fixed", False), ("model-directed", True)):
        correct = reads = model_calls = 0
        for case in cases:
            result = find_review(case, use_model=use_model)
            correct += result.visit == case.expected_visit
            reads += result.reads
            model_calls += result.model_calls
            print(label, case.name, result.visit or "clarify")
        totals[label] = (correct, reads, model_calls)
        print(label, "correct, reads, model calls:", totals[label])

    assert totals == {"fixed": (3, 5, 0), "model-directed": (4, 5, 4)}


if __name__ == "__main__":
    main()
