<a id="topic-8-3-2"></a>
# 8.3.2 ReAct

A coordinator asks Guide what is missing from a Site A weekend review. Guide can read the applicable policy immediately. Whether it needs the contractor’s badge record depends on what that policy requires. Fetching both on every run will answer this example, but it also reads personal data in cases where the policy check alone would suffice. Waiting for the first result gives Guide a decision it could not make from the request alone.

## 8.3.2.1 Let the observation change the next action

**ReAct**, short for reasoning and acting, is a pattern introduced by Yao and colleagues in which a language model interleaves decisions with actions in an environment and observes their results. An **action** is a proposed operation such as reading the authorized Site A policy. An **observation** is the result of executing that operation, including a typed failure if it could not be performed. In an application, the model proposes actions and the runtime collects the observation. It is enough to record the proposal, validated arguments, observation, and selected outcome. Free-form reasoning text is unnecessary for reconstructing these transitions.

```text
Request + observations -> choose the next action
                              |
                     validate and run the read
                              |
                   append the outcome and repeat
```

Guide begins with an empty history and reads the policy. If the returned requirement is “badge proof required,” it reads the existing badge record next. With “review policy only,” it can end the collection phase immediately. A result of “expires Friday” in the first path tells the coordinator they need fresh proof for Saturday. In production, derive that comparison from dates and the badge service's expiry rules. If the read instead times out, Guide has learned that the value is unavailable. A timeout cannot establish the expiry or whether a badge exists.

## 8.3.2.2 Trace the same run with two policy results

The fixture uses `propose` in place of a model. It receives a tuple of observations, so it cannot append directly to the history that the runtime owns. With no observations it returns `read_policy`. If it sees the exact policy result requiring proof, it asks for `read_badge`. Once it sees the badge, it returns `finish`. Here `finish` means the evidence-gathering stage ended. A real response layer still has to establish which claims the evidence supports.

The dispatcher keeps a dictionary of the fixture's allowed read functions. This partial block first rejects unknown actions and then checks capacity for one more read. A finish proposal can still end the run when the last read has already consumed the budget.

```python
if action not in readers:
    return "invalid_proposal", tuple(history)
if len(history) >= max_reads:
    return "read_limit", tuple(history)
history.append(readers[action]())
```

At the first iteration the history is empty. If the first choice is `read_policy`, the dispatcher adds a policy observation. After that read, a limit of one prevents a badge read, while a limit of two allows it. The next proposal sees whichever result was actually appended. Appending an expected badge result before checking the dispatch would let the model act on information the service never supplied.

Run `python code/8.3.2/react_access.py` with Python 3.13. The two fixed cases compare conditional reads and inspect the accumulated history. There are no external tools or model calls. [react_access.py](code/8.3.2/react_access.py)

```python file=react_access.py
"""Exercise an observation-driven loop with scripted proposals."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    kind: str
    value: str


def propose(history):
    if not history:
        return "read_policy"
    if history[-1] == Observation("policy", "badge proof required"):
        return "read_badge"
    return "finish"


def investigate(propose_action, policy, badge, max_reads):
    readers = {
        "read_policy": lambda: Observation("policy", policy),
        "read_badge": lambda: Observation("badge", badge),
    }
    history = []
    while True:
        action = propose_action(tuple(history))
        if action == "finish":
            return "collect_finished", tuple(history)
        if action not in readers:
            return "invalid_proposal", tuple(history)
        if len(history) >= max_reads:
            return "read_limit", tuple(history)
        history.append(readers[action]())


def main():
    required = "badge proof required"
    finished, history = investigate(propose, required, "expires Friday", 2)
    assert finished == "collect_finished"
    assert history == (
        Observation("policy", required),
        Observation("badge", "expires Friday"),
    )
    print(finished, history)

    finished, history = investigate(propose, "review policy only", "unused", 2)
    assert finished == "collect_finished" and len(history) == 1
    print(finished, history)

    assert investigate(propose, required, "expires Friday", 1)[0] == "read_limit"
    assert investigate(lambda _: "create_draft", required, "", 2) == (
        "invalid_proposal", (),
    )
    assert len(investigate(lambda _: "read_policy", required, "", 2)[1]) == 2


if __name__ == "__main__":
    main()
```

The run collected policy and badge observations for the first request and only a policy observation for the second. The assertions also exercise a proposed draft operation outside the fixture's allowed actions and a repeated read stopped by the cap. A production loop needs timeouts and a cap on all model attempts as well as reads, and it should stop early when a repeated read adds no evidence. [6.7.9](QA-6.7.9-agent-step-and-token-caps.md#topic-6-7-9) develops separate budgets for attempts and token use.

## 8.3.2.3 Try it when the record lookup fails

The applicable policy requires badge proof. The badge service times out twice, and the next model proposal requests the same record again. What observation should Guide preserve, and what can it tell the coordinator?

**Worked answer.** Keep the timeouts with the lookup identity and attempt outcomes. The policy requirement is confirmed, while satisfaction of that requirement still needs evidence. End with that partial result when there is no remaining valid retry under the shared time and attempt budget. If the work ahead contains several dependencies Guide already knows, it can also make that structure explicit before taking the first step.

## Sources

- Yao et al., ICLR 2023. Introduces interleaving reasoning, actions, and observations and tests the pattern on several tasks. [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- Explains the application-side tool execution and result-return loop. [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling)

Verified on: 2026-12-28
