import unittest

from fs import FileSystem, FSError


class FSTests(unittest.TestCase):
    def setUp(self):
        self.fs = FileSystem()
        self.fs.mkdir("/a/b")
        self.fs.write("/a/b/f", "xyz")

    def test_refused_moves_change_nothing(self):
        for source, target in [("/a", "/a"), ("/a", "/a/b/c"),
                               ("/a/b/f", "/a/b"), ("/a", "/no/such"),
                               ("/", "/x")]:
            with self.assertRaises(FSError):
                self.fs.mv(source, target)
            self.assertEqual(self.fs.read("/a/b/f"), "xyz")
            self.assertEqual(self.fs.ls("/"), ["a"])

    def test_a_similar_name_is_not_inside(self):
        self.fs.mv("/a/b", "/a/bc")
        self.assertEqual(self.fs.read("/a/bc/f"), "xyz")

    def test_sizes_add_up(self):
        self.fs.write("/a/g", "12")
        self.assertEqual(self.fs.size("/"), 5)


if __name__ == "__main__":
    unittest.main()
