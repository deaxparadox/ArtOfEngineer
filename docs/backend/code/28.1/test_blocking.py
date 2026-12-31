import io
import unittest
from contextlib import redirect_stdout

import blocking


class BlockingTests(unittest.TestCase):
    def test_replies_are_handled_in_arrival_order(self):
        out = io.StringIO()
        with redirect_stdout(out):
            blocking.wait_for_many()
        self.assertEqual(
            [line.split()[0] for line in out.getvalue().splitlines()],
            ["chen", "asha", "ben"])


if __name__ == "__main__":
    unittest.main()
