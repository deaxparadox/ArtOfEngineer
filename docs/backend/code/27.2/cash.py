from functools import cache


def pick_notes(amount, notes):
    """Return {value: count} making amount exactly, or None."""
    values = sorted(notes, reverse=True)

    @cache                      # never work out the same (rest, i) twice
    def search(rest, i):
        if rest == 0:
            return {}
        if i == len(values):
            return None
        value = values[i]
        for take in range(min(rest // value, notes[value]), -1, -1):
            found = search(rest - take * value, i + 1)
            if found is not None:
                return {value: take, **found} if take else found
        return None

    return search(amount, 0)
