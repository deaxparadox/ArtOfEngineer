def greedy(amount, notes):
    """Largest note first. notes: {value: how many in the machine}."""
    given = {}
    for value in sorted(notes, reverse=True):
        take = min(amount // value, notes[value])
        if take:
            given[value] = take
            amount -= take * value
    return given if amount == 0 else None


if __name__ == "__main__":
    print(greedy(800, {500: 1, 200: 4, 100: 5}))
    print(greedy(600, {500: 1, 200: 3}))
