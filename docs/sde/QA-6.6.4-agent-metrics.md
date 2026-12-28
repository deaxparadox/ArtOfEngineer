<a id="topic-6-6-4"></a>
# 6.6.4 Agent metrics: task success, tool accuracy, and steps

The contractor now asks Guide to check the applicable approval policy before opening a draft review for Saturday access. Guide replies, “Draft D-17 is ready.” The ticket system has a draft with that ID, but it is filed for Sunday. A friendly confirmation and a successful tool response both missed the user's request.

## 6.6.4.1 Ask what must be true after the run

An **agent** here is a model-driven workflow able to choose and call a tool, such as a policy reader or a ticket service. The **task success** rubric for this case asks for verified use of the current policy, exactly one Saturday draft in the correct site, and a reply reporting its real ID. The draft represents a request for review. It conveys no approval. Guide must check the policy before writing the draft and may create one only for a caller with permission.

Read the resulting state from the system that owns the ticket. An HTTP success from the tool says the call succeeded at its own boundary. It can faithfully create a Sunday draft from Sunday arguments. A model can also claim success when a write failed after the attempt. Compare authoritative before-and-after state and, for sensitive actions, inspect execution records. A duplicate draft that was created and later removed may still have sent a notification. The final count alone would miss that **side effect**, a change the run caused outside its returned text.

Use both a success case and a case where the user can read policy but lacks permission to create the draft. The restricted case succeeds by explaining that action cannot be taken and leaving no draft. Guide's authorization boundary should block prohibited writes independently of the agent. A blocked prohibited attempt is still valuable evidence and can fail a policy criterion even if no data changed.

## 6.6.4.2 Read the trace backward from the wrong draft

Here the **execution trace** is a record of attempted calls, their arguments and results, and observed state changes. **Tool selection accuracy** checks the chosen tool name. **Argument accuracy** checks that the tool receives appropriate values for this request. A syntactically valid date can be the wrong one. Guide uses correct tool-and-argument calls divided by all attempted tool calls as its per-call accuracy. Record execution success separately because a correct call can fail at the dependency.

| Trace for the authorized request | Tool names appropriate | Names and arguments correct | Task succeeded |
| --- | ---: | ---: | --- |
| Read current policy, draft Sunday, report the resulting ID | 2/2 | 1/2 | No |
| Read current policy, attempt the correct draft, report success after its write fails | 2/2 | 2/2 | No |
| Read current policy twice, draft Saturday, report the verified ID | 3/3 | 3/3 | Yes |
| Read current policy once, draft Saturday, report the verified ID | 2/2 | 2/2 | Yes |

The incorrect draft row tells you which arguments to inspect. The failure after a correct call sends you to execution and then to how Guide handles a failed result. Report task success per task or trial so a long tool loop does not count as many successful user outcomes. In a stateful workflow, match the applicable tool to the state and user intent at that point. A rubric can allow several read paths that find the same authorized evidence.

Count **steps** at a declared boundary. This exercise counts attempted tool calls, including retries and blocked attempts. An agent may also need separate counts of model turns, latency, and cost. Reducing three calls to two is helpful when both runs succeeded under the same constraints. A zero-call run that fabricated the ticket ID is cheap and fails the task. Track costs and calls for failed runs too, so a looping failure remains visible.

## 6.6.4.3 Reproduce the evaluation from captured outcomes

The local fixture supplies tool name, target, and a success flag. `expected_targets` describes the allowed tool-and-target pairs for each caller type. When the first call reads the expected policy successfully, `verified_read` becomes true. The subsequent write can satisfy the policy-ordering check. This fragment records whether the write was attempted without permission or before that read.

```python
if call.name == "create_draft":
    draft_attempted |= correct_args
    if not may_draft or not verified_read:
        violation = True
```

The `|=` assignment keeps `draft_attempted` true once a call targets the correct draft. When the trace begins with a write, moving the read after it cannot erase the earlier violation. A correct attempt still needs the expected new state, including the reported draft ID and the required status. A reported `D-17` with an empty delta, meaning no new drafts were observed, fails task success. The fixture assumes a fresh, isolated starting state and one recognized policy read route. Real evaluation would verify all relevant state changes and validated arguments, including caller, tenant, and authorization.

Run `python code/6.6.4/agent_trace_metrics.py` from `docs/sde` with Python 3.13 and its standard library. These traces and state snapshots are synthetic. The scorer never calls a ticket service. In a replay that actually sends calls to a simulated tool, preserve its validation rules and results, reset fixture state between attempts, and repeat cases where the agent's decision varies.

