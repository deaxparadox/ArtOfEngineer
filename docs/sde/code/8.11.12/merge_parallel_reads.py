import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class ReadResult:
    field: str
    value: str | None
    error: str | None = None


async def read(field, value, *, time_out=False):
    try:
        async with asyncio.timeout(0 if time_out else 1):
            await asyncio.sleep(0)
            return ReadResult(field, value)
    except TimeoutError:
        return ReadResult(field, None, "timeout")


def merge(results):
    merged = {}
    for result in results:
        previous = merged.get(result.field)
        if previous is not None and previous != result:
            raise ValueError(f"conflicting results for {result.field}")
        merged[result.field] = result
    return merged


async def gather_evidence(*, policy_times_out=False):
    async with asyncio.TaskGroup() as group:
        policy = group.create_task(read("policy", "W10", time_out=policy_times_out))
        badge = group.create_task(read("badge", "current"))
        map_link = group.create_task(read("map", "Site A map", time_out=True))

    results = merge((policy.result(), badge.result(), map_link.result()))
    core = (results["policy"], results["badge"])
    ready = all(result.error is None for result in core)
    return ready, results


async def main():
    ready, results = await gather_evidence()
    assert ready and results["map"].error == "timeout"
    assert results["policy"].value == "W10"
    print("ready:", ready, "optional map:", results["map"].error)

    ready, results = await gather_evidence(policy_times_out=True)
    assert not ready and results["badge"].value == "current"
    print("ready:", ready, "badge retained:", results["badge"].value)

    try:
        merge((ReadResult("policy", "W10"), ReadResult("policy", "W11")))
    except ValueError:
        pass
    else:
        raise AssertionError("a conflicting update became last-write-wins")


if __name__ == "__main__":
    asyncio.run(main())
