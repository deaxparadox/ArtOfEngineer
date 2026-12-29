<a id="topic-8-11-12"></a>
# 8.11.12 Isolate parallel tool failures and control shared state

Before showing the proposal for `visit-17`, Guide reads the current policy and checks the badge status. It also fetches a Site A map link. It can start all three together. If the map times out, the reviewer can still see a grounded proposal. If the current policy times out, Guide should preserve the completed badge check and wait for policy evidence.

## 8.11.12.1 Make a branch return its own outcome

Each branch gets the run’s scoped input snapshot and returns a typed result. The result includes the field it owns and either a value or a known failure. Give each read a deadline drawn from the shared ledger in [8.11.5](QA-8.11.5-time-step-and-token-budgets.md#topic-8-11-5). Avoid having branches overwrite an entire review record as they finish. If both started from an empty state, the last full-state update can erase a successful sibling.

Python’s `asyncio.TaskGroup` starts child tasks under one scope and waits for them to finish. An unhandled ordinary exception in one task cancels the remaining tasks and raises a group of errors. A known timeout on an independent read can instead become data that the join interprets. Catch the expected timeout and allow unexpected exceptions or parent cancellation to keep their normal behavior.

## 8.11.12.2 Merge by ownership and inspect required fields

The runnable [merge_parallel_reads.py](code/8.11.12/merge_parallel_reads.py) uses Python 3.13. Its mock reads yield at `asyncio.sleep(0)`. A timeout of zero in a failing fixture expires once the task yields. The join reads each task’s result after exiting the group. A branch that returned `ReadResult("map", None, "timeout")` leaves policy and badge results available.

```python
core = (results["policy"], results["badge"])
ready = all(result.error is None for result in core)
```

With both required results, the run can prepare a review without a link. In a second run, policy also times out, so `ready` is false and the join still retains the badge result. The merge refuses two conflicting results for one field. Last completion order carries no authority to decide between W10 and W11.

```python file=merge_parallel_reads.py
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
```

In the durable path, write each accepted branch result under a key such as run, stage, and branch, with its evidence revision. The join should read the committed results from a known stage and produce one transition. A run can then retry only the missing read when its successful siblings remain relevant. If the visit scope or required snapshot changes while work is in flight, reject stale results or refresh the dependent inputs together. Keep the actual draft write after consolidation and approval, so the join can verify one complete command.

## 8.11.12.3 Try two successful but inconsistent policy reads

The primary policy branch returns W10 and a second source returns W11. Both are successful HTTP responses. Should the last result set the policy?

**Worked answer.** Transport success says both endpoints responded. Neither reply establishes that it is the authoritative revision for this visit just by arriving later. Choose the current revision using the relevant source authority and scope and record the discrepancy. A trace should let operations see which branch timed out or disagreed while limiting the evidence it exposes.

## Sources

- Python 3.13 documents task groups, exception handling, and cancellation-based timeouts. [Coroutines and tasks](https://docs.python.org/3.13/library/asyncio-task.html)
- LangGraph shows how parallel updates can use explicit reducers. [Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)

Verified on: 2026-12-29
