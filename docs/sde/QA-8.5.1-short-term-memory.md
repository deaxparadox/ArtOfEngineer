<a id="topic-8-5-1"></a>
# 8.5.1 Short-term memory: types and uses

An Acme coordinator selects Site A's `visit-17`, asks Guide to check who approves Saturday access, and then spends twenty turns clarifying the paperwork. The next question is “Has that been approved?” The most recent replies are about the paperwork, but “that” still refers to the visit. Guide also needs to know whether the review is waiting or completed. Keeping every message works for the first few turns. As the conversation grows, old material competes with the current question and the evidence needed to answer it.

## 8.5.1.1 Keep continuity in the application

**Short-term memory** in this section means information available within the active conversation or run. A **thread** is a host-defined identifier that groups the turns and progress that belong to one conversation. It can persist across a disconnected tab or worker restart. Short-term here describes the scope of reuse, so writing a thread to disk can improve recovery while still limiting it to that thread.

Guide has three useful forms of thread memory. Recent messages preserve the exact words and sequence needed to resolve a follow-up. **Working state** holds information that steps consult or update directly, such as the verified visit reference, pending action, and IDs of matched source revisions. A **rolling summary** compresses earlier conversation into a short recap for later turns. It can retain why the coordinator switched from policy lookup to review even if individual messages have been trimmed. An inaccurate recap that says “approved” must not outrank a pending status from the review service. Guide keeps that status as an application field backed by the workflow's source of truth. [8.3.5](QA-8.3.5-langgraph-state-and-checkpointing.md#topic-8-3-5) shows how to retain such fields across a restart.

| Form | What Guide keeps | What changes as the thread grows |
| --- | --- | --- |
| Recent messages and tool exchanges | Exact recent questions, replies, and relevant tool results | Older units can be omitted from the next request |
| Working state | Visit ID, current phase, and pointers to evidence | Validated changes update specific fields |
| Rolling summary | The gist of an earlier range of turns | A new recap can replace that range after verification |

