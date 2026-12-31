from board import Board, Illegal

board = Board({"b2": "wK", "a1": "wR",
               "h8": "bK", "h7": "bN", "a8": "bR"})
for start, end in [("a1", "h1"), ("h7", "f6"), ("h8", "g7"),
                   ("h1", "h7")]:
    try:
        board.move(start, end)
        print(start, end, "->", board.status())
    except Illegal as error:
        print(start, end, "->", error)

mate = Board({"g1": "wK", "a1": "wR", "b7": "wR", "h8": "bK"})
mate.move("a1", "a8")
print(mate.status())
mate.undo()
print(mate.status(), mate.turn)
