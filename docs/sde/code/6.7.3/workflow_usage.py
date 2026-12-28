"""Price normalized usage and retain missing receipts in a Guide cost report."""
from dataclasses import dataclass, replace
from decimal import Decimal as D


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    cached_input: int
    write_30m: int
    write_12h: int
    output_tokens: int


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    workflow_id: str
    usage: Usage | None


def model_charge(usage):
    counts = (usage.input_tokens, usage.cached_input, usage.write_30m,
              usage.write_12h, usage.output_tokens)
    if any(type(value) is not int or value < 0 for value in counts):
        raise ValueError("token counts must be nonnegative integers")

    ordinary = usage.input_tokens - usage.cached_input - usage.write_30m - usage.write_12h
    if ordinary < 0:
        raise ValueError("input breakdown exceeds total input")
    return (
        ordinary * D("2") + usage.cached_input * D("0.20")
        + usage.write_30m * D("2.50") + usage.write_12h * D("5")
        + usage.output_tokens * D("8")
    ) / 1_000_000


def known_spend(outcomes, attempts, tool_charges):
    if tool_charges.keys() - outcomes.keys():
        raise ValueError("tool charge has no workflow")
    totals = {key: tool_charges.get(key, D(0)) for key in outcomes}
    seen = {}
    missing = set()
    for attempt in attempts:
        earlier = seen.get(attempt.attempt_id)
        if earlier is not None:
            if earlier != attempt:
                raise ValueError("conflicting records for one attempt")
            continue
        seen[attempt.attempt_id] = attempt
        if attempt.workflow_id not in totals:
            raise ValueError("attempt has no workflow")
        if attempt.usage is None:
            missing.add(attempt.attempt_id)
        else:
            totals[attempt.workflow_id] += model_charge(attempt.usage)
    return totals, missing


def main():
    a1 = Attempt("a1", "A", Usage(1600, 0, 1200, 0, 100))
    a2 = Attempt("a2", "A", Usage(2000, 1200, 0, 0, 200))
    b1 = Attempt("b1", "B", Usage(1000, 0, 0, 0, 50))
    outcomes = {"A": True, "B": False}
    tools = {"A": D("0.001")}
    totals, missing = known_spend(outcomes, (a1, a2, b1, a2), tools)
    assert totals == {"A": D("0.00904"), "B": D("0.00240")}
    assert not missing
    total = sum(totals.values())
    assert total / len(outcomes) == D("0.00572")
    assert total / sum(outcomes.values()) == D("0.01144")

    b2 = Attempt("b2", "B", None)
    partial, missing = known_spend(outcomes, (a1, a2, b1, b2), tools)
    assert partial == totals and missing == {"b2"}

    try:
        model_charge(Usage(100, 80, 40, 0, 0))
    except ValueError:
        pass
    else:
        raise AssertionError("accepted overlapping or inconsistent token counts")
    try:
        known_spend(outcomes, (a1, replace(a1, workflow_id="B")), tools)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted conflicting usage for the same attempt")
    print("Known spend $0.01144. Retried work, duplicate receipts, and missing usage checked.")


if __name__ == "__main__":
    main()
