from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, TestResult

observed = []


class BrokenFixture(TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="freight-fixture-")
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "started"
        path.write_text("synthetic trace")
        observed.append(path)
        raise RuntimeError("fixture startup failed after acquiring a directory")

    def runTest(self):
        raise AssertionError("a test must not run after setup fails")


result = TestResult()
BrokenFixture().run(result)
assert len(result.errors) == 1
assert not result.failures
assert "fixture startup failed" in result.errors[0][1]
assert len(observed) == 1 and not observed[0].parent.exists()
print("The harness recorded the setup error and cleaned up the allocated directory.")
