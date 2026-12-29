"""Choose an eligible worker and provider for a prepared case."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Executor:
    worker: str
    provider: str
    purpose: str
    region: str
    accepts_private: bool
    supports_tools: bool
    estimated_ms: int
    estimated_cost_units: int


def choose(executors, *, purpose, region, private, tools, remaining_ms):
    eligible = [
        item for item in executors
        if item.purpose == purpose
        and item.region == region
        and (item.accepts_private or not private)
        and (item.supports_tools or not tools)
        and item.estimated_ms <= remaining_ms
    ]
    return min(
        eligible,
        key=lambda item: (item.estimated_cost_units, item.estimated_ms, item.provider),
        default=None,
    )


def main():
    catalogue = (
        Executor("policy", "public-a", "policy", "region-a", False, False, 30, 1),
        Executor("policy", "private-b", "policy", "region-a", True, False, 80, 3),
        Executor("policy", "remote-c", "policy", "region-b", True, True, 40, 2),
        Executor("review", "private-d", "review", "region-a", True, True, 95, 4),
        Executor("review", "private-e", "review", "region-a", True, False, 55, 2),
    )
    for purpose, private, tools, budget, expected in (
        ("policy", False, False, 100, "public-a"),
        ("policy", True, False, 100, "private-b"),
        ("review", True, True, 100, "private-d"),
        ("review", True, True, 90, None),
    ):
        result = choose(
            catalogue, purpose=purpose, region="region-a", private=private,
            tools=tools, remaining_ms=budget,
        )
        provider = result.provider if result is not None else None
        assert provider == expected
        print(purpose, provider if provider else "no eligible executor")


if __name__ == "__main__":
    main()
