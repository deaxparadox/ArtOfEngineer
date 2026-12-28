<a id="topic-6-8-2"></a>
# 6.8.2 Instrument one RAG or LangGraph app

Guide tells a contractor who approves Saturday entry and omits how long the badge lasts. The response arrives promptly, so the FastAPI timings from [6.8.1](QA-6.8.1-instrument-a-fastapi-app.md#topic-6-8-1) would look normal. We need evidence from inside the answer workflow. Did Guide lose the badge rule before rendering, or did rendering ignore a rule it received?

## 6.8.2.1 Make every handoff inspectable

**Retrieval-augmented generation**, or RAG, obtains source material and passes selected evidence into the answer step. Build the three-stage workflow with LangGraph. A **node** runs a step, an **edge** represents the route to the next one, and shared **state** carries the data forward. The lab uses a deterministic renderer in the answer node so its behavior is predictable without a model account. LangGraph runs the actual nodes. The same diagnostic boundaries apply when the renderer is a model.

```text
guide.rag
  retrieve       -> authorized candidate IDs
  select_context -> IDs sent to the answer step
  render_answer  -> claim fields and their sources
```

The fixture policy says `C42` covers contractor duration and `W9` covers Saturday approval. `E42` is an employee rule that an authorized contractor can read, but it applies to a different role. In this local script the exercise passes an already trusted set of allowed IDs. A deployed version must establish the request's actual authorization before reading or sending passages. The renderer uses a role check to determine which facts apply. That check answers a separate question from whether someone is permitted to see the document.

## 6.8.2.2 Record the candidates, then the exact context

The retriever ranks eligible records by overlap between the question's words and the record's words. The fixture has three candidates in order, `C42, W9, E42`. A selection limit of two retains `C42, W9`. These are different stage results. Keep both on the trace so a later missing fact can be traced to the point it disappeared. Here is the selection node from the full example.

```python
def select_context(state):
    with tracer.start_as_current_span("guide.select_context") as span:
        context = state["candidate_ids"][:context_limit]
        span.set_attribute("guide.context_ids", context)
        return {"context_ids": context}
```

The slice keeps the first `context_limit` IDs. Returning the update adds the selected context to the graph state and leaves the earlier candidates available for comparison. The answer node receives only the selected IDs and the caller's role. It emits a structured claim for each applicable rule. The outer log records the candidate list, context list, and the IDs behind the claims, but the telemetry does not need the original question or whole passages.

The full fixture renders duration from `C42` and approver from `W9`. In the restricted case, `W9` is absent from the candidate list and therefore from the final context. The employee passage may take the remaining slot, but it supplies no contractor claim. The structured result contains the badge answer only. A deployed partial-answer workflow must also explain the unresolved part to the user when the product contract calls for it. Evaluator criteria for both the fully answerable and restricted case are in [6.4.5](QA-6.4.5-add-a-regression-case.md#topic-6-4-5).

## 6.8.2.3 Run the workflow and compare the evidence

Use Python 3.13 in the environment from [6.8.1](QA-6.8.1-instrument-a-fastapi-app.md#topic-6-8-1). Install the two additional pinned packages and run the example from `docs/sde`.

```bash
/tmp/guide-drills-venv/bin/python -m pip install \
  langgraph==1.3.6 langsmith==0.18.3
/tmp/guide-drills-venv/bin/python code/6.8.2/guide_rag.py
```

The checks compare the stage IDs, the fields the renderer produced, and the parent relationships of three OpenTelemetry spans. The trace ID in the printed structured event matches the outer span. The local runner selects in-memory export and disables LangSmith tracing for the invocation. This demonstrates graph wiring and evidence flow. Search uses a tiny synthetic corpus and logged claims come from the renderer's data structure. A live model's free-form answer would need an independent support and completeness check.

Runnable file [guide_rag.py](code/6.8.2/guide_rag.py).

```python file=guide_rag.py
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
```

## 6.8.2.4 Try it when the trace looks full

Both `C42` and `W9` are present in the authorized final context. The logged claims show only `approver`. Which stage would you test next?

**Worked answer.** Read the answer node's evidence rules and output, holding that exact context fixed. The trace establishes that the validity rule reached the node. Check why its claim was dropped and that the repair preserves the original authorization scope. [6.8.3](QA-6.8.3-break-things-in-the-exercise-environment.md#topic-6-8-3) makes this symptom and three others reproducible.

## Sources

- [LangGraph Graph API Overview](https://docs.langchain.com/oss/python/langgraph/graph-api) explains state updates, nodes, edges, and compilation.
- [LangSmith, Trace Without Setting Environment Variables](https://docs.langchain.com/langsmith/trace-without-env-vars) documents scoped tracing configuration.
- [OpenTelemetry, Python Instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) describes span nesting and attributes.
- [OpenAI, Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy) discusses diagnosing lost evidence separately from incorrect use of supplied context.

Verified on: 2026-12-28
