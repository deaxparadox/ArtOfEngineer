<a id="topic-8-5-3"></a>
# 8.5.3 Verify the memory taxonomy at study time

In a design review, one engineer says Guide needs long-term memory because a thread can last for a month. Another uses the term for a preference that follows a user into a fresh conversation. Both are talking about data retained after the current request, but their proposed tests differ. One would reopen the same review thread. The other would create a new thread and expect only the user's briefing preference to carry over. Calling both features “long-term” leaves an engineer without a way to test either promise.

## 8.5.3.1 Compare the dimensions a source is naming

The **Cognitive Architectures for Language Agents** framework, abbreviated **CoALA**, describes working memory for the current decision cycle and episodic, semantic, and procedural memory as longer-lived categories. Working memory is broader than text already in the model input. A state field or a retrieved fact can be available to the agent while still being selected only for relevant calls. CoALA also includes knowledge in model parameters and explicit code in its procedural category. That is an architectural way to describe behavior. Creating a user preference record or resuming a thread does not update model parameters.

LangChain's documentation emphasizes an independent axis. It calls thread-scoped state **short-term memory** and data recalled across threads from a namespaced store **long-term memory**. Guide can therefore describe the brief preference as long-term by scope and semantic by role. The review protocol is procedural by function and shipped in reviewed code. A checkpoint remains thread-scoped even if the database retains it for months. Disk durability, cross-thread visibility, and the function of the stored information answer different questions.

| Term in a source | What that source groups together | How to recognize it in Guide |
| --- | --- | --- |
| Working memory in CoALA | Active goals, observations, and other variables used in the current decision cycle | The selected visit, unresolved badge fact, and observed tool result |
| Episodic, semantic, procedural in CoALA | Experiences, facts, and procedures | A prior review, a briefing preference, and review code |
| Short-term and long-term in LangChain docs | State scoped to a thread, and stored values available across threads | Resuming the existing review versus reading `brief_style` into a new thread |
| Conversation state in the OpenAI API docs | An API object with an ID that lets an application reuse the same conversation across sessions or jobs | Retained messages and tool items linked to that conversation ID |

A provider-hosted conversation that a user resumes from a second device can still be the same conversation. Check which identifier was reused. It takes another application or provider feature to retrieve a scoped preference into a genuinely new conversation. If an interview question uses terms differently, identify the source and explain the read and write boundaries. That is more precise than insisting that a product feature fit one label.

## 8.5.3.2 Reproduce the scope distinction in the installed version

Verify the taxonomy claims against the actual library using two independent keys. LangGraph 1.3.6 uses a checkpointer to load graph state for `configurable.thread_id` and a store that can read from a namespace and key. In this test the host passes `Caller` as trusted runtime context. The node looks up one preference using the tenant and subject, while the graph loads any previous visit state under the thread ID.

```python
caller = runtime.context
item = runtime.store.get((caller.tenant, caller.subject), "brief_style")
return {"brief_style": item.value["style"] if item else "default"}
```

Guide first records `visit-17` in thread A. The next request in A supplies only a new question. The checkpointer restores the visit and the store supplies `concise`. Thread B for the same caller has a new thread ID, so it reads the same preference without inheriting the visit. A different tenant reusing the same subject string reads a different namespace. That test is about who shares a key space. The application's authorization layer determines case ownership and resolves the permitted thread ID and namespace before invoking the graph.

Run with Python 3.13 and `langgraph==1.3.6`. The chapter 8.3 environment already contains that release. Both providers of state in this lab are in memory, and the graph calls no model. [verify_memory_scope.py](code/8.5.3/verify_memory_scope.py)

```sh
python -m pip install 'langgraph==1.3.6'
python code/8.5.3/verify_memory_scope.py
```

```python file=verify_memory_scope.py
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
```

The run restored `visit-17` and `concise` in the same thread. It returned only `concise` in the new thread for the same caller and used `default` in the other tenant. Replacing both in-memory backends lost the old visit and preference even when the original thread ID was supplied. That confirms the distinction between cross-thread visibility and crash durability. Use [8.3.5](QA-8.3.5-langgraph-state-and-checkpointing.md#topic-8-3-5) for the file-backed checkpoint test and [8.5.2](QA-8.5.2-long-term-memory.md#topic-8-5-2) for reopening a durable cross-thread preference store.

## 8.5.3.3 Keep a verification record that survives a version change

At study time, note the documentation edition or package version and the date you checked it. For each memory feature, write down what identifies its owner, what lifetime its storage has, which turn or worker writes it, and which later request can read or invalidate it. Separate what you ran from what the provider documents. This lesson checked the local LangGraph behavior and compared it with the published descriptions above. The provider conversation feature was checked against its documentation.

For a system that answers real questions, add cases where the relevant fact was stated long ago, changed, or should not be recalled. LongMemEval separates extraction, reasoning across sessions, temporal reasoning, updates, and abstention, meaning withholding an unsupported answer. In Guide, score whether eligible evidence was found and correctly applied, whether stale or withdrawn evidence was excluded, and whether the reply abstained when no fact was available. Recall on an unchanged fact is one measure. Correctly leaving a missing or revoked fact out is another.

## 8.5.3.4 Try it on a newly advertised memory feature

A provider says a conversation can be resumed from another device. Would that prove Guide's “keep my briefs concise” preference survives when a coordinator creates a new review?

**Worked answer.** Resume the existing ID and verify the old conversation. Then create a new ID for the same authorized caller and see whether the preference is supplied there. Repeat with another authorized caller and with a forgotten preference. Record which persistent store, provider setting, or application projection explains each result. Memory is a promise about what can be brought forward, for whom, and under which authority. A test that changes one of those conditions tells you more than the label on the feature.

## Sources

- Sumers et al., revised 2024. Defines working, episodic, semantic, and procedural memory in an agent architecture. [Cognitive Architectures for Language Agents, §4.1](https://arxiv.org/html/2309.02427v3#S4.SS1)
- Explains thread-scoped state and namespaced stores. [LangChain, Memory overview](https://docs.langchain.com/oss/python/concepts/memory)
- Documents reuse of a provider conversation object and its stored items. [OpenAI, Conversation state](https://developers.openai.com/api/docs/guides/conversation-state#using-the-conversations-api)
- Wu et al., revised 2025. Defines five long-term memory evaluation abilities, including updates and abstention. [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813)

Verified on: 2026-12-28
