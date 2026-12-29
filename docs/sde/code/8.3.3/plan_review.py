"""Execute validated dependency plans over local review facts."""

from collections.abc import Callable


def read_policy(results):
    return "W10"


def read_badge(results):
    return "expires Friday"


def prepare_review(results):
    return f"Review under {results['policy']}; badge {results['badge']}"


STEPS: dict[str, tuple[set[str], Callable]] = {
    "policy": (set(), read_policy),
    "badge": (set(), read_badge),
    "review": ({"policy", "badge"}, prepare_review),
}


def execute(plan, max_steps):
    if len(plan) > max_steps or len(plan) != len(set(plan)):
        raise ValueError("too many steps or a repeated step")
    seen = set()
    for step in plan:
        if step not in STEPS or not STEPS[step][0] <= seen:
            raise ValueError(f"unknown step or missing dependency: {step}")
        seen.add(step)
    if "review" not in seen:
        raise ValueError("plan does not produce a review")

    results = {}
    for step in plan:
        dependencies, operation = STEPS[step]
        inputs = {key: results[key] for key in dependencies}
        results[step] = operation(inputs)
    return results


def main():
    plan = ("policy", "badge", "review")
    expected = "Review under W10; badge expires Friday"
    assert execute(plan, 3)["review"] == expected
    assert execute(("badge", "policy", "review"), 3)["review"] == expected
    print(expected)
    try:
        execute(("policy", "review", "badge"), 3)
    except ValueError as error:
        print(error)
    else:
        raise AssertionError("the early review should have been rejected")


if __name__ == "__main__":
    main()
