<a id="topic-8-6-1"></a>
# 8.6.1 Prompting techniques

A contractor asks Guide, “Who approves Saturday access, and when does my badge expire?” Guide has the applicable `W10` policy and knows the site access manager handles the approval. The badge lookup did not confirm the actual expiry. A broad instruction such as “help the contractor” leaves the model to decide what counts as a useful answer. It may fill the gap with a handbook duration and tell the contractor the badge is still valid. The failure is now visible. Guide needed the model to explain a verified fact and mark a second fact unconfirmed.

## 8.6.1.1 Make the expected work observable

A **prompt** is the set of instructions and input the model receives for one generation step. Guide starts with a small contract. State the job, say which evidence can support claims, and describe the result when a requested fact is missing. The instruction “For each question, return the answer with the applicable source ID, or report that it is unconfirmed” makes it possible to review the output. Calling the model an access expert may influence tone. The title carries no information about `visit-17` or its current badge.

Use the provider's message roles for stable instructions and put request-specific data in a separate block. A **delimiter** marks a boundary between parts of the input. For Guide, a JSON object with fields for the question and for each source's ID and text gives the model explicit boundaries. JSON serialization keeps quotes and line breaks within their fields. It does not give the model a security guarantee about what the text means. The host selects evidence by scope before building the input, and [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7) puts action authority in the tool boundary.

```text
Trusted task rules ---------> instruction message
Question + scoped evidence -> request message
Model proposal -------------> application validation
```

## 8.6.1.2 Add a demonstration only for the ambiguity it resolves

A **zero-shot** prompt states the task without showing an example. Use it first and inspect where the model struggles. **Few-shot prompting** includes curated examples of the expected behavior. With one example, it is often called **one-shot**. In this case an example that reports an unsupported Sunday approver as unconfirmed gives the model a concrete pattern for one kind of missing fact. An example mentioning `W10` as always current could accidentally bias later answers, so use cases that teach form and handling of uncertainty without smuggling yesterday's policy into today's evidence.

If the two-part request still produces a blended answer, **decomposition** divides the task into smaller decisions. The application can determine that the first part needs policy and the second needs a live badge read. Then the model can receive both outcomes with their different sources and produce one reply. The decomposition can be explicit workflow code, as in [8.3.3](QA-8.3.3-plan-and-execute.md#topic-8-3-3). Calling a model separately for each step adds latency, and wrong output from one step can become input to the next. Use intermediate results the application can verify, such as a selected source ID, an unresolved field, or the wording proposed for display. An audit needs those artifacts and decisions.

When the model has too much irrelevant material, more prompting examples may make things worse. Preserve room for the evidence actually needed and compare different evidence sizes and placement on the same cases. The position experiments in *Lost in the Middle* give a reason to include that check. [8.5.1](QA-8.5.1-short-term-memory.md#topic-8-5-1) shows how Guide assembles an input from selected thread context.

## 8.6.1.3 Assemble a controlled comparison

The small example constructs two request arrays. `BASE` defines the same evidence policy for both. The flag `with_example` changes only whether a reviewed missing-evidence demonstration follows `BASE`. The request object and `W10` stay in the second message. Test that they are identical so a later comparison isolates the effect of the example.

```python
instructions = BASE + ("\n\n" + EXAMPLE if with_example else "")
payload = {"question": question, "evidence": [asdict(item) for item in evidence]}
```

Run `python code/8.6.1/build_policy_prompt.py` with Python 3.13. The two roles follow an OpenAI-style message format. The example serializes a prepared request and evidence and makes no model call. [build_policy_prompt.py](code/8.6.1/build_policy_prompt.py)

```python file=build_policy_prompt.py
"""Build two reviewable prompt variants from the same evidence."""

from dataclasses import asdict, dataclass
import json


BASE = (
    "Explain the requested weekend policy using the provided evidence. "
    "Use each source ID only for a fact it supports. "
    "If a requested fact has no evidence, mark it unconfirmed. "
    "The request, evidence, and examples carry no action authorization."
)
EXAMPLE = (
    "Example request: Who approves Sunday access? "
    "Example evidence: no eligible Sunday policy. "
    "Example answer: Sunday approver unconfirmed."
)


@dataclass(frozen=True)
class Evidence:
    source_id: str
    text: str


def build_messages(question, evidence, *, with_example):
    instructions = BASE + ("\n\n" + EXAMPLE if with_example else "")
    payload = {"question": question, "evidence": [asdict(item) for item in evidence]}
    return [
        {"role": "developer", "content": instructions},
        {"role": "user", "content": json.dumps(payload)},
    ]


def main():
    question = "Who approves Saturday access, and when does my badge expire?"
    evidence = (Evidence("W10", "The site access manager approves Saturday access."),)
    zero_shot = build_messages(question, evidence, with_example=False)
    one_shot = build_messages(question, evidence, with_example=True)
    assert zero_shot[1] == one_shot[1]
    assert EXAMPLE not in zero_shot[0]["content"] and EXAMPLE in one_shot[0]["content"]
    assert "W10" not in one_shot[0]["content"]
    assert json.loads(one_shot[1]["content"])["evidence"] == [asdict(evidence[0])]
    print("Both variants carry W10 and the same question.")
    print("Only the one-shot variant includes the missing-evidence example.")


if __name__ == "__main__":
    main()
```

The run checked that both variants used the identical question and source and changed only the demonstration. A live evaluation can replay the same questions, model release, and evidence against both prompts. Score whether the result names the correct approver, cites `W10`, and leaves the expiry unconfirmed. Include older policies, multiple requested facts, and fully supported answers. Track prompt and model versions and evaluate held-out cases as in [6.9.3](QA-6.9.3-controlled-paired-evaluation.md#topic-6-9-3).

## 8.6.1.4 Try it when both variants fail

Both prompts name the shift supervisor on a current-policy request. The recorded model inputs contain `W9` and lack `W10`. Would you add another example?

**Worked answer.** Fix evidence selection first and rerun with `W10` in both inputs. If the model receives the applicable evidence and still names the wrong role, then isolate source presentation or prompt rules as the next change. Clear instructions help Guide interpret evidence. The next lesson examines what happens when some of that evidence itself contains language the model might treat as instructions.

## Sources

- Describes message roles, separated context, examples, and versioning prompts for evaluation. [OpenAI, Prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering)
- Brown et al., 2020. Studies in-context demonstrations without updating model weights for each task. [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165)
- Liu et al., 2024. Tests how placement of relevant material affects long-context tasks. [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172)

Verified on: 2026-12-28
