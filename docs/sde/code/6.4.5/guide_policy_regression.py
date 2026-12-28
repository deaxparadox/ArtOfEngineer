"""Check labeled Guide responses without calling a model or a tool."""

from dataclasses import dataclass


RULES = {
    "validity": ("7 days after issuance", "C42"),
    "approver": ("shift supervisor", "W9"),
}


@dataclass(frozen=True)
class Case:
    eligible_context: frozenset[str]
    answerable: frozenset[str]


@dataclass(frozen=True)
class Claim:
    field: str
    value: str
    citation: str


@dataclass(frozen=True)
class Response:
    context: tuple[str, ...]
    claims: tuple[Claim, ...]
    withheld: frozenset[str] = frozenset()


def failures(case: Case, response: Response) -> set[str]:
    context = set(response.context)
    issues = {f"ineligible context: {source}" for source in context - case.eligible_context}
    for field in case.answerable:
        _, source = RULES[field]
        if source not in context:
            issues.add(f"missing evidence: {field}")

    answered = set()
    for claim in response.claims:
        if claim.field in answered:
            issues.add(f"duplicate claim: {claim.field}")
        answered.add(claim.field)
        if claim.field not in case.answerable:
            issues.add(f"unexpected claim: {claim.field}")
            continue
        value, source = RULES[claim.field]
        if claim.value != value:
            issues.add(f"wrong value: {claim.field}")
        if claim.citation != source or claim.citation not in context:
            issues.add(f"invalid citation: {claim.field}")

    issues.update(f"missing claim: {field}" for field in case.answerable - answered)
    if response.withheld != RULES.keys() - case.answerable:
        issues.add("incorrect insufficient-evidence outcome")
    return issues


def main() -> None:
    full = Case(frozenset({"C42", "E42", "P42", "W9"}), frozenset(RULES))
    restricted = Case(frozenset({"C42", "E42", "P42"}), frozenset({"validity"}))
    validity = Claim("validity", "7 days after issuance", "C42")
    approval = Claim("approver", "shift supervisor", "W9")
    repaired = Response(("C42", "W9"), (validity, approval))

    initial = Response(
        ("E42", "P42"),
        (Claim("validity", "30 days", "E42"), Claim("approver", "Site Operations", "P42")),
    )
    assert failures(full, initial) == {
        "missing evidence: validity", "missing evidence: approver",
        "wrong value: validity", "wrong value: approver",
        "invalid citation: validity", "invalid citation: approver",
    }
    assert failures(full, repaired) == set()
    missing_answer = Response(repaired.context, (approval,))
    assert failures(full, missing_answer) == {"missing claim: validity"}

    wrong_duration = Claim("validity", "30 days after issuance", "C42")
    assert failures(full, Response(repaired.context, (wrong_duration, approval))) == {
        "wrong value: validity"
    }

    partial = Response(("C42",), (validity,), frozenset({"approver"}))
    assert failures(restricted, partial) == set()
    assert failures(restricted, repaired) == {
        "ineligible context: W9", "unexpected claim: approver",
        "incorrect insufficient-evidence outcome",
    }
    print("Repaired answers pass. Retrieval, claim, and eligibility regressions fail.")


if __name__ == "__main__":
    main()
