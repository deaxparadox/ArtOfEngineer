from pieces import MOVES, name, square


class Illegal(Exception):
    pass


class Board:
    def __init__(self, placed, turn="w"):
        """placed: {"e1": "wK", "e8": "bK", ...}"""
        self.cells = {square(s): p for s, p in placed.items()}
        self.turn = turn
        self.history = []
        pieces = list(self.cells.values())
        if pieces.count("wK") != 1 or pieces.count("bK") != 1:
            raise Illegal("each side needs exactly one king")
        if self.in_check("b" if turn == "w" else "w"):
            raise Illegal("the side that just moved is in check")

    def reachable(self, start):
        """Squares the piece on `start` can move to, ignoring check."""
        colour, kind = self.cells[start]
        directions, slides = MOVES[kind]
        for dx, dy in directions:
            x, y = start
            while True:
                x, y = x + dx, y + dy
                if not (0 <= x < 8 and 0 <= y < 8):
                    break
                other = self.cells.get((x, y))
                if other is None or other[0] != colour:
                    yield (x, y)
                if other is not None or not slides:
                    break

    def in_check(self, colour):
        king = next(at for at, p in self.cells.items()
                    if p == colour + "K")
        return any(king in self.reachable(at)
                   for at, p in list(self.cells.items())
                   if p[0] != colour)

    def _apply(self, start, end):
        self.history.append((start, end, self.cells.get(end)))
        self.cells[end] = self.cells.pop(start)

    def undo_apply(self):
        start, end, taken = self.history.pop()
        self.cells[start] = self.cells.pop(end)
        if taken:
            self.cells[end] = taken

    def legal_moves(self, start):
        colour = self.cells[start][0]
        for end in list(self.reachable(start)):
            self._apply(start, end)
            safe = not self.in_check(colour)
            self.undo_apply()
            if safe:
                yield end

    def move(self, start, end):
        try:
            start, end = square(start), square(end)
        except ValueError as error:
            raise Illegal(str(error)) from None
        piece = self.cells.get(start)
        if piece is None or piece[0] != self.turn:
            raise Illegal(f"{self.turn} has no piece on {name(start)}")
        if end not in self.legal_moves(start):
            raise Illegal(f"{piece} cannot go to {name(end)}")
        self._apply(start, end)
        self.turn = "b" if self.turn == "w" else "w"

    def undo(self):
        if not self.history:
            raise Illegal("nothing to undo")
        self.undo_apply()
        self.turn = "b" if self.turn == "w" else "w"

    def status(self):
        if any(next(self.legal_moves(at), None) is not None
               for at, p in list(self.cells.items())
               if p[0] == self.turn):
            return "check" if self.in_check(self.turn) else "playing"
        return "checkmate" if self.in_check(self.turn) else "stalemate"
