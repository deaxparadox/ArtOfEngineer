import random
import unittest

from board import Board, Illegal

START = {"e1": "wK", "d1": "wQ", "a1": "wR", "b1": "wN", "c1": "wB",
         "e8": "bK", "d8": "bQ", "a8": "bR", "b8": "bN", "c8": "bB"}


class BoardTests(unittest.TestCase):
    def test_random_games_keep_kings_safe_and_undo_exactly(self):
        rng = random.Random(1)
        for _ in range(10):
            board = Board(START)
            snapshots = []
            for _ in range(40):
                moves = [(a, b) for a, p in list(board.cells.items())
                         if p[0] == board.turn
                         for b in board.legal_moves(a)]
                if not moves:
                    break
                snapshots.append(dict(board.cells))
                mover = board.turn
                a, b = rng.choice(moves)
                board._apply(a, b)
                board.turn = "b" if mover == "w" else "w"
                self.assertFalse(board.in_check(mover))
                kings = sorted(p for p in board.cells.values()
                               if p[1] == "K")
                self.assertEqual(kings, ["bK", "wK"])
            while snapshots:
                board.undo()
                self.assertEqual(board.cells, snapshots.pop())

    def test_wrong_turn_is_refused(self):
        board = Board(START)
        with self.assertRaises(Illegal):
            board.move("a8", "a7")

    def test_stalemate_is_not_checkmate(self):
        board = Board({"a8": "bK", "b6": "wQ", "c1": "wK"}, turn="b")
        self.assertEqual(board.status(), "stalemate")

    def test_bad_input_is_refused(self):
        for squares in [("a10", "a2"), ("i1", "a2"), ("", "a2")]:
            with self.assertRaises(Illegal):
                Board(START).move(*squares)
        for position in [{"a1": "wK"},
                         {"e1": "wK", "a1": "wR", "a8": "bK"}]:
            with self.assertRaises(Illegal):
                Board(position)

    def test_knight_jumps_and_rook_does_not(self):
        board = Board(START)
        board.move("b1", "c3")
        with self.assertRaises(Illegal):
            Board(START).move("a1", "c1")


if __name__ == "__main__":
    unittest.main()
