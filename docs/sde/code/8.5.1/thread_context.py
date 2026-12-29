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
