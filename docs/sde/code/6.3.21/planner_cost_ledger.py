"""Attribute illustrative model charges to workflow runs and steps."""

from collections import Counter
from dataclasses import dataclass

INPUT_MICRODOLLARS = 2
OUTPUT_MICRODOLLARS = 8


@dataclass(frozen=True)
class Usage:
    run: str
    step: str
    input_tokens: int
    output_tokens: int


def charge_by_run_and_step(calls: list[Usage]) -> Counter[tuple[str, str]]:
    charges: Counter[tuple[str, str]] = Counter()
    for call in calls:
        charge = call.input_tokens * INPUT_MICRODOLLARS
        charge += call.output_tokens * OUTPUT_MICRODOLLARS
        charges[call.run, call.step] += charge
    return charges


def main() -> None:
    calls = [
        Usage("baseline", "answer", 1000, 250),
        Usage("expanded", "plan", 1000, 250),
        *[Usage("expanded", "review candidate", 1000, 250) for _ in range(8)],
        Usage("expanded", "synthesize", 1000, 250),
        Usage("failed", "plan", 1000, 250),
        Usage("failed", "review candidate", 1000, 250),
    ]
    by_step = charge_by_run_and_step(calls)
    by_run: Counter[str] = Counter()
    for (run, _step), charge in by_step.items():
        by_run[run] += charge

    assert by_run == {"baseline": 4000, "expanded": 40_000, "failed": 8000}
    assert by_step["expanded", "review candidate"] == 32_000
    expanded_variant_spend = by_run["expanded"] + by_run["failed"]
    assert expanded_variant_spend == 48_000
    print(f"Expanded: {by_run['expanded'] // by_run['baseline']}x baseline modeled cost")
    print(f"Expanded variant: ${expanded_variant_spend / 1_000_000:.3f} per completed run")


if __name__ == "__main__":
    main()
