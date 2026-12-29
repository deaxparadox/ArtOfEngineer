<a id="topic-8-3-5"></a>
# 8.3.5 LangGraph state and checkpointing

Guide has fetched Site A's policy and the contractor's badge record. Its review renderer fails just before it assembles the packet. The reads succeeded, and the plan tells us the renderer is the only remaining step. If the worker kept that progress in ordinary local variables, a replacement worker would start over. It could reread a changed policy and accidentally assemble a different packet without noticing the change.

## 8.3.5.1 Give each step a state update

**LangGraph** is an orchestration library. A **node** is a function that handles one step, and an **edge** determines when a downstream node may run. In Guide, graph **state** is the agreed collection of values that the nodes read and update. It holds the visit reference, evidence, and eventually the review text. The graph schema declares whose updates matter for each field. In the example `TypedDict` declares expected keys and their value types, while `total=False` allows each intermediate dictionary to omit keys that have yet to be produced. Validate external input at the application boundary.

A node returns a partial update. `read_policy` returns one entry for `evidence`, and `read_badge` returns a different entry for the same field. Because both reads can run in one **superstep**, a round whose updates are applied before subsequent nodes run, the graph needs an explicit rule to combine them. A **reducer** defines how an update combines with the current value. The list field below uses `add`, ordinary list concatenation. Without a compatible reducer, concurrent updates to the default single-value field conflict.

```python
class ReviewState(TypedDict, total=False):
    visit: str
    evidence: Annotated[list[str], add]
    review: str
```

Each reader contributes a one-item list. Guide reaches the join with both evidence items. Sorting just before rendering gives the fixture a stable display regardless of whose results are listed first. For a production graph, decide which updates are revisions, which append new facts, and whether reusing an evidence ID should replace an earlier entry. List concatenation alone would keep two entries with the same ID. Joining both readers with `add_edge(["policy", "badge"], "assemble")` requires both nodes to finish before assembly can begin.

## 8.3.5.2 Reopen the saved graph after a failed step

A **checkpoint** is saved execution state. It includes the values that have reached a boundary and enough scheduling information for the graph to identify pending work. A **checkpointer** stores these snapshots. LangGraph uses a **thread ID** to identify the execution history to load. Guide uses an application-owned value scoped to an authorized workflow. A user who knows a thread ID gains no permission to read it or resume it.

In the first invocation the reads complete and their updates reach the SQLite checkpoint. The renderer raises, so the saved snapshot's `next` field still names `assemble`. The lab uses `durability="sync"` so persistence of the preceding graph step finishes before a subsequent step starts. After closing the first SQLite connection, construct the same graph with a working renderer and the same checkpoint file. Passing `None` as input resumes the pending work from the persisted thread. A fresh input dictionary would instead submit input to that thread.

```text
Visit -> policy read ---+
                        +-> checkpoint -> assemble (fails)
      -> badge read ----+
Reopen the same thread -> assemble -> review
```

Use Python 3.13 and the pinned packages below. Run from `docs/sde`. The file lives in a temporary directory and the renderer failure is deliberately toggled. [checkpoint_review.py](code/8.3.5/checkpoint_review.py)

```sh
python -m pip install 'langgraph==1.3.6' 'langgraph-checkpoint-sqlite==3.2.0'
python code/8.3.5/checkpoint_review.py
```

```python file=checkpoint_review.py
"""Resume a review from a real SQLite-backed LangGraph checkpoint."""

from operator import add
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class ReviewState(TypedDict, total=False):
    visit: str
    evidence: Annotated[list[str], add]
    review: str


def build(saver, audit, review_available):
    def read_policy(state):
        audit.append(("policy", state["visit"]))
        return {"evidence": ["policy W10"]}

    def read_badge(state):
        audit.append(("badge", state["visit"]))
        return {"evidence": ["badge expires Friday"]}

    def assemble(state):
        if not review_available:
            raise RuntimeError("review renderer unavailable")
        evidence = ", ".join(sorted(state["evidence"]))
        return {"review": f"{state['visit']}: {evidence}"}

    graph = StateGraph(ReviewState)
    graph.add_node("policy", read_policy)
    graph.add_node("badge", read_badge)
    graph.add_node("assemble", assemble)
    graph.add_edge(START, "policy")
    graph.add_edge(START, "badge")
    graph.add_edge(["policy", "badge"], "assemble")
    graph.add_edge("assemble", END)
    return graph.compile(checkpointer=saver)


def main():
    config = {"configurable": {"thread_id": "acme-visit-17"}}
    audit = []
    with TemporaryDirectory() as directory:
        database = str(Path(directory) / "guide.sqlite")
        with SqliteSaver.from_conn_string(database) as saver:
            graph = build(saver, audit, review_available=False)
            try:
                graph.invoke({"visit": "visit-17"}, config, durability="sync")
            except RuntimeError as error:
                if str(error) != "review renderer unavailable":
                    raise
                print(error)
            else:
                raise AssertionError("the renderer should have failed")
            saved = graph.get_state(config)
            assert saved.next == ("assemble",)
            assert sorted(saved.values["evidence"]) == [
                "badge expires Friday", "policy W10",
            ]
            print("Pending:", saved.next)

        with SqliteSaver.from_conn_string(database) as saver:
            graph = build(saver, audit, review_available=True)
            result = graph.invoke(None, config, durability="sync")
            assert not graph.get_state(config).next
            assert result["review"] == "visit-17: badge expires Friday, policy W10"
            assert sorted(audit) == [("badge", "visit-17"), ("policy", "visit-17")]
            print(result["review"])


if __name__ == "__main__":
    main()
```

The run reported the planned renderer failure, found `assemble` pending, and assembled the review after reopening the database. The audit list shows one run of each reader. This exercises the step boundary with the real LangGraph and SQLite saver in one process. Evaluate crash handling, concurrency, and delivery of external effects separately. If a node sends a request to a remote write service and the service accepts before the node's success is persisted, Guide needs a stable effect identity and reconciliation as described in [5.4.4](QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md#topic-5-4-4).

## 8.3.5.3 Try it after the policy expires

Guide pauses overnight after loading `W10`. The next morning the policy catalogue says `W11` governs the visit. Is resuming the saved rendering step enough to prepare a current review?

**Worked answer.** The checkpoint can explain how the run reached its current state. Revalidate time-sensitive evidence before labeling the review current or acting on it. Refresh invalidated dependencies or stop for a new review if the underlying proposal changes. Also retain workflow and schema versions for long-lived checkpoints and decide how to handle incompatible updates. A continuation mechanism makes it possible to pause deliberately for a human decision as well as to recover from a failure.

## Sources

- Explains graph state, edges, supersteps, and reducers. [LangGraph, Graph API overview](https://docs.langchain.com/oss/python/langgraph/graph-api)
- Describes thread state, checkpoints, and persistence boundaries. [LangGraph, Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- Identifies the SQLite saver used by the lab. [langgraph-checkpoint-sqlite 3.2.0](https://pypi.org/project/langgraph-checkpoint-sqlite/3.2.0/)
- Describes persistence before side effects and resumption at execution boundaries. [LangGraph, Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance)

Verified on: 2026-12-28
