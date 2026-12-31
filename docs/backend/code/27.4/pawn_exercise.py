from board import Board
from pieces import name, square


class PawnBoard(Board):
    """Adds pawns: one step forward, captures diagonally."""

    def reachable(self, start):
        colour, kind = self.cells[start]
        if kind != "P":
            yield from super().reachable(start)
            return
        x, y = start
        y += 1 if colour == "w" else -1
        if not 0 <= y < 8:
            return
        if (x, y) not in self.cells:
            yield (x, y)
        for side in (x - 1, x + 1):
            other = self.cells.get((side, y))
            if other and other[0] != colour:
                yield (side, y)


if __name__ == "__main__":
    board = PawnBoard({"e1": "wK", "e8": "bK", "d4": "wP",
                       "d5": "bP", "e5": "bN"})
    print(list(map(name, board.reachable(square("d4")))))
