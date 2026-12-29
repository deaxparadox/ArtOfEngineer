<a id="topic-8-3-3"></a>
# 8.3.3 Plan-and-execute

A coordinator wants Guide to prepare a weekend review packet. Site A's policy revision and the contractor's existing badge record live in different services. Either can be read first, and the review needs both. If Guide asks a model for each successive read, it adds decision calls even though those dependencies are already known. The alternative is to plan the work at the boundary where those relationships are visible, then let the application carry it out.

## 8.3.3.1 Write the plan in terms the executor can check

In **plan-and-execute**, a planner proposes a sequence or graph of steps before an executor runs them. A planner can be a model or deterministic code. If the inputs and order are already fixed, the application can construct the plan directly. If the work differs between requests, a model can propose steps from a known catalogue. A plan should name a purpose, reference authorized targets, and express which previous results each step requires. Free-form instructions like “check and prepare everything” leave the executor no way to establish when it can run a step.

```text
Read current policy ----+
                        +-> prepare review text
Read known badge -------+
```

The arrows represent dependencies. In this example the badge ID and authorization are already resolved, so there is no edge between the two reads. The review step is a **join**, a point that can run only when its required predecessors are ready. If Guide still had to find the badge ID in the visit record, it would add a visit lookup as a prerequisite of the badge read. Read ordering determines what the executor is allowed to parallelize, so guessing independence can give the review missing or mismatched inputs.

## 8.3.3.2 Validate before executing any step

Guide receives a proposed order `policy, badge, review`. The trusted `STEPS` catalogue records the dependencies and operation attached to each supported name. `seen` starts empty. The first two steps have empty prerequisite sets, so each passes when visited. At the third step `{"policy", "badge"} <= seen` means that both are members of the set. If `review` appeared earlier, Guide would reject the whole plan before making a read.

```python
for step in plan:
    if step not in STEPS or not STEPS[step][0] <= seen:
        raise ValueError(f"unknown step or missing dependency: {step}")
    seen.add(step)
```

The second pass runs the validated steps. `results` maps completed step names to the values they produced. The executor passes a step only the inputs its dependencies identify. For `review`, those are `W10` and `expires Friday`, and the output describes an unfinished review. The fixture only allows one instance of each named step. A more general executor needs distinct step IDs, a cycle check for graph plans, and an explicit policy for results that completed while other branches failed.

Run `python code/8.3.3/plan_review.py` with Python 3.13. This example uses stub reads and a sequential executor, while checking that either permitted read order gives the same review. [plan_review.py](code/8.3.3/plan_review.py)

```python file=plan_review.py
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
```

The run produced `Review under W10; badge expires Friday` and rejected `policy, review, badge` at validation. Its catalogue proves dependency order for that small plan. Production plans also need outcome checks at execution time, including current access, time remaining, and validation of each real result. A dependency being finished is a different condition from a dependency having succeeded.

## 8.3.3.3 Replan only around the missing fact

Suppose the badge read returns “replaced” and the new badge ID is accessible through the same visit. Guide has evidence for `W10`. It can retain that completed read if it is still applicable and adjust the badge branch. This is **replanning**, making a new plan for outstanding work based on a result that invalidated the old plan. A replan needs a version and a bounded budget. Verify freshness of reused reads, and avoid turning a completed write into permission to execute a new one. [5.5.19](QA-5.5.19-agent-workflow-engine.md#topic-5-5-19) shows how approved intent and external effects are retained across replanning.

Planning up front helps when important dependencies are stable, independent work can overlap, or a simple executor can do the remaining steps. Waiting for an observation before planning another read may fit better when the first result determines nearly all the subsequent work, as in [8.3.2](QA-8.3.2-react.md#topic-8-3-2). Measure the complete case, including the planner, any validation retries, and the output checks. A shorter execution sequence can still cost more if it has to be planned twice.

## 8.3.3.4 Try it with a partial result

Both reads start. The badge service replies, and the policy lookup fails. The planner suggests preparing the review with the last revision it remembers. What would you allow?

**Worked answer.** Retain the confirmed badge result with its identity and freshness. The current policy is still a missing dependency. Retry within the run's deadline or return the supported badge fact and leave the review incomplete. A known deadline and a service error can both inform the next plan. Neither supplies a current policy. The next decision is whether this request even belongs on the review path to begin with.

## Sources

- LangChain, February 2024. Describes explicit planning, execution, and replanning architectures and their trade-offs. [Plan-and-Execute Agents](https://www.langchain.com/blog/planning-agents)
- Describes fixed edges and conditional routing in a graph executor. [LangGraph, Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)

Verified on: 2026-12-28
