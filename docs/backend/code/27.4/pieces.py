ROOK = ((1, 0), (-1, 0), (0, 1), (0, -1))
BISHOP = ((1, 1), (1, -1), (-1, 1), (-1, -1))
KNIGHT = ((1, 2), (2, 1), (2, -1), (1, -2),
          (-1, -2), (-2, -1), (-2, 1), (-1, 2))

FILES, RANKS = "abcdefgh", "12345678"

# kind -> (directions, does it keep going?)
MOVES = {
    "R": (ROOK, True),
    "B": (BISHOP, True),
    "Q": (ROOK + BISHOP, True),
    "N": (KNIGHT, False),
    "K": (ROOK + BISHOP, False),
}


def square(name):
    """'a1' -> (0, 0): (column, row)."""
    if len(name) != 2 or name[0] not in FILES or name[1] not in RANKS:
        raise ValueError(f"no square called {name!r}")
    return FILES.index(name[0]), RANKS.index(name[1])


def name(at):
    return FILES[at[0]] + RANKS[at[1]]
