from board import Board
from pieces import name, square

board = Board({"e1": "wK", "e2": "wB", "e8": "bR", "a8": "bK"})
bishop = square("e2")
print("can reach:", sorted(map(name, board.reachable(bishop))))
print("may play:", list(map(name, board.legal_moves(bishop))))
