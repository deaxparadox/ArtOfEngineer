"""Run a local, instrumented LangGraph workflow over synthetic policies."""
from dataclasses import dataclass
from io import StringIO
import json
import re
from typing import NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON


QUESTION = "How long is my contractor badge valid, and who approves Saturday entry?"


@dataclass(frozen=True)
class Passage:
    role: str
    field: str
    text: str


POLICY = {
    "C42": Passage(
        "contractor", "validity", "A contractor badge is valid for seven days after issuance."
    ),
    "W9": Passage("all", "approver", "The shift supervisor approves Saturday entry."),
    "E42": Passage("employee", "validity", "A temporary employee badge lasts thirty days."),
}


@dataclass(frozen=True)
class Claim:
    field: str
    source: str
    text: str


class PolicyState(TypedDict):
    question: str
    allowed_ids: frozenset[str]
    role: str
    candidate_ids: NotRequired[tuple[str, ...]]
    context_ids: NotRequired[tuple[str, ...]]
    claims: NotRequired[tuple[Claim, ...]]


def terms(text):
    return set(re.findall(r"[a-z]+", text.lower()))


def render_answer(context_ids, role):
    return tuple(
        Claim(POLICY[key].field, key, POLICY[key].text)
        for key in context_ids if POLICY[key].role in (role, "all")
    )


def build_graph(tracer, context_limit, renderer):
    def retrieve(state):
        with tracer.start_as_current_span("guide.retrieve") as span:
            query_terms = terms(state["question"])
            eligible = [key for key in POLICY if key in state["allowed_ids"]]
            ranked = sorted(
                eligible, key=lambda key: len(query_terms & terms(POLICY[key].text)),
                reverse=True,
            )
            candidates = tuple(ranked)
            span.set_attribute("guide.candidate_ids", candidates)
            return {"candidate_ids": candidates}

    def select_context(state):
        with tracer.start_as_current_span("guide.select_context") as span:
            context = state["candidate_ids"][:context_limit]
            span.set_attribute("guide.context_ids", context)
            return {"context_ids": context}

    def answer(state):
        with tracer.start_as_current_span("guide.render_answer") as span:
            claims = renderer(state["context_ids"], state["role"])
            span.set_attribute("guide.claim_fields", tuple(claim.field for claim in claims))
            return {"claims": claims}

    graph = StateGraph(PolicyState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("select_context", select_context)
    graph.add_node("answer", answer)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "select_context")
    graph.add_edge("select_context", "answer")
    graph.add_edge("answer", END)
    return graph.compile()


def run_case(*, allowed_ids=None, context_limit=2, renderer=render_answer, log_output=None):
    if context_limit < 1:
        raise ValueError("context_limit must be positive")
    scope = frozenset(POLICY) if allowed_ids is None else frozenset(allowed_ids)
    provider = TracerProvider(sampler=ALWAYS_ON)
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("guide.lab.rag")
    try:
        graph = build_graph(tracer, context_limit, renderer)
        with tracing_context(enabled=False), tracer.start_as_current_span("guide.rag") as span:
            result = graph.invoke({"question": QUESTION, "allowed_ids": scope, "role": "contractor"})
            print(json.dumps({
                "event": "rag.finished",
                "trace_id": f"{span.get_span_context().trace_id:032x}",
                "candidate_ids": result["candidate_ids"],
                "context_ids": result["context_ids"],
                "claims": [{"field": c.field, "source": c.source} for c in result["claims"]],
            }), file=log_output)
        return result, exporter.get_finished_spans()
    finally:
        provider.shutdown()


def main():
    output = StringIO()
    full, spans = run_case(log_output=output)
    assert full["candidate_ids"] == ("C42", "W9", "E42")
    assert full["context_ids"] == ("C42", "W9")
    assert [(c.field, c.source) for c in full["claims"]] == [
        ("validity", "C42"), ("approver", "W9"),
    ]
    root = spans[-1]
    assert root.name == "guide.rag"
    assert {span.name for span in spans[:-1]} == {
        "guide.retrieve", "guide.select_context", "guide.render_answer",
    }
    assert all(span.parent.span_id == root.context.span_id for span in spans[:-1])
    assert json.loads(output.getvalue())["trace_id"] == f"{root.context.trace_id:032x}"

    restricted, _ = run_case(allowed_ids={"C42", "E42"}, log_output=StringIO())
    assert restricted["context_ids"] == ("C42", "E42")
    assert [c.source for c in restricted["claims"]] == ["C42"]
    print(output.getvalue(), end="")
    print("Full and restricted contexts checked with local spans and structured claims.")


if __name__ == "__main__":
    main()
