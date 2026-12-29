<a id="topic-8-3-6"></a>
# 8.3.6 LangGraph human-in-the-loop and streaming

Guide has assembled the proposed review for visit `visit-17` under revision `W10`. An Acme reviewer needs an hour to decide. The browser tab may close in the meantime, and the policy might change. Guide needs to pause the graph, let the reviewer see exactly what is pending, and pick up the run once the application has retained a decision.

## 8.3.6.1 Pause on a specific proposal

**Human-in-the-loop** means the system waits for an authorized person's input before a defined transition. The pause belongs at the decision boundary. In LangGraph, `interrupt(payload)` supplies a serializable value for the review UI and suspends progress with a checkpointer. The payload here includes the proposal ID, visit, and policy revision under review. The application is responsible for checking who can view the proposal and accept it, and for retaining the actual decision. A production approval should bind to the exact action and arguments, including the target, proposal version, and allowed decision. A later change can require a new review, as shown in [5.5.19](QA-5.5.19-agent-workflow-engine.md#topic-5-5-19).

The verified record ID becomes the argument to `Command(resume=...)` on the same thread. The value is returned by `interrupt` when the node runs again. The node restarts from the beginning. Here the calculation before `interrupt` just reads retained state. If that part sent a notification or inserted a draft, a resume could repeat the effect. Place those operations in appropriate steps with stable identities, and validate that the current authorization and policy still match before proceeding.

```python
target = {key: state[key] for key in ("proposal", "visit", "revision")}
decision_id = interrupt(target)
```

In the fixture the application-owned `decisions` dictionary represents records already written through an authorized review path. The resumed node uses the ID to compare the recorded target with the paused target, then compares the paused policy revision with the current one. For `dec-1`, the paused target and decision agree on `W10`. The live policy is now `W11`, so Guide records `review_stale`. The actor-facing review screen should allow a renewed decision on the updated proposal. In production the application must also bind the evidence to the authenticated reviewer and consume the decision or deduplicate replay under its durable action contract. This fixture models the decision check and never dispatches a visit action.

## 8.3.6.2 Stream the state the user needs to see

Streaming sends event chunks while execution progresses. LangGraph's `custom` mode lets a node emit application-defined events, `updates` reports step updates and interruptions, and `messages` is useful for model token chunks. The web layer can project those data into a small public status vocabulary. Guide shows `preparing_review` from a custom event and `awaiting_review` when the updates stream contains an interrupt. Raw state, internal prompts, tool payloads, and reviewer identities belong behind their application access controls.

```text
prepare -> stream progress -> durable pause
   reviewer decision -> resume -> verify -> saved status
```

The progress stream represents what a client observed. A browser can disconnect after the graph has advanced. On reconnect, request the authorized case's retained status and optionally replay public events by ID. Guide can render an interrupted or reviewed state without repeating the decision. A streaming acknowledgment and a durable business result are different boundaries. [6.10.2](QA-6.10.2-partial-stream-failure.md#topic-6-10-2) follows a lost completion event after a write.

Run the lab with Python 3.13 and `langgraph==1.3.6`, using the setup in [8.3.5](QA-8.3.5-langgraph-state-and-checkpointing.md#topic-8-3-5). It uses the real graph API, v2 stream format, and an in-process saver. Application decisions and policy changes are simulated in dictionaries. [review_interrupt.py](code/8.3.6/review_interrupt.py)

```python file=review_interrupt.py
"""Pause and resume a local review with verified decision records."""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ReviewState(TypedDict, total=False):
    proposal: str
    visit: str
    revision: str
    status: str


def build(decisions, current):
    def prepare(state):
        get_stream_writer()({"phase": "preparing_review"})
        return {"revision": current[state["visit"]]}

    def review(state):
        target = {key: state[key] for key in ("proposal", "visit", "revision")}
        decision_id = interrupt(target)
        decision = decisions.get(decision_id) if isinstance(decision_id, str) else None
        if decision is None or decision["target"] != target:
            return {"status": "decision_unverified"}
        if current[state["visit"]] != state["revision"]:
            return {"status": "review_stale"}
        return {"status": "reviewed" if decision["approved"] else "declined"}

    graph = StateGraph(ReviewState)
    graph.add_node("prepare", prepare)
    graph.add_node("review", review)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "review")
    graph.add_edge("review", END)
    return graph.compile(checkpointer=InMemorySaver())


def progress(graph, value, config):
    events = []
    for part in graph.stream(
        value, config, stream_mode=["custom", "updates"], version="v2",
    ):
        data = part["data"]
        if part["type"] == "custom":
            events.append(data["phase"])
        elif data.get("__interrupt__"):
            events.append("awaiting_review")
    return events


def main():
    decisions = {
        "dec-1": {
            "target": {"proposal": "P-1", "visit": "visit-17", "revision": "W10"},
            "approved": True,
        },
        "dec-2": {
            "target": {"proposal": "P-2", "visit": "visit-17", "revision": "W11"},
            "approved": True,
        },
    }
    current = {"visit-17": "W10"}
    graph = build(decisions, current)
    for thread_id, proposal, reply, expected in (
        ("drift", "P-1", "dec-1", "review_stale"),
        ("verified", "P-2", "dec-2", "reviewed"),
        ("other_proposal", "P-3", "dec-2", "decision_unverified"),
        ("unverified", "P-4", True, "decision_unverified"),
    ):
        config = {"configurable": {"thread_id": f"acme-{thread_id}"}}
        events = progress(graph, {"proposal": proposal, "visit": "visit-17"}, config)
        assert events == ["preparing_review", "awaiting_review"]
        assert graph.get_state(config).next == ("review",)
        current["visit-17"] = "W11"
        progress(graph, Command(resume=reply), config)
        saved = graph.get_state(config)
        assert saved.values["status"] == expected and not saved.next
        print(f"{thread_id}: {', '.join(events)} -> {expected}")


if __name__ == "__main__":
    main()
```

The run emitted preparing and awaiting events for each thread. It rejected the stale `W10` decision and accepted the matching `W11` decision. It also rejected that same valid decision for a different proposal and reported a bare boolean as unverified. The in-memory saver demonstrates continuation within one process. Use a persistent checkpointer such as the one in 8.3.5 and test restart and reconnect for a production wait.

## 8.3.6.3 Try it after a client reconnects

The UI displayed “awaiting review.” It lost the connection immediately after the reviewer clicked accept. How should the browser recover?

**Worked answer.** Load the authorized review card and the decision record under the existing proposal identity. If the graph finished, render its saved result. If it still waits, use the same verified decision reference through a deduplicated resume endpoint. A client retry does not grant a second independent decision. Once the review is resolved, the tool it may authorize needs an equally precise contract.

## Sources

- Describes `interrupt`, same-thread `Command(resume=...)`, and node restart on resume. [LangGraph, Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- Documents stream modes and the v2 event envelope. [LangGraph, Streaming](https://docs.langchain.com/oss/python/langgraph/streaming)
- Explains state retention and the distinction between in-process and durable persistence. [LangGraph, Persistence](https://docs.langchain.com/oss/python/langgraph/persistence)

Verified on: 2026-12-28
