"""Verify thread state and cross-thread lookup in LangGraph."""

from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore


@dataclass(frozen=True)
class Caller:
    tenant: str
    subject: str


class State(TypedDict, total=False):
    visit: str
    request: str
    brief_style: str


def view(state: State, runtime: Runtime[Caller]) -> State:
    caller = runtime.context
    item = runtime.store.get((caller.tenant, caller.subject), "brief_style")
    return {"brief_style": item.value["style"] if item else "default"}


def build(store):
    graph = StateGraph(State, context_schema=Caller)
    graph.add_node("view", view)
    graph.add_edge(START, "view")
    graph.add_edge("view", END)
    return graph.compile(checkpointer=InMemorySaver(), store=store)


def config(thread):
    return {"configurable": {"thread_id": thread}}


def main():
    caller = Caller("acme", "coordinator-17")
    other = Caller("other", caller.subject)
    store = InMemoryStore()
    store.put((caller.tenant, caller.subject), "brief_style", {"style": "concise"})
    graph = build(store)

    initial = config("acme-coordinator17-A")
    graph.invoke({"visit": "visit-17"}, initial, context=caller)
    same = graph.invoke({"request": "status"}, initial, context=caller)
    assert same["visit"] == "visit-17" and same["brief_style"] == "concise"

    fresh = graph.invoke(
        {"request": "start a review"}, config("acme-coordinator17-B"), context=caller,
    )
    assert "visit" not in fresh and fresh["brief_style"] == "concise"

    other_tenant = graph.invoke(
        {"request": "start a review"}, config("other-coordinator17-C"), context=other,
    )
    assert "visit" not in other_tenant and other_tenant["brief_style"] == "default"

    replacement = build(InMemoryStore())
    empty = replacement.invoke({"request": "status"}, initial, context=caller)
    assert "visit" not in empty and empty["brief_style"] == "default"

    for label, result in (
        ("same thread", same), ("new thread", fresh),
        ("other tenant", other_tenant), ("replacement", empty),
    ):
        print(label, result.get("visit"), result["brief_style"])


if __name__ == "__main__":
    main()
