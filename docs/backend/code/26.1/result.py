from dataclasses import dataclass
from typing import assert_never


@dataclass(frozen=True)
class Reserved:
    seats: tuple


@dataclass(frozen=True)
class Unavailable:
    taken: tuple


Outcome = Reserved | Unavailable


def reserve(sold, wanted) -> Outcome:
    taken = tuple(s for s in wanted if s in sold)
    if taken:
        return Unavailable(taken)
    sold.update(wanted)
    return Reserved(tuple(wanted))


def reply(outcome: Outcome) -> str:
    match outcome:
        case Reserved(seats):
            return f"held {', '.join(seats)}"
        case Unavailable(taken):
            return f"sorry, {', '.join(taken)} just went"
        case _:
            assert_never(outcome)


if __name__ == "__main__":
    sold = set()
    print(reply(reserve(sold, ["A1", "A2"])))
    print(reply(reserve(sold, ["A2", "A3"])))
    print("A3 sold:", "A3" in sold)
