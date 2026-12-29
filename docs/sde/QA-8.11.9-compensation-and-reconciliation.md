<a id="topic-8-11-9"></a>
# 8.11.9 Compensation and reconciliation after uncertain outcomes

The coordinator asks Guide to cancel `visit-17` after a timeout. The draft may already exist. If Guide sends a second create command, it can add a duplicate. If it immediately withdraws “the draft for this visit,” it can change a newer draft another reviewer edits. First establish what happened to the exact command.

## 8.11.9.1 Ask what the receiver can establish

**Reconciliation** compares the run’s recorded intent with authoritative observations about its effect. Query by the stable intent or a service-issued operation ID. A positive match gives Guide a receipt for the exact draft. A temporary “not found” may come from a stale read or a pending command. A *final no-effect* status is stronger. It means the service excludes this command from ever applying under its contract.

```text
Lost reply -> inspect exact intent
                   |      |          |
                unknown   final      confirmed
                   |      no effect       |
                  wait    close     record receipt
```

With a confirmed draft and a request to undo it, Guide can determine whether withdrawal is allowed. A **compensating action** changes the current system to address an effect that already committed. It has its own operation identity, authorization, and receipt. Here it marks an unchanged draft withdrawn and preserves the history. It cannot retract information already seen by another person.

## 8.11.9.2 Bind withdrawal to the effect that was observed

After the service confirms `D-17` version 1, the lab constructs a command that references that receipt and expected version. The test tries it while the draft is at version 2, as if a reviewer edited it before the withdrawal. It then tries the original version in a separate fixture. The guard is the key decision.

```python
current = drafts[command.receipt]
if current.version != command.expected_version or current.withdrawn:
    return "needs_operator"
```

For version 1, the operation records a withdrawn status at version 2 and retains the command. Repeating that same withdrawal returns the known outcome and leaves version 2 in place. Run [reconcile_review_draft.py](code/8.11.9/reconcile_review_draft.py) with Python 3.13. The service observations and separate withdrawal authority are fixture inputs. The dictionaries model sequential operations. Persist the observation, approved compensation identity, and progress in a real run. The receiver must check the draft version and record the withdrawal with its receipt atomically.

```python file=reconcile_review_draft.py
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
```

A withdrawal can itself time out. Reconcile it by its own command ID. If the original or compensating outcome remains uncertain beyond the investigation budget, open an operator case with the affected intent, latest trustworthy observations, and remaining risks. Keep that outcome visible to the caller and prevent another execution attempt from silently treating the old command as fresh.

## 8.11.9.3 Try a temporarily missing receipt

A read replica returns no matching draft ten milliseconds after the timeout. Is the case ready to close?

**Worked answer.** The query found no receipt in that view. The original operation can still be processing or its row might not yet be visible there. Keep the case pending and use an authoritative lookup or an idempotent retry within the service contract. Confirmation lets Guide reason about what can be withdrawn. Approval also needs that level of specificity before the original write.

## Sources

- AWS discusses retry ambiguity and correlating an operation with its caller-provided identity. [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
- Microsoft describes compensation as application-specific work that must account for concurrent changes and can itself fail and resume. [Compensating Transaction pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction)

Verified on: 2026-12-29
