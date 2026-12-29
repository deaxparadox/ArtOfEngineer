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
