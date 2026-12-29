"""Score ranking coverage and emitted claims as separate outcomes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Trace:
    name: str
    ranked: tuple[str, ...]
    output: tuple[tuple[str, str], ...]


def evaluate(trace, eligible, expected, limit):
    context = tuple(source for source in trace.ranked if source in eligible)[:limit]
    required = {source for source, _ in expected}
    coverage = len(required.intersection(context)) / len(required)
    claims_match = set(trace.output) == set(expected)
    supported = claims_match and all(source in context for source, _ in trace.output)
    return context, coverage, supported


def main():
    expected = (("W10", "site access manager"), ("C42", "seven days"))
    eligible = {"W10", "C42", "map"}
    traces = (
        (Trace("lost evidence", ("W9", "W10", "map", "C42"), expected[:1]), 0.5, False),
        (Trace("wrong claim", ("W10", "C42"), (("W10", "shift supervisor"), expected[1])), 1.0, False),
        (Trace("complete", ("W10", "C42"), expected), 1.0, True),
    )
    for trace, expected_coverage, expected_success in traces:
        context, coverage, success = evaluate(trace, eligible, expected, limit=2)
        assert (coverage, success) == (expected_coverage, expected_success)
        print(trace.name, context, coverage, success)


if __name__ == "__main__":
    main()
