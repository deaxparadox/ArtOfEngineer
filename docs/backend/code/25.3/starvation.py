"""A logical-clock model: no threads, same result every run."""

SEATS = ["A1", "A2", "A3", "A4"]
TICKS = 1_000
STAY = 4            # each single buyer holds a seat for 4 ticks


def simulate(reserve_for_group):
    """The group arrives after the singles are already flowing."""
    free_at = {seat: i + 1 for i, seat in enumerate(SEATS)}
    for tick in range(TICKS):
        if all(free_at[s] <= tick for s in SEATS):
            return f"group seated at tick {tick}"
        if reserve_for_group:
            continue
        for seat in SEATS:
            if free_at[seat] <= tick:
                free_at[seat] = tick + STAY
                break
    return f"group still waiting after {TICKS} ticks"


if __name__ == "__main__":
    print("singles first:", simulate(False))
    print("group queued: ", simulate(True))
