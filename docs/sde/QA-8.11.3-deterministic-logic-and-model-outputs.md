<a id="topic-8-11-3"></a>
# 8.11.3 Deterministic application logic around nondeterministic model outputs

On the first attempt for `visit-17`, Guide’s model suggests preparing a review. The worker records that decision and then stops. During recovery the same model input could produce “look up the policy first.” If the worker asks again for a decision that was already accepted, the run can take a different branch despite starting from the same checkpoint.

## 8.11.3.1 Treat the model response as an input event

A **deterministic** transition gives the same next state or command when given the same state and event. Guide can keep that property even when a model, the clock, and lookup services supply variable inputs. Call those dependencies at known boundaries and record the results that matter to execution. A repeat of the transition can then read the accepted result. Earlier results can expire, but refreshing one is a new event with a reason, such as a newer policy becoming effective.

The model may suggest preparing a review. Guide’s rules still require W10 or another trusted current revision before it builds that proposal. The model can suggest explicitly looking the policy up. A third reply asking to create the draft is outside the choices for this stage. It becomes a controlled stop for review even though a draft tool exists elsewhere in the workflow.

## 8.11.3.2 Keep transition logic easy to run twice

The test decodes responses to a `Suggestion` enumeration. Its transition reads the allowed suggestion and the stored revision. Missing policy sends the run to an authoritative read. With W10 and a prepare-review suggestion, it can build the proposal.

```python
if state.policy_revision is None or suggested == Suggestion.LOOK_UP_POLICY:
    return "read_current_policy"
return "build_proposal"
```

This excerpt follows an earlier check that routes an invalid suggestion to review. The runnable [replay_review_decision.py](code/8.11.3/replay_review_decision.py) uses Python 3.13 and a prepared iterator in place of a model. It demonstrates the split between obtaining and applying the decision. It keeps the event in memory, so it assumes the production caller already persisted it before executing the chosen branch.

```python file=replay_review_decision.py
from dataclasses import dataclass
from enum import StrEnum


class Suggestion(StrEnum):
    LOOK_UP_POLICY = "look_up_policy"
    PREPARE_REVIEW = "prepare_review"
    INVALID = "invalid"


@dataclass(frozen=True)
class State:
    policy_revision: str | None


def record_suggestion(raw):
    try:
        return Suggestion(raw)
    except ValueError:
        return Suggestion.INVALID


def next_step(state, suggested):
    if suggested == Suggestion.INVALID:
        return "stop_for_review"
    if state.policy_revision is None or suggested == Suggestion.LOOK_UP_POLICY:
        return "read_current_policy"
    return "build_proposal"


def main():
    replies = iter(["prepare_review", "look_up_policy", "create_draft"])
    ready = State("W10")
    selection = record_suggestion(next(replies))
    assert next_step(State(None), selection) == "read_current_policy"
    assert next_step(ready, selection) == "build_proposal"

    fresh_selection = record_suggestion(next(replies))
    assert next_step(ready, fresh_selection) == "read_current_policy"
    assert next_step(ready, selection) == "build_proposal"

    assert next_step(ready, record_suggestion(next(replies))) == "stop_for_review"
    print("old event:", next_step(ready, selection))
    print("fresh event:", next_step(ready, fresh_selection))


if __name__ == "__main__":
    main()
```

The first recorded choice led to `build_proposal`. Taking a new model response gave `read_current_policy`. Reapplying the old response again gave `build_proposal`. Store accepted fields and the model or prompt configuration revision needed for investigation, under your data retention rules. Apply the same idea to timestamps that affect branches. A workflow needing the approval age should use a recorded deadline or an explicit clock observation rather than letting a replay silently see a new time.

## 8.11.3.3 Try a model call that finished before a crash

Guide sent the prompt, and the provider returned a response, but the worker died before saving it. Can a replacement replay the same decision?

**Worked answer.** There is no accepted decision in durable history. A replacement can obtain another response within the remaining budget, or recover the first from a provider receipt if the contract supports it. Make any resulting action depend on the first accepted, recorded decision. That still leaves the question of which worker is allowed to act after a restart or cancellation.

## Sources

- Temporal documents determinism relative to recorded history and isolating variable operations from workflow logic. [Workflow Definition](https://docs.temporal.io/workflow-definition)
- Anthropic describes model-directed agents and patterns that surround model calls with application logic. [Building effective agents](https://www.anthropic.com/research/building-effective-agents)

Verified on: 2026-12-29
