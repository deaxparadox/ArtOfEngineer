<a id="topic-8-3-9"></a>
# 8.3.9 Loop and budget limits

Guide reads `W10` and learns that the site access manager handles Saturday approvals. Then it asks for the same policy again. The service returns the same fact. Guide now has two copies of one answer, still has no badge record, and has less time to respond. A cap on the number of reads would eventually end the loop. A better stopping decision can preserve time as soon as the next read has no reasonable way to change the case.

## 8.3.9.1 Define progress at the application boundary

A **loop** is the cycle that proposes a step, executes it, and feeds back its result. Progress is measured in the user's task. In the weekend review it could mean establishing the current policy, verifying which badge will be active, or receiving an authorized review decision. Different words in a proposed action can point to the same scoped read. Normalize the operation, target, and expected version where a version is known. If a successful read already verified that fact at the needed revision, serve the existing evidence or stop the no-progress branch. After a transient failure, the read still has no evidence and may merit one bounded retry. After a revision changes, a read under the new version can legitimately add information.

No-progress detection alone cannot bound a loop. A planner could cycle among different but unhelpful queries or expand the target set after each answer. Keep limits on model requests, attempted tool calls, retries, number of plan changes, and any child work. A total budget should travel across handoffs and alternate models. A counted step needs a precise definition. LangGraph's recursion limit counts graph supersteps, which can include more than one operation. If Guide charges one step for every model request, the run ledger still has to count those requests.

## 8.3.9.2 Leave time to finish with what you have

A **deadline** marks the latest time the current run may use for its response. Before a follow-up read, Guide subtracts time already spent and the time reserved to finish the user response. With a 110 ms illustrative deadline, a 40 ms policy lookup, and a 25 ms reserve, only 45 ms remain for optional work. The fixture badge lookup needs 60 ms. Starting it anyway could burn the time that would have allowed Guide to return the verified approver.

```python
if key in evidence:
    return "no_progress", evidence
if len(evidence) >= max_reads:
    return "read_limit", evidence
if elapsed_ms + read.simulated_ms + finish_ms > deadline_ms:
    return "deadline", evidence
```

The fixture counts accepted reads by the length of `evidence` because every dispatched read succeeds and adds exactly one fact. With real calls, increment the attempt count at dispatch, including attempts that fail or return duplicates. Use a monotonic clock, one intended for measuring elapsed time, and give downstream work a timeout tied to the remaining request deadline. The fixture supplies exact artificial durations. Runtime estimates can be wrong, and a timed-out caller may leave remote work running. Reconcile uncertain writes through the effect record before anyone repeats one.

Run `python code/8.3.9/bounded_review.py` using Python 3.13. The exercise compares repeat, deadline, step cap, and completion cases without sleeping. [bounded_review.py](code/8.3.9/bounded_review.py)

```python file=bounded_review.py
"""Stop repeated or unaffordable reads in a simulated review loop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Read:
    fact: str
    target: str
    revision: str
    simulated_ms: int


def investigate(proposals, max_reads, deadline_ms, finish_ms):
    evidence = {}
    elapsed_ms = 0
    for read in proposals:
        key = (read.fact, read.target, read.revision)
        if key in evidence:
            return "no_progress", evidence
        if len(evidence) >= max_reads:
            return "read_limit", evidence
        if elapsed_ms + read.simulated_ms + finish_ms > deadline_ms:
            return "deadline", evidence
        elapsed_ms += read.simulated_ms
        evidence[key] = {"policy": "site access manager", "badge": "expires Friday"}[read.fact]
    return "finished", evidence


def main():
    policy = Read("policy", "site-a", "W10", 40)
    badge = Read("badge", "visit-17", "badge-v2", 60)

    for proposals, cap, deadline, expected in (
        ((policy, policy), 3, 150, "no_progress"),
        ((policy, badge), 3, 110, "deadline"),
        ((policy, badge), 1, 150, "read_limit"),
        ((policy, badge), 2, 125, "finished"),
    ):
        status, evidence = investigate(proposals, cap, deadline, finish_ms=25)
        assert status == expected
        assert len(evidence) == (2 if status == "finished" else 1)
        print(status, [key[0] for key in evidence])


if __name__ == "__main__":
    main()
```

The run returned `no_progress`, `deadline`, and `read_limit` with only the verified policy. At a 125 ms illustrative deadline, both reads and the 25 ms reserve fit exactly and the run returned both facts. The equality boundary is a modelling choice. Production admission should allow for framework and network overhead and determine how to bound or cancel work that runs long.

## 8.3.9.3 Carry the ledger across retries and workers

Time and attempts do not measure how expensive one model request is. A separate run-level token or spend budget limits what repeated input and generated output can cost. [6.7.9](QA-6.7.9-agent-step-and-token-caps.md#topic-6-7-9) implements an atomic reservation before calls and keeps unresolved usage pending after a timeout. For parallel work, reserve against the same ledger before dispatch. A child worker should not inherit a fresh budget, and cancelling it locally does not prove that its remote usage is zero. When the run stops, retain evidence and the specific reason for stopping. Budget exhaustion is a partial outcome precisely when required evidence is still missing.

## 8.3.9.4 Try it with many small operations

Guide's per-model limit is three calls, but it can dispatch ten tool calls in one model message. The team claims the three-call limit guarantees cheap runs. What would you measure and limit?

**Worked answer.** Count each accepted tool attempt and reserve its resources before dispatch. Apply distinct limits to model requests, tool calls, and work running at the same time. Two parallel reads may fit the elapsed-time budget while exceeding a shared capacity or spend cap. Preserve enough budget to produce a truthful result and record attempts that finish after the user deadline. An alternate model must participate in those same limits, even if it is offered as a separate route.

## Sources

- Documents graph supersteps and the recursion limit that bounds graph execution. [LangGraph, Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api#recursion-limit)
- Explains request timeouts, layered retry costs, and retry admission under load. [AWS Builders’ Library, Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- Describes cost and latency trade-offs of added agent steps and stopping conditions for autonomous loops. [Anthropic, Building effective agents](https://www.anthropic.com/research/building-effective-agents)

Verified on: 2026-12-28
