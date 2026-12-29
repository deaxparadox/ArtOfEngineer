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
