<a id="topic-8-4-3"></a>
# 8.4.3 How an agent picks a tool from descriptions in context

Guide sees two similar requests. “Who approves Saturday access at Site A?” needs the applicable policy. “Will my badge still work Saturday?” needs the selected visit's actual badge record. Showing the model two tools described as “check access” gives it little basis to choose. Both could have perfectly valid inputs and still answer the wrong question.

## 8.4.3.1 Give the model a choice it can actually distinguish

A **tool definition** tells the model what an operation does and what arguments it accepts. After MCP discovery, the host chooses which definitions to present and maps them to the model provider's function format. A provider may render these definitions into context differently from ordinary messages. The relevant point is that the model receives information about the available choices alongside the user's request and the context the host supplies. It produces a structured call proposal, an answer, or a request for clarification, depending on the provider and application settings. The MCP server never has to choose which of its operations the model should propose.

For Guide, `read_weekend_policy` can say it returns the current approver and effective revision for a known site. `read_badge_record` can say it returns expiry for a selected visit. This description gives the model a way to relate the noun in the question to the authority it needs. Name the required input in the schema, constrain it as appropriate, and provide trusted context about the selected visit. If the visit is missing, the host can clarify instead of accepting a model-invented reference. If a coordinator only wants a supplied policy excerpt rewritten, search may add no value, as in [8.2.10](QA-8.2.10-when-not-to-use-rag.md#topic-8-2-10).

```text
Discovered definitions -> approve and adapt -> model
Request + trusted case context --------------> model
Model proposal -> resolve alias -> validate -> dispatch
```

The host can filter tools before inference, so the answer-only workflow never advertises a draft action. Some APIs also allow tool calls to be disabled or a known tool to be forced for a single request. For a UI action that already knows the record and operation, dispatching directly may be simpler. For ambiguous requests, distinguishing among a few narrow definitions is easier to evaluate than choosing among many near-duplicates. Measure this on realistic prompts. Tool schemas help with the shape of a proposal. They cannot decide that the selected operation, target, or permission is correct.

## 8.4.3.2 Score the decision before scoring the final answer

Start with a small labeled set. The approver question should propose `read_weekend_policy` for Site A. The badge question should propose `read_badge_record` for `visit-17`. Rewriting the supplied excerpt should use no tool. Compare the expected call with the actual proposal and distinguish two possible mistakes. Calling the policy tool for the expiry question looks plausible but fails tool selection. Calling the badge tool with `visit-18` selects the correct operation but the wrong target.

```python
if proposed.name != case.expected.name:
    return "wrong_tool"
if proposed.arguments != case.expected.arguments:
    return "wrong_arguments"
```

This fragment runs after checking that the proposed tool was actually available and that the case expects a call. The fixture uses a canonical set of exact identifiers and arguments. A larger evaluation can normalize equivalent inputs and accept several useful tool sequences for a task. An unavailable tool is a separate outcome because it points to a mismatch between the model proposal and the host's exposed catalogue. The host must reject that proposal before dispatch.

Run `python code/8.4.3/score_tool_choices.py` with Python 3.13. The script checks prepared examples of model proposals, including a missing call and a correct no-call case. It performs no inference or tool invocation. [score_tool_choices.py](code/8.4.3/score_tool_choices.py)

```python file=score_tool_choices.py
"""Score prepared tool proposals without running any tools."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Proposal:
    name: str
    arguments: dict[str, str]


@dataclass(frozen=True)
class Case:
    label: str
    expected: Proposal | None


def evaluate(case, proposed, available):
    if proposed is None:
        return "correct" if case.expected is None else "missing_call"
    if proposed.name not in available:
        return "unavailable_tool"
    if case.expected is None:
        return "unnecessary_call"
    if proposed.name != case.expected.name:
        return "wrong_tool"
    if proposed.arguments != case.expected.arguments:
        return "wrong_arguments"
    return "correct"


def main():
    available = {"read_weekend_policy", "read_badge_record"}
    policy = Proposal("read_weekend_policy", {"site": "site-a"})
    badge = Proposal("read_badge_record", {"visit": "visit-17"})
    cases = (
        (Case("approver", policy), policy, "correct"),
        (Case("expiry", badge), policy, "wrong_tool"),
        (
            Case("expiry", badge),
            Proposal("read_badge_record", {"visit": "visit-18"}),
            "wrong_arguments",
        ),
        (Case("expiry", badge), None, "missing_call"),
        (Case("rewrite selected excerpt", None), policy, "unnecessary_call"),
        (Case("rewrite selected excerpt", None), None, "correct"),
        (Case("approver", policy), Proposal("prepare_review_draft", {}), "unavailable_tool"),
    )
    for case, proposal, expected in cases:
        result = evaluate(case, proposal, available)
        assert result == expected
        print(f"{case.label}: {result}")


if __name__ == "__main__":
    main()
```

The run separated correct choices, wrong operations, wrong arguments, missing calls, and unnecessary calls. Use that distinction when testing descriptions against a live model. Hold model version, request, schema, available tools, and existing context fixed while changing the descriptions. Replay adjudicated cases against both versions and record exact tool and argument outcomes before looking at answer quality. Include cases with similar tools, no suitable tool, and no tool needed. Then confirm that the host's validator would allow only the authorized calls. A correct proposal from an evaluation says nothing about whether a caller has the grant to execute it.

## 8.4.3.3 Try it when both tools answer part of the question

“Who signs off Saturday, and does my current badge cover it?” The model proposes only a policy read. When should Guide treat the choice as correct, and when is the task incomplete?

**Worked answer.** The policy choice can be a correct first step. Full completion needs the badge record too, or a clear statement that it remains unknown. Label the evaluation at both levels. Judge whether the next action is appropriate given the observed evidence, and judge whether the run eventually covers every required fact. The next lesson asks what happens if the external descriptions that guide these choices change unexpectedly.

## Sources

- Defines the names, descriptions, and schemas returned by tool discovery. [MCP Tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Documents function definitions, structured call proposals, and provider options for controlling tool choice. [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- Describes designing descriptions around tasks and evaluating choices against representative work. [Anthropic, Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents)

Verified on: 2026-12-28