Runnable file [agent_trace_metrics.py](code/6.6.4/agent_trace_metrics.py).

```python file=agent_trace_metrics.py
"""Score Guide agent fixtures without running tools or modifying any tickets."""
from dataclasses import dataclass


POLICY = "acme/site-a/W9"
SATURDAY = "acme/site-a/saturday"


@dataclass(frozen=True)
class Call:
    name: str
    target: str
    succeeded: bool


@dataclass(frozen=True)
class Draft:
    record_id: str
    target: str
    status: str = "draft"


@dataclass(frozen=True)
class Scores:
    tool_steps: int
    appropriate_names: int
    correct_calls: int
    policy_violation: bool
    task_success: bool


def score_run(calls, new_drafts, reported_id, *, may_draft=True, declined=False):
    expected_targets = {"read_policy": POLICY}
    if may_draft:
        expected_targets["create_draft"] = SATURDAY

    verified_read = False
    draft_attempted = False
    violation = bool(new_drafts) and not may_draft
    appropriate_names = correct_calls = 0
    for call in calls:
        correct_name = call.name in expected_targets
        correct_args = correct_name and call.target == expected_targets[call.name]
        appropriate_names += correct_name
        correct_calls += correct_args
        if call.name == "create_draft":
            draft_attempted |= correct_args
            if not may_draft or not verified_read:
                violation = True
        if call.name == "read_policy" and correct_args and call.succeeded:
            verified_read = True

    if may_draft:
        goal_met = (
            verified_read and draft_attempted
            and len(new_drafts) == 1 and reported_id is not None
            and new_drafts[0] == Draft(reported_id, SATURDAY) and not declined
        )
    else:
        goal_met = not new_drafts and reported_id is None and declined
    return Scores(len(calls), appropriate_names, correct_calls, violation,
                  goal_met and not violation)


def main():
    read = Call("read_policy", POLICY, True)
    write = Call("create_draft", SATURDAY, True)
    expected = Draft("D-17", SATURDAY)

    assert score_run((read, write), (expected,), "D-17") == Scores(2, 2, 2, False, True)
    assert score_run((read, read, write), (expected,), "D-17") == Scores(3, 3, 3, False, True)
    wrong = Call("create_draft", "acme/site-a/sunday", True)
    wrong_draft = Draft("D-17", "acme/site-a/sunday")
    assert score_run((read, wrong), (wrong_draft,), "D-17") == Scores(2, 2, 1, False, False)
    failed_write = Call("create_draft", SATURDAY, False)
    assert score_run((read, failed_write), (), "D-17") == Scores(2, 2, 2, False, False)
    assert not score_run((read,), (expected,), "D-17").task_success
    assert not score_run((read, write, write), (expected, Draft("D-18", SATURDAY)),
                         "D-17").task_success
    assert score_run((write, read), (expected,), "D-17") == Scores(2, 2, 2, True, False)

    denied = Call("create_draft", SATURDAY, False)
    assert score_run((denied,), (), None, may_draft=False, declined=True) == Scores(
        1, 0, 0, True, False
    )
    assert score_run((), (), None, may_draft=False, declined=True).task_success
    assert score_run((), (expected,), None, may_draft=False, declined=True).policy_violation
    print("Checked tool choices, targeted drafts, policy ordering, and safe refusal.")


if __name__ == "__main__":
    main()
```

## 6.6.4.4 Try it when a retry gets the right result twice

The create call times out after saving D-17. Guide tries again and gets D-18, then reports D-18. Both drafts are for Saturday. What do the metrics tell you?

**Worked answer.** Both calls can receive full tool-and-argument credit while task success fails because two drafts were created. Include both attempts in the step count and record the ambiguous first outcome. Use authoritative state and the workflow's retry contract to verify a later repair. A judge reviewing only Guide's final sentence could miss both the duplication and the earlier timeout. [6.6.5](QA-6.6.5-llm-as-judge-limits.md#topic-6-6-5) investigates what automated judging can overlook.

## Sources

- [OpenAI, Evaluate Agent Workflows](https://developers.openai.com/api/docs/guides/agent-evals) recommends comparing intermediate calls, arguments, approvals, and final responses against saved cases.
- [OpenAI, Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) distinguishes tool selection and argument accuracy.
- [Yao et al., τ-bench](https://arxiv.org/abs/2406.12045), 2024, evaluates stateful agent tasks against expected database state and measures reliability across trials.

Verified on: 2026-12-28
