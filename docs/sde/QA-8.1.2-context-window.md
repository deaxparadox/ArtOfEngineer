<a id="topic-8-1-2"></a>
# 8.1.2 Context window

Guide can answer the contractor's Saturday question at the start of a conversation. Several rounds later, with the same question and policy, its answer stops after the badge duration or loses the Saturday approver. At that point the request contains the current question, earlier messages, two passages, instructions, and tool descriptions. Guide needs to decide which of those items the model should see together.

## 8.1.2.1 Account for everything competing for space

The **context window** is the supported token capacity of a model's working sequence. For the decoder-style generation call in this lesson, the sequence starts with rendered input and grows as the model generates tokens. The exact limits depend on the model and API. A model can advertise a separate **maximum output** as well as a total window, and some endpoints impose their own input rules. A planned output must satisfy the output limit and the combined sequence budget. On a model that generates internal reasoning tokens, the documented generation budget may include both reasoning and visible text. Reserve enough for the intended behavior and measure actual usage.

Use the counting approach from [8.1.1](QA-8.1.1-tokens.md#topic-8-1-1). A user sees their current question in the chat box. Guide's model request also includes app instructions, current role and date, covered messages, evidence, and tool definitions or results. A provider can accept a conversation ID and assemble earlier turns on the server. Check what that path puts in the effective input. Storing a transcript and providing selected history to a model are two separate operations. A chat application can keep months of history and send a small, deliberately selected portion to answer the immediate question.

When a response is cut short, find where the loss occurred. A rejected request never began generation. A request that completes its transport may have stopped generating at the configured output limit. A truncation policy can also discard earlier items so the request fits. Inspect the endpoint's status and truncation settings and record the final source IDs and request sizes. [6.3.27](QA-6.3.27-context-window-overflow.md#topic-6-3-27) walks through that diagnosis during an incident.

## 8.1.2.2 Make room for the evidence the reply requires

In a compact hypothetical window of 512 tokens, Guide plans 120 for generation and sets aside 12 as a counting margin. Its fixed input of 250 tokens already covers current instructions, tool definitions, the question, and the site and date. That leaves `512 - 120 - 12 - 250 = 130` tokens for evidence and selected history. `C42` uses 40 and `W9` uses 70, leaving 20. A 70-token repeated tool result cannot fit, and a 12-token verified state summary can fit, leaving eight.

```text
512 token window
  250 fixed instructions, tools, question and scope
  110 required policy evidence (C42 and W9)
   12 verified state summary
  120 planned generation
   12 count margin
    8 spare
```

If Guide packed older messages first, the repeated result could use space needed for `W9`. The resulting answer may sound complete while resting on a weaker source. Mark evidence required for the requested handling before attempting to pack optional blocks. In this example absence of `W9` changes the task that can honestly be completed. If it cannot be included, try a narrower authorized excerpt, break the task into bounded stages, or return a supported partial answer where the policy allows. If the caller cannot read `W9` at all, omit it before planning. A larger context gives no additional permission.

The window is a capacity limit. Evidence use also depends on how the model reads the assembled input. In *Lost in the Middle*, Liu and colleagues observed that studied models' results could depend on where relevant information appeared in long inputs. Guide can test the exact request with `W9` in different positions and measure whether the answer still uses it. More context is useful if it brings applicable evidence, and distracting when it mainly repeats irrelevant material. Evidence selection and placement remain decisions even when a provider offers a very large window.

## 8.1.2.3 Run the planner against known block sizes

The planner starts with already-counted blocks. `required` contains authorized evidence needed for the full task, and `optional` is ordered by the caller's priorities. The first subtraction accounts for all planned work before optional additions. At 20 tokens remaining, the 70-token result fails the loop condition and leaves the balance untouched. The summary then fits, spends 12, and is selected. If the mandatory plan already exceeds the window, the function reports it before that loop.

```python
remaining = budget.window - budget.output_reserve - budget.margin - fixed_input
remaining -= sum(block.tokens for block in required)
```

Run `python code/8.1.2/context_budget.py` with Python 3.13. The fixture assumes nonnegative block counts, with framing overhead accounted for by its counted blocks and margin. The code plans by addition. Token boundaries can change when pieces are joined, so remeasure the actual serialized request and set its generation cap in line with the reserve. `replace` creates a copy of the original settings with one field edited. The two variants show a proposed output above the supported cap and a smaller window that cannot carry even the fixed input and both required excerpts. [context_budget.py](code/8.1.2/context_budget.py)

```python file=context_budget.py
"""Plan Guide's input using synthetic, already-counted context blocks."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Budget:
    window: int
    max_output: int
    output_reserve: int
    margin: int


@dataclass(frozen=True)
class Block:
    name: str
    tokens: int


def plan(budget, fixed_input, required, optional):
    if not 0 < budget.output_reserve <= budget.max_output:
        raise ValueError("output reserve exceeds the supported cap or is empty")
    remaining = budget.window - budget.output_reserve - budget.margin - fixed_input
    remaining -= sum(block.tokens for block in required)
    if remaining < 0:
        raise ValueError("fixed input and required evidence do not fit")

    selected = [block.name for block in required]
    for block in optional:
        if block.tokens <= remaining:
            selected.append(block.name)
            remaining -= block.tokens

    input_tokens = budget.window - budget.output_reserve - budget.margin - remaining
    return tuple(selected), input_tokens, remaining


def main():
    budget = Budget(window=512, max_output=160, output_reserve=120, margin=12)
    required = (Block("C42", 40), Block("W9", 70))
    optional = (Block("repeated tool result", 70), Block("verified state summary", 12))
    selected, input_tokens, remaining = plan(budget, 250, required, optional)
    assert selected == ("C42", "W9", "verified state summary")
    assert input_tokens == 372 and remaining == 8
    print(f"Selected {selected}: input={input_tokens}, spare={remaining}")

    for changed_budget, expected in (
        (replace(budget, output_reserve=180), "supported cap"),
        (replace(budget, window=490), "required evidence"),
    ):
        try:
            plan(changed_budget, 250, required, optional)
        except ValueError as error:
            assert expected in str(error)
        else:
            raise AssertionError("accepted a plan beyond its budget")


if __name__ == "__main__":
    main()
```

The run selected both excerpts and the short summary with 372 input tokens in the fixture and eight spare. The check for the 490-token window failed before optional selection. That window leaves 108 tokens for evidence, two short of the pair. These are simulated counts chosen to expose the decision. They do not measure a provider's overhead or ability to use the selected evidence.

## 8.1.2.4 Try it when the input fits and the answer still stops

The request contains both policy excerpts and the provider starts generating. It reaches its output limit before finishing the answer. Would moving to a larger context deployment fix the symptom if the same output budget still applies?

**Worked answer.** The generation allowance already stopped this run. A larger total window with the same binding cap leaves the same generation allowance. Check whether the task can use a shorter output and how the deployed model counts reasoning, then raise the cap within the supported limits if needed. Once the prompt and generation budget are decided, Guide still needs to choose how plausible next tokens become an answer.

## Sources

- [Conversation state, managing the context window](https://developers.openai.com/api/docs/guides/conversation-state#managing-the-context-window). Defines the context window and describes limits as conversations grow.
- [Counting tokens](https://developers.openai.com/api/docs/guides/token-counting). Distinguishes rendered input count, planned output, and the model's output limit.
- [Reasoning models](https://developers.openai.com/api/docs/guides/reasoning). Documents how reasoning and visible output can share an output budget in the Responses API.
- [Lost in the Middle: How Language Models Use Long Contexts](https://aclanthology.org/2024.tacl-1.9/). Liu et al., 2024. Reports position-sensitive performance on studied long-context tasks.

Verified on: 2026-12-28
