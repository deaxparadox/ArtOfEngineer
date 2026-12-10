<a id="topic-2-4-5"></a>

# 2.4.5 Unit vs integration tests

Every service test is green. Each test confirms that a batch of document titles reaches the storage method once. Yet a failed import leaves half the batch in the database. The tests asked whether the service delegated correctly; the defect lived inside the real storage transaction, which those tests replaced.

You do not fix this by declaring unit tests useless or by running every scenario through a deployed system. You need to decide which behavior stays real in each test, which boundary it crosses, and what evidence the assertion can support.

**Scope:** [2.4.5 Unit vs integration tests](README.md#topic-2-4-5): test boundaries, isolation and fidelity, service versus adapter contracts, committed database state and rollback, selective execution, failure diagnosis, and backend/GenAI test strategy. Production project structure begins in [2.5.1](README.md#topic-2-5-1).

**Prerequisites:** [2.4.1 Fixtures](QA-2.4.1-pytest-fixtures.md#topic-2-4-1), [2.4.2 Parametrization](QA-2.4.2-parametrized-tests.md#topic-2-4-2), and [2.4.3 Mocking](QA-2.4.3-mocking.md#topic-2-4-3). We reuse the fixture lesson's SQLite vocabulary and explain the transaction decisions needed here. No HTTP framework or async plugin is needed.

**Setup:** CPython 3.13.11, pytest 9.0.2, and the standard-library sqlite3 module on Linux. The linked SQLite engine version is reported during verification rather than inferred from the Python version. All document-service scenarios are hypothetical. No production service or database is contacted.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
```

## 2.4.5.1 Name the boundary before naming the test

A **unit test**, as we will use the term here, exercises a focused piece of application behavior while controlling collaborators outside the chosen unit. The unit can contain several cooperating functions; it need not be exactly one method. An **integration test** exercises an actual connection between components, such as repository code executing SQL through a driver against a real database engine.

Terminology varies among teams. State your convention and describe the participating components rather than relying on a label alone. A test against in-process SQLite crosses a real driver/database boundary even though it uses no network. A function can be tested through a real database and still be only one Python function; counting functions does not identify the boundary.

**Isolation** means controlling the state and dependencies that could make one test influence another. **Fidelity** means how closely the exercised behavior matches the relevant production behavior. A real database with a fresh file per test can have strong isolation. A shared dictionary fake can have poor isolation. A local SQLite integration has genuine SQLite fidelity, but does not establish PostgreSQL behavior.

| Test boundary | Real behavior | Controlled or absent behavior |
| --- | --- | --- |
| Service unit | Validation, normalization, delegation | Storage replaced by a callable double |
| Repository integration | SQL, driver, constraints, commit/rollback | Fresh local database; no server deployment |
| Service-to-storage integration | Service and real repository together | No HTTP routing or authentication |
| End-to-end scenario | A chosen user path across deployed components | Depends on which external edges are included |

An **end-to-end test** follows a user-visible path through the system boundary you explicitly define. A **contract test** checks agreement at an interface. These descriptions can overlap: a repository integration test can also check its storage contract. A marker does not turn a mocked connection into a real database, and an expensive test is not automatically stronger evidence for every question.

**Try it:** a test starts an HTTP application in memory, replaces its repository with a fake, and checks request validation. Is it proof that database constraints work?

**Answer:** no. It may integrate routing, validation, and handler code, depending on the framework's test transport. Its database edge remains replaced. Describe that actual scope when reporting its result.

## 2.4.5.2 Establish the service contract with small examples

Our registration service accepts a list of `(key, title)` string pairs. It strips surrounding whitespace from each field, rejects blank fields, validates the whole batch before saving, and returns the number accepted. Empty input returns zero without calling storage. Duplicate keys are left to the storage contract: duplicates must cause a failed batch rather than a silent overwrite.

For input `[(" a ", " Notes "), ("b", "Design")]`, the expected saved rows are `[("a", "Notes"), ("b", "Design")]`, and the result is two. The caller's original list must remain unchanged. Start with normalization alone; save this independent guided module as test_normalization.py:

```python
import pytest


def normalize(rows):
    normalized = []
    for key, title in rows:
        cleaned_key, cleaned_title = key.strip(), title.strip()
        if not cleaned_key or not cleaned_title:
            raise ValueError("key and title must not be blank")
        normalized.append((cleaned_key, cleaned_title))
    return normalized


def test_normalization():
    original = [(" a ", " Notes "), ("b", "Design")]
    assert normalize(original) == [("a", "Notes"), ("b", "Design")]
    assert original == [(" a ", " Notes "), ("b", "Design")]


def test_late_invalid_row_rejects_batch():
    with pytest.raises(ValueError, match="blank"):
        normalize([("a", "Notes"), ("b", " ")])
```

Trace the second test. The first row creates a normalized pair in a local list. The second title strips to the empty string, so normalization raises before returning a list to its caller. If the service saves only after normalize returns, no storage write has yet occurred. By contrast, normalizing and saving one row at a time could persist the first row before discovering invalid input later in the batch.

The implementation assumes each input row contains two strings; it does not claim to validate arbitrary decoded JSON. An HTTP boundary would need its own shape and type validation. Normalization also does not prove uniqueness or safe SQL execution. Those questions belong to different boundaries.

The service's next step is small:

```python
# Partial fragment; normalize and the complete module appear below.
def register(rows, save_batch):
    normalized = normalize(rows)
    if normalized:
        save_batch(normalized)
    return len(normalized)
```

save_batch is the injected collaborator. In a unit test it records a request; in an integration test it is the actual repository method. The service validates and delegates. Storage must either persist the entire batch or raise without leaving part of that batch committed. Calling storage once does not itself enforce that requirement.

## 2.4.5.3 Discover the transaction defect with actual state

A **transaction** groups database changes so that a successful commit publishes the intended group as committed state, while rollback abandons its uncommitted changes. We want a batch to be one such group. The repository will own a fresh connection for each save_batch call, so it can commit or roll back that operation without including a caller's unrelated work.

Start from a database containing `("existing", "Original")`. Submit `[("fresh", "New"), ("existing", "Replacement")]`. The first insertion succeeds inside the transaction. The second violates the key's uniqueness constraint, a database rule rejecting a repeated key.

```text
initial committed rows: existing -> Original
  |
  +--> insert fresh -> New       (uncommitted)
  +--> insert existing           (constraint error)
  +--> roll back batch
  |
final committed rows:   existing -> Original
```

The final observation must use a new connection. Seeing a row through the writer's own connection can expose its uncommitted work; that is not proof another connection can observe a committed result. Likewise, a fixture that rolls back after every test can conceal the absence of an application commit if the assertion only uses that fixture's connection.

A tempting implementation commits after every successful row. Then fresh is already permanent when the duplicate fails. Another tempting assumption is that the database's default constraint error automatically undoes every earlier statement in the transaction. SQLite's default ABORT behavior for this key conflict backs out the failing statement, while earlier statements remain pending. Our surrounding transaction handler must roll back the group.

The repository uses `sqlite3.connect(path, autocommit=False)`, a Python 3.12+ transaction-control API. `with connection:` commits on a normal exit and rolls back on an exceptional exit; it does not close the connection. A finally block closes it separately. Do not substitute autocommit=True and assume the same context manager still gives batch rollback.

**Predict it:** if both duplicate keys occur within a previously empty batch, what must a new connection read after failure?

**Answer:** an empty table. The first row must not survive just because its key was valid when it was inserted. The complete integration suite checks both this case and conflict with an earlier committed row.

## 2.4.5.4 Complete runnable project

Create these files in a fresh scratch project. Use the prepared .venv in that root, or substitute its absolute Python path. The code is deliberately synchronous so the boundary distinction is visible without event-loop setup.

```text
boundary-demo/
  pytest.ini
  registration.py
  repository.py
  conftest.py
  test_unit.py
  test_integration.py
```

```ini file=pytest.ini
[pytest]
addopts = --strict-markers -ra
markers =
    unit: service logic with controlled storage
    integration: real SQLite driver and database behavior
```

Markers are registered names for selection and reporting. --strict-markers rejects misspelled unregistered markers. It does not prevent network access, inspect collaborators, or sandbox test side effects.

```python file=registration.py
def normalize(rows):
    normalized = []
    for key, title in rows:
        cleaned_key, cleaned_title = key.strip(), title.strip()
        if not cleaned_key or not cleaned_title:
            raise ValueError("key and title must not be blank")
        normalized.append((cleaned_key, cleaned_title))
    return normalized


def register(rows, save_batch):
    normalized = normalize(rows)
    if normalized:
        save_batch(normalized)
    return len(normalized)
```

```python file=repository.py
import sqlite3


class Repository:
    def __init__(self, path):
        self.path = path

    def create_schema(self):
        connection = sqlite3.connect(self.path, autocommit=True)
        try:
            connection.execute("""
                CREATE TABLE documents (
                    key TEXT NOT NULL PRIMARY KEY,
                    title TEXT NOT NULL CHECK(length(trim(title)) > 0)
                )
            """)
        finally:
            connection.close()

    def save_batch(self, rows):
        connection = sqlite3.connect(self.path, autocommit=False)
        try:
            with connection:
                for row in rows:
                    connection.execute(
                        "INSERT INTO documents(key, title) VALUES (?, ?)", row)
        finally:
            connection.close()

    def read_all(self):
        connection = sqlite3.connect(self.path, autocommit=True)
        try:
            return connection.execute(
                "SELECT key, title FROM documents ORDER BY key").fetchall()
        finally:
            connection.close()
```

The schema is the database's table definition. NOT NULL forbids missing values, PRIMARY KEY makes document keys unique, and CHECK rejects titles empty after SQLite's default trim operation. Here that database check handles empty or space-only titles; it is not a full equivalent of Python str.strip for all whitespace. We test that limited rule rather than claiming identical validators.

The question-mark placeholders bind data separately from SQL syntax. A title containing quote characters stays data; constructing the statement with string interpolation would weaken that boundary. read_all orders by key to make comparison deterministic and opens its own connection on every call. The repository does not share a mutable connection between tests or threads.

Schema creation intentionally runs in autocommit mode before batch operations. It is teaching setup, not a production migration system. The batch connection instead owns a transaction across every row. A failed insert leaves the with block through an exception, triggering rollback before finally closes the connection.

```python file=conftest.py
import pytest
from repository import Repository


@pytest.fixture
def repository(tmp_path):
    resource = Repository(tmp_path / "documents.db")
    resource.create_schema()
    return resource
```

Each integration test receives a new database file. There is no long-lived connection for this fixture to close: each repository operation closes its own connection. That is why adding yield/finally solely for appearance would not improve resource ownership. Temporary-directory retention follows the fixture lesson's rules.

```python file=test_unit.py
from unittest.mock import create_autospec
import pytest
from registration import register
from repository import Repository

pytestmark = pytest.mark.unit


@pytest.fixture
def save():
    return create_autospec(Repository, instance=True, spec_set=True).save_batch


@pytest.mark.parametrize("rows, expected", [
    ([(" a ", " Notes ")], [("a", "Notes")]),
    ([("a", "One"), ("b", " Two ")], [("a", "One"), ("b", "Two")]),
])
def test_normalizes_then_delegates(save, rows, expected):
    before = list(rows)
    assert register(rows, save) == len(expected)
    save.assert_called_once_with(expected)
    assert rows == before


@pytest.mark.parametrize("row", [("", "Title"), ("key", " "), (" ", "Title")])
def test_blank_rejected_without_saving(save, row):
    with pytest.raises(ValueError, match="blank"):
        register([row], save)
    save.assert_not_called()


def test_empty_batch_does_not_save(save):
    assert register([], save) == 0
    save.assert_not_called()


def test_storage_failure_propagates(save):
    failure = RuntimeError("storage unavailable")
    save.side_effect = failure
    with pytest.raises(RuntimeError) as caught:
        register([("a", "Notes")], save)
    assert caught.value is failure
    save.assert_called_once_with([("a", "Notes")])


def test_late_invalid_row_prevents_all_saving(save):
    with pytest.raises(ValueError, match="blank"):
        register([("a", "Notes"), ("b", " ")], save)
    save.assert_not_called()
```

These eight cases execute real registration logic with a signature-checked replacement for storage. The failure test establishes that register preserves the storage exception; it does not establish what database condition generates that exception. Importing Repository to describe the double creates no connection. The real repository methods remain unexecuted by this unit suite.

```python file=test_integration.py
import sqlite3
import pytest
from registration import register

pytestmark = pytest.mark.integration


def test_service_to_committed_storage(repository):
    assert register([(" b ", " Two "), ("a", "One")],
                    repository.save_batch) == 2
    assert repository.read_all() == [("a", "One"), ("b", "Two")]


def test_conflict_rolls_back_new_row_preserving_existing(repository):
    repository.save_batch([("existing", "Original")])
    with pytest.raises(sqlite3.IntegrityError):
        repository.save_batch([("fresh", "New"), ("existing", "Replacement")])
    assert repository.read_all() == [("existing", "Original")]


def test_duplicate_inside_batch_rolls_back_every_row(repository):
    with pytest.raises(sqlite3.IntegrityError):
        repository.save_batch([("a", "First"), ("a", "Second")])
    assert repository.read_all() == []


@pytest.mark.parametrize("title", ["", "   "])
def test_database_rejects_blank_title_without_service(repository, title):
    with pytest.raises(sqlite3.IntegrityError):
        repository.save_batch([("a", title)])
    assert repository.read_all() == []


def test_quote_characters_remain_data(repository):
    title = "reader's notes'); DROP TABLE documents; --"
    repository.save_batch([("a", title)])
    assert repository.read_all() == [("a", title)]
    repository.save_batch([("b", "Still available")])
    assert repository.read_all() == [("a", title), ("b", "Still available")]


def test_fresh_database_is_empty(repository):
    assert repository.read_all() == []
```

The integration cases deliberately bypass the service for database-constraint tests: otherwise application validation could reject the input before the database was exercised. The first case combines the real service and repository, while the rollback cases isolate the storage boundary more narrowly. Seven cases cover distinct questions rather than mechanically repeating every unit-level input through SQL.

The quote-character test is a focused regression check for the implemented parameter binding, not a comprehensive security audit. Tests of commit visibility and ordinary rollback are not power-loss recovery tests, concurrent-writer tests, or a proof of behavior on another database engine. If production uses PostgreSQL, run relevant adapters, migrations, constraints, and concurrency scenarios against the supported PostgreSQL version and settings as well.

## 2.4.5.5 Select evidence deliberately and inspect missing coverage

Run from the project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q -m unit
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q -m integration
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expected results are eight unit passes, seven integration passes, and fifteen total passes. The first two commands deselect the other group; deselected tests supply no pass evidence for that run. Use `--collect-only -q` to inspect selection if the counts change unexpectedly. A green unit-only job does not mean the integration job passed or even ran.

A **flaky test** changes outcome without a relevant change to the intended behavior, for example because it depends on another test's leftovers or waits an arbitrary time for background work. An integration test is not required to be flaky: give it fresh state, deterministic inputs, bounded failure handling, and explicit readiness checks where needed. Conversely, a test using only mocks can still be flaky if its state or clock assumptions leak.

When an integration run fails, distinguish a behavior failure from inability to run the experiment. A duplicate row persisting is a failed atomicity assertion. A database service that never became ready is an environment/setup failure. Both can block a required check, but they call for different investigation. Preserve useful diagnostics with credentials and private data removed; do not convert required infrastructure failures into passing skips merely to make the run green.

There is no useful universal percentage of unit versus integration tests for every project. Put input combinations around pure decisions where failures are easy to localize. Exercise each risky real boundary with focused tests, then choose a small set of user paths for wider checks. Repeatedly paying for the same slow path without adding distinct evidence is not extra assurance.

A documented historical example makes the naming issue concrete. In its December 2010 Test Sizes article, Google's testing team described classification by permitted dependencies, including filesystem, database, and network access, rather than relying only on ambiguous test labels. That is a published convention from that time, not a claim about Google's current tooling or a mandate to adopt its particular limits. The useful design move is to make your suite's promises observable.

## 2.4.5.6 Carry the boundary argument into GenAI systems

For a model-backed service, unit tests can establish prompt construction, routing decisions, input validation, output-limit settings, and failure policy using controlled model results. Adapter integration tests execute real request construction and response parsing against controlled transport responses. An explicitly bounded live-provider test can add evidence about authentication and current provider compatibility, while introducing cost and external variability.

An **evaluation dataset** is a set of tasks and expected judgments used to assess model behavior. Evaluating answer quality, retrieval usefulness, or groundedness (whether an answer is supported by supplied evidence) requires outputs and criteria appropriate to those questions. A mock returning the approved sentence cannot establish real model quality. Conversely, a model-quality score does not establish that your database transaction rolls back correctly.

Specify model/version settings, dataset revision, judging method, and the uncertainty of any measured result. Do not invent a numeric pass threshold or assume deterministic wording where the chosen service does not guarantee it. This page implements the storage boundary only; it reports no model benchmark or live-provider check.

**Independent exercise:** your team has three defects: titles are not trimmed; two duplicate keys leave the first row committed; and a provider changed a response field. Choose the narrowest useful test boundary for each. Would a unit test asserting save_batch was called once catch all three?

**Solution:** use a service unit test to expose missing trimming, a real database transaction test observed through a fresh connection for partial commit, and a real adapter test using the changed response shape for parsing. Add a live compatibility check where current provider agreement must also be established. One call to save_batch says nothing about its transaction or an unrelated provider response schema.

A test boundary is a statement about what you chose to keep real. Build a suite whose statements complement one another, and a green result tells you something precise about the system rather than merely something comforting about the test doubles.

## 2.4.5.7 Appendix: prove the unit suite cannot see a transaction defect

Save verify_boundary.py in the complete project's root. It copies only the project source/configuration files into a temporary directory and deliberately changes the repository to commit each row. The original project is untouched. It requires the eight unit cases to pass, then requires the two rollback cases to fail; a broken verifier must not count any arbitrary error as the expected regression.

```python file=verify_boundary.py
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

CORRECT = '''            with connection:
                for row in rows:
                    connection.execute(
                        "INSERT INTO documents(key, title) VALUES (?, ?)", row)
'''
BROKEN = '''            for row in rows:
                connection.execute(
                    "INSERT INTO documents(key, title) VALUES (?, ?)", row)
                connection.commit()
'''


def run(root, arguments, expected_code, expected_text):
    environment = os.environ.copy()
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", *arguments],
                            cwd=root, env=environment, capture_output=True,
                            text=True, timeout=20)
    output = result.stdout + result.stderr
    assert result.returncode == expected_code, output
    assert expected_text in output, output
    if expected_code:
        assert "AssertionError" in output and "ERROR collecting" not in output, output


if __name__ == "__main__":
    source = Path(__file__).resolve().parent
    with TemporaryDirectory() as directory:
        root = Path(directory)
        for name in ["pytest.ini", "registration.py", "repository.py", "conftest.py",
                     "test_unit.py", "test_integration.py"]:
            shutil.copyfile(source / name, root / name)
        target = root / "repository.py"
        original = target.read_text()
        assert original.count(CORRECT) == 1
        target.write_text(original.replace(CORRECT, BROKEN), encoding="utf-8")
        run(root, ["-m", "unit"], 0, "8 passed")
        run(root, ["test_integration.py::test_conflict_rolls_back_new_row_preserving_existing",
                   "test_integration.py::test_duplicate_inside_batch_rolls_back_every_row"],
            1, "2 failed")
    print("Boundary probe passed: unit suite missed defect; integration caught it")
```

This is a **mutation experiment**: intentionally introduce a particular defect and check which tests detect it. It demonstrates the boundary of these eight unit cases, not that every possible unit test must miss every database bug. Nor does catching one mutation prove the integration suite complete. The original fifteen-case suite must still pass normally.

## Sources

- Python Software Foundation, [Python 3.13: sqlite3](https://docs.python.org/3.13/library/sqlite3.html). Supports autocommit configuration, connection context-manager commit/rollback, separate connection closure, parameter binding, and IntegrityError. Examples are executed against the locally reported engine version.
- SQLite project, [The ON CONFLICT clause](https://www.sqlite.org/lang_conflict.html) and [Built-in scalar functions: trim](https://www.sqlite.org/lang_corefunc.html#trim). Support the space-trimming qualification and the distinction between the default ABORT response to a key conflict and rollback of prior statements in the transaction. The page's relevant behavior is tested by the duplicate-key examples.
- pytest maintainers, [pytest 9.0: Working with custom markers](https://docs.pytest.org/en/9.0.x/example/markers.html) and [How to mark test functions](https://docs.pytest.org/en/9.0.x/how-to/mark.html). Support registered markers, strict-marker checks, and selection expressions. Marker names are the project's own convention, not automatic isolation guarantees.
- Simon Stewart, Google Testing Blog, [Test Sizes](https://testing.googleblog.com/2010/12/test-sizes.html), December 13, 2010. First-party historical example of classifying tests through permitted dependencies and isolation rules; no assertion about current Google practice is made.

Verification: executed on Linux with CPython 3.13.11, pytest 9.0.2, and SQLite 3.45.1, with unrelated plugin auto-loading disabled. The independent normalization module passed 2 cases. Marker-selected runs passed 8 unit and 7 integration cases with the other group deselected; the combined suite passed all 15. The temporary-copy mutation experiment confirmed that all 8 unit cases passed with per-row commits while both selected rollback tests failed on state assertions. Primary source links and the trim fragment, local links and anchors, numbering, ASCII diagram widths, and whitespace were checked. Earlier lessons and roadmap study checkboxes remain unchanged. PostgreSQL, concurrent writers, crash/power-loss recovery, deployed endpoints, and model/provider behavior were not exercised or claimed as verified.

Verified on: 2026-12-10
