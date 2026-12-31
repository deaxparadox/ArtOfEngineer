import unittest
from datetime import date, timedelta

from library import Library, Refused

DAY = date(2026, 1, 1)


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.library = Library({f"H{i}": "Hamlet" for i in range(1, 6)})

    def test_a_copy_cannot_go_out_twice_or_come_back_twice(self):
        self.library.borrow("H1", "asha", DAY)
        with self.assertRaises(Refused):
            self.library.borrow("H1", "ben", DAY)
        self.library.give_back("H1", DAY)
        with self.assertRaises(Refused):
            self.library.give_back("H1", DAY)

    def test_loan_limit(self):
        for copy_id in ("H1", "H2", "H3"):
            self.library.borrow(copy_id, "asha", DAY)
        with self.assertRaises(Refused):
            self.library.borrow("H4", "asha", DAY)

    def test_overdue_blocks_borrowing_from_the_day_after_due(self):
        due = self.library.borrow("H1", "asha", DAY).due
        self.library.borrow("H2", "asha", due)
        with self.assertRaises(Refused):
            self.library.borrow("H3", "asha", due + timedelta(days=1))

    def test_no_second_claim_on_a_title(self):
        library = Library({"H1": "Hamlet", "H2": "Hamlet"})
        library.borrow("H1", "asha", DAY)
        library.borrow("H2", "dev", DAY)
        with self.assertRaises(Refused):       # already has it on loan
            library.reserve("Hamlet", "asha")
        library.reserve("Hamlet", "ben")
        library.give_back("H1", DAY)           # H1 is now held for ben
        with self.assertRaises(Refused):
            library.reserve("Hamlet", "ben")
        library.give_back("H2", DAY)
        with self.assertRaises(Refused):       # H1 would be stranded
            library.borrow("H2", "ben", DAY)

    def test_queue_is_served_oldest_first(self):
        library = Library({"H1": "Hamlet"})
        library.borrow("H1", "asha", DAY)
        library.reserve("Hamlet", "ben")
        library.reserve("Hamlet", "chen")
        self.assertEqual(library.give_back("H1", DAY), (0, "ben"))
        library.borrow("H1", "ben", DAY)
        self.assertEqual(library.give_back("H1", DAY), (0, "chen"))


if __name__ == "__main__":
    unittest.main()
