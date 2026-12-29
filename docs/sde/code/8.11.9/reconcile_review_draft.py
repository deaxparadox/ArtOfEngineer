from dataclasses import dataclass, replace
from enum import StrEnum


class Observation(StrEnum):
    UNKNOWN = "unknown"
    NO_EFFECT_FINAL = "no_effect_final"
    CONFIRMED = "confirmed"


@dataclass(frozen=True)
class Draft:
    receipt: str
    version: int
    withdrawn: bool = False


@dataclass(frozen=True)
class Withdraw:
    command_id: str
    receipt: str
    expected_version: int


def next_action(observation, observed, *, withdrawal_approved):
    if observation == Observation.UNKNOWN:
        return "keep_reconciling"
    if observation == Observation.NO_EFFECT_FINAL:
        return "close_without_effect"
    if observed is None:
        raise ValueError("confirmation requires a draft receipt")
    if withdrawal_approved:
        return Withdraw("withdraw-intent-17", observed.receipt, observed.version)
    return "record_success"


def apply_withdraw(drafts, commands, command):
    if command.command_id in commands:
        if commands[command.command_id] != command:
            raise ValueError("conflicting withdrawal retry")
        return "withdrawn"
    current = drafts[command.receipt]
    if current.version != command.expected_version or current.withdrawn:
        return "needs_operator"
    drafts[command.receipt] = replace(current, version=current.version + 1, withdrawn=True)
    commands[command.command_id] = command
    return "withdrawn"


def main():
    assert next_action(Observation.UNKNOWN, None, withdrawal_approved=True) == "keep_reconciling"
    assert next_action(
        Observation.NO_EFFECT_FINAL, None, withdrawal_approved=True
    ) == "close_without_effect"
    confirmed = Draft("D-17", 1)
    assert next_action(
        Observation.CONFIRMED, confirmed, withdrawal_approved=False
    ) == "record_success"
    withdrawal = next_action(Observation.CONFIRMED, confirmed, withdrawal_approved=True)

    commands = {}
    drafts = {"D-17": replace(confirmed, version=2)}
    assert apply_withdraw(drafts, commands, withdrawal) == "needs_operator"
    assert commands == {} and not drafts["D-17"].withdrawn

    drafts = {"D-17": confirmed}
    assert apply_withdraw(drafts, commands, withdrawal) == "withdrawn"
    assert apply_withdraw(drafts, commands, withdrawal) == "withdrawn"
    assert drafts["D-17"] == Draft("D-17", 2, True)
    print("unknown stays open; edited draft preserved; unchanged draft withdrawn once")


if __name__ == "__main__":
    main()
