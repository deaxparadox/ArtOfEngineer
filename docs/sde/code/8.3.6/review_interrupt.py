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
