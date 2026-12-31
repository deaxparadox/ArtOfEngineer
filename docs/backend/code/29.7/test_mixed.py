import contextlib
import io
import unittest

import database


class DatabaseTests(unittest.TestCase):
    def test_exactly_one_process_sells_the_seat(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            database.main()
        self.assertIn("sold A1: 1 of 5", out.getvalue())


if __name__ == "__main__":
    unittest.main()