The **context window** is the capacity for the tokens the model can process in a request, as in [8.1.2](QA-8.1.2-context-window.md#topic-8-1-2). It is separate from the amount of thread history the application retains. Guide forms a projection, a selected view of thread data, for each model call. A checkpoint can preserve much more than the projection, and a provider can manage conversation state on the host's behalf. Guide still chooses which facts require an authoritative refresh and how to handle scope and deletion.

## 8.5.1.2 Fit a projection around the current task

First reserve room for instructions, the current question, essential state, and the expected response. Then take a contiguous suffix of history. A tool call and its matching result are one unit here. Sending half that exchange can lose what the result refers to, and some APIs require that the tool-call and result structure be preserved. Older relevant evidence can be fetched separately by its stable reference, with the checks from [8.2.7](QA-8.2.7-query-rewriting.md#topic-8-2-7). For an earlier range, use a recap only if its coverage is known and it fits. Keeping a coverage marker prevents one recap from repeating turns that are already present or silently standing in for an unrepresented gap.

```text
Retained thread -> essential state + recent exchanges
                               -> optional earlier recap
                               -> selected model context
Review service -> confirmed current status
```

Here the fixture reserves 25 illustrative units. A window of 47 leaves 22 for history. The newest exchange costs 15, which leaves seven. The preceding exchange costs 12, so selection stops there. The six-unit recap covers the first two exchanges exactly and fits in those seven. A window of 44 retains the latest exchange and has only four units left. The visit ID and pending phase stay present in both cases because they are carried separately in the reservation. At a window of 55 the second exchange fits, so the first is the only omitted one and the recap through exchange two would overlap. This projection skips that recap.

```python
recent = tuple(reversed(selected))
omitted = state.exchanges[:len(state.exchanges) - len(recent)]
recap = state.recap
if omitted and recap.through_exchange == omitted[-1].number and recap.units <= available:
    return Context(state.visit, state.phase, recap.text, recent)
```

Run `python code/8.5.1/thread_context.py` with Python 3.13. The supplied costs represent illustrative space, and the recap is prepared text. The lab exercises selection without a tokenizer or model. A deployed packer should measure the actual rendered input and maintain the required tool message structure for its provider. [thread_context.py](code/8.5.1/thread_context.py)

```python file=thread_context.py
"""Project a thread into an illustrative context budget."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Exchange:
    number: int
    messages: tuple[str, ...]
    units: int


@dataclass(frozen=True)
class Recap:
    through_exchange: int
    text: str
    units: int


@dataclass(frozen=True)
class ThreadState:
    visit: str
    phase: str
    exchanges: tuple[Exchange, ...]
    recap: Recap


@dataclass(frozen=True)
class Context:
    visit: str
    phase: str
    recap: str | None
    recent: tuple[Exchange, ...]


def build_context(state, window, reserved):
    if reserved < 0 or reserved > window:
        raise ValueError("invalid context reservation")

    available = window - reserved
    selected = []
    for exchange in reversed(state.exchanges):
        if exchange.units > available:
            if not selected:
                raise ValueError("latest exchange does not fit")
            break
        selected.append(exchange)
        available -= exchange.units

    recent = tuple(reversed(selected))
    omitted = state.exchanges[:len(state.exchanges) - len(recent)]
    recap = state.recap
    if omitted and recap.through_exchange == omitted[-1].number and recap.units <= available:
        return Context(state.visit, state.phase, recap.text, recent)
    return Context(state.visit, state.phase, None, recent)


def main():
    state = ThreadState(
        visit="visit-17",
        phase="awaiting_review",
        exchanges=(
            Exchange(1, ("Selected Site A visit for Saturday.",), 23),
            Exchange(2, ("Check the approval requirements before review.",), 12),
            Exchange(3, ("Call: read_weekend_policy", "Result: W10"), 15),
        ),
        recap=Recap(2, "Site A weekend review requested.", 6),
    )

    for window, expected_ids, has_recap in (
        (80, (1, 2, 3), False),
        (47, (3,), True),
        (44, (3,), False),
        (55, (2, 3), False),
    ):
        context = build_context(state, window, reserved=25)
        ids = tuple(exchange.number for exchange in context.recent)
        assert ids == expected_ids and (context.recap is not None) == has_recap
        assert (context.visit, context.phase) == ("visit-17", "awaiting_review")
        assert context.recent[-1].messages == ("Call: read_weekend_policy", "Result: W10")
        print(window, ids, "recap" if has_recap else "no recap", context.phase)

    try:
        build_context(state, 39, reserved=25)
    except ValueError as error:
        assert str(error) == "latest exchange does not fit"
        print(error)
    else:
        raise AssertionError("the latest exchange exceeds the budget")


if __name__ == "__main__":
    main()
```

The four runs preserved the visit and pending state while varying whether earlier history or its recap fit. A window of 39 refused the projection because even the latest exchange could not fit after reserving 25 units. In production, a scoped re-read or a smaller valid representation might make the task fit. Dropping a pending action or unpairing a tool result would change what the next step can safely infer. When removing retained data, identify earlier checkpoints and summaries as well as the next prompt.

## 8.5.1.3 Try it after reopening the browser

The same authorized coordinator reopens the thread. The old recap says the draft was being prepared. The draft service now records `D-41` as waiting for review. What belongs in the reply?

**Worked answer.** Resume the thread to recover the visit reference, then use the scoped draft lookup to report the recorded status. Keep the recap as background about how the discussion began, and update the working state with the confirmed phase. In a new conversation Guide can offer the same result when the caller supplies an authorized draft reference. Preferences intended to apply in any conversation require a different lifetime and write policy.

## Sources

- Documents thread-scoped state and trimming, removing, and summarizing messages. [LangChain, Short-term memory](https://docs.langchain.com/oss/python/langchain/short-term-memory)
- Describes passing history directly and managing conversation state through a provider object. [OpenAI, Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)
- Sumers et al., revised 2024. Describes working memory and forming model input from selected state. [Cognitive Architectures for Language Agents, §4.1](https://arxiv.org/html/2309.02427v3#S4.SS1)

Verified on: 2026-12-28
