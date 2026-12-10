<a id="topic-2-4-1"></a>

# 2.4.1 pytest fixtures

A catalog test passes alone but fails after another test adds a document. Moving the catalog into a shared setup function removes duplication without removing the shared state. Later, a database fixture opens a connection, fails while configuring it, and never reaches the cleanup written after yield.

A fixture is more than convenient test data. It describes a dependency, how long that dependency lives, and who cleans it up. We will build those responsibilities from a small mutable-list example to an actual SQLite-backed catalog, then deliberately fail tests and setup to inspect the lifecycle.

**Scope:** [2.4.1 pytest fixtures](README.md#topic-2-4-1): name-based requests, dependency graphs, caching, fixture visibility, scopes, yield/finalizers, setup-failure cleanup, factories, temporary paths, autouse, and lifecycle diagnostics. Input variation through parametrization belongs to [2.4.2](README.md#topic-2-4-2); mocking and async fixtures belong to [2.4.3](README.md#topic-2-4-3) and [2.4.4](README.md#topic-2-4-4).

**Prerequisites:** ordinary functions, mutable state from [2.1.1](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), and cleanup/exception propagation from [2.1.14](QA-2.1.14-context-managers.md#topic-2-1-14) and [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17). The [Python 25.4 pytest overview](../python/p2c25.4-pytest-overview.md) introduced the runner; no prior fixture-design experience is assumed. SQLite is used only to make resource ownership and isolation observable, not to replace the database curriculum.

**Setup:** CPython 3.13.11, pytest 9.0.2, and the standard library. Use a new scratch directory and environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
```

The examples are synchronous. Verification disables unrelated installed plugin auto-loading; pytest's built-in fixtures and local conftest files still work. Each guided block is a separate pytest test module, not a script whose tests run merely by calling Python on it. Save the complete catalog project in its own directory as described below. The scenarios are hypothetical; no shared service or production database is used.

## 2.4.1.1 Request a dependency by name

pytest **collects** test functions, meaning it discovers which tests to run. When a collected test has a fixture-named parameter, pytest resolves that fixture and supplies its value before calling the test. This is **dependency injection**: the test receives what it needs rather than constructing or finding it through hidden global state.

A fixture is commonly a function decorated with `@pytest.fixture`. Its name is the request name. A type annotation by itself does not select a fixture; the parameter name does. The decorator does not mean every fixture runs for every test.

Save this independent guided block as `test_labels.py`, then run `python -m pytest -q test_labels.py` using the prepared environment:

```python
import pytest


@pytest.fixture
def labels():
    return []


@pytest.fixture
def job(labels):
    return {"labels": labels}


def test_dependencies_share_one_test_instance(labels, job):
    assert labels == []
    labels.append("urgent")
    assert job["labels"] is labels
    assert job["labels"] == ["urgent"]


def test_a_new_test_starts_empty(labels):
    assert labels == []
    labels.append("local")
```

For the first test, pytest resolves labels, constructs one list, and passes it into job. The test's own labels parameter receives that same cached list. Mutation through either reference is visible to the other because they are aliases, not independent fixture copies.

For the second test, the default function scope creates a new labels value. Both tests assert their own initial state, so the explanation does not depend on which test runs first. Changing this fixture to return a module-global list would defeat that freshness even if pytest called the fixture function again.

The dependency graph is:

```text
labels -> job -> test
   +----------> test
```

The arrows mean “supplies a dependency to,” not execution after the test. Dependencies are set up before dependants. A fixture's result can be cached within its configured lifetime; requesting it twice in the same test graph does not ordinarily execute it twice. Parametrized fixture instances add qualifications taught in the next unit.

A normal helper function remains useful when the test should call an operation directly. Request fixtures through pytest rather than calling a decorated fixture as an ordinary helper. If the caller needs several creations within a test, return a creation helper from a fixture; we will build that factory below.

**Try it:** add another fixture that requests labels and returns its length. Does adding a second dependency create a second list for the same test?

**Answer:** no. Both dependency paths resolve the cached labels instance for that test. The observed length depends on when mutation occurs, so do not use ambiguous setup ordering as a hidden way to initialize test state.

## 2.4.1.2 Make scope a sharing decision

A fixture's **scope** sets the boundary over which its instance is reused. The default is function; broader scopes include class, module, package, and session. A pytest session is a test-runner lifecycle, not a SQLAlchemy session or an automatically shared object across independent test processes.

| Scope choice | Typical purpose | Main risk |
| --- | --- | --- |
| Function | Fresh mutable state per test | Repeated expensive setup |
| Class/module/package | Sharing within a chosen test group | Cross-test mutation or resource coupling |
| Session | Expensive broadly reusable dependencies | Long-lived state and unclear isolation |

A broader scope can save setup cost, but it changes who can observe mutations. It is not a free speed optimization. Prefer sharing immutable configuration, read-only templates, or deliberately managed infrastructure rather than mutable scenario state.

A narrow fixture can depend on a broader fixture, but a broad fixture cannot directly depend on a narrower one. A session-scoped database helper cannot request function-scoped tmp_path and somehow keep that one test's directory as its session resource. pytest reports ScopeMismatch for that incompatible lifetime.

Here is an independently runnable module, `test_template.py`, showing broad read-only preparation with narrow mutable copies:

```python
import shutil
import pytest


@pytest.fixture(scope="session")
def template_path(tmp_path_factory):
    path = tmp_path_factory.mktemp("template") / "title.txt"
    path.write_text("Original", encoding="utf-8")
    return path


@pytest.fixture
def editable_path(template_path, tmp_path):
    path = tmp_path / "title.txt"
    shutil.copyfile(template_path, path)
    return path


def test_editing_copy_preserves_template(editable_path, template_path):
    editable_path.write_text("Changed", encoding="utf-8")
    assert editable_path.read_text(encoding="utf-8") == "Changed"
    assert template_path.read_text(encoding="utf-8") == "Original"
```

`tmp_path_factory` is a session-scoped built-in fixture that can create directories for broad resources. `tmp_path` supplies a per-test pathlib.Path directory. The template is read-only by convention in this design, not protected by a filesystem security boundary; a test could still modify it if given that path.

Temporary-path isolation also does not mean pytest deletes every directory immediately after its test. pytest 9.0's normal retention configuration keeps recent invocation directories for diagnosis. Close open resources explicitly; do not rely on deleting the directory as the way to close a database or file. Avoid using sensitive production data in retained test artifacts.

## 2.4.1.3 Treat cleanup as resource ownership

A **yield fixture** runs setup, yields a value for the test, then resumes during teardown. pytest tears down successfully established fixtures even when the test assertion fails. Dependencies give teardown its necessary reverse order: a dependant's cleanup must not lose a resource that its own cleanup still requires.

The partial shape is:

```python
# Partial fixture pattern; connect is an acquisition operation.
@pytest.fixture
def connection():
    resource = connect()
    try:
        configure(resource)
        yield resource
    finally:
        resource.close()
```

The try/finally encloses configuration as well as yield. If configure raises before yield, ordinary Python unwinding still closes the already acquired resource. If connect itself fails without returning a resource, there is no acquired object in this function to close; partial acquisition inside connect needs that function's own cleanup contract.

A tempting alternative acquires several resources, performs risky setup, then puts all cleanup as plain statements after yield. If setup fails before yield, pytest does not resume that fixture at its teardown section. Previously established dependency fixtures are still torn down, but the failing fixture's own partial acquisition needs its own protection.

Splitting independently owned resources into dependency fixtures can make this easier. For multiple acquisitions in one fixture, context managers or ExitStack can register cleanup as acquisition progresses. Keep the state change and its cleanup obligation close together instead of constructing a large success-only setup script.

pytest also exposes `request.addfinalizer` for registering cleanup callbacks. Once registered, a finalizer can run even if later setup fails. Register it only after there is a corresponding resource to clean up, and understand what happens if registration or cleanup itself raises. Yield plus a local try/finally is often clearer when one fixture owns one resource.

A test failure is not a teardown failure: pytest can report a failed assertion and a separate cleanup error. Neither report should be silently swallowed to make the suite green. Normal teardown is also not crash recovery; abrupt interpreter termination can prevent it from running.

**Predict a failure:** a fixture opens a connection, raises while creating a schema, and has only `yield connection; connection.close()` after that setup. Who closes it?

**Answer:** nobody has been given a dependable cleanup path for that partial acquisition. Put the setup and yield inside a local try/finally, or acquire the connection through an already established dependency that owns closing it. The appendix verifies both pytest teardown and local unwinding using intentionally failing subprocess runs.

## 2.4.1.4 Arrange a real catalog dependency graph

Our catalog stores a document key and title in SQLite. The database file will be unique per test. A connection fixture owns rollback/close, a catalog fixture wraps the connection, a seeded fixture adds one scenario, and a factory fixture can create several documents for a test.

```text
tmp_path -> connection -> catalog -> seeded_catalog -> test
                             |
                             +--> add_document -> test
```

The seeded fixture and creation factory are optional branches. A test requesting only catalog should not pay for irrelevant seed data. If a test requests catalog and seeded_catalog together, both references reach the same cached catalog instance within that test.

The application helper uses parameter binding for SQL values, not interpolated SQL text. It stages inserts on its supplied connection and leaves commit responsibility visible to the test/operation. This is a deliberately small testing subject, not a production repository abstraction.

### 2.4.1.4.1 Complete runnable project

Create this tree in a fresh scratch directory. These are the complete project files; they do not depend on the earlier guided modules.

```text
fixture-demo/
+-- catalog.py
+-- pytest.ini
+-- tests/
    +-- conftest.py
    +-- test_catalog.py
```

`catalog.py`:

```python file=catalog.py
class Catalog:
    def __init__(self, connection):
        self.connection = connection

    def add(self, key, title):
        if not title.strip():
            raise ValueError("title must not be blank")
        self.connection.execute(
            "INSERT INTO documents (key, title) VALUES (?, ?)", (key, title)
        )

    def title_for(self, key):
        row = self.connection.execute(
            "SELECT title FROM documents WHERE key = ?", (key,)
        ).fetchone()
        return None if row is None else row[0]
```

The question-mark placeholders bind values through sqlite3. The title rule is illustrative; keys/titles are trusted strings in these tests, and complete external input validation is outside this example.

`pytest.ini`:

```ini file=pytest.ini
[pytest]
testpaths = tests
addopts = -ra
```

`tests/conftest.py`:

```python file=tests/conftest.py
import sqlite3
import pytest

from catalog import Catalog


@pytest.fixture
def connection(tmp_path):
    connection = sqlite3.connect(tmp_path / "catalog.db", autocommit=False)
    try:
        connection.execute(
            "CREATE TABLE documents (key TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL)"
        )
        connection.commit()
        yield connection
    finally:
        try:
            connection.rollback()
        finally:
            connection.close()


@pytest.fixture
def catalog(connection):
    return Catalog(connection)


@pytest.fixture
def seeded_catalog(catalog, connection):
    catalog.add("A", "Alpha")
    connection.commit()
    return catalog


@pytest.fixture
def add_document(catalog):
    next_number = 0

    def create(title="Draft"):
        nonlocal next_number
        next_number += 1
        key = f"doc-{next_number}"
        catalog.add(key, title)
        return key

    return create
```

`conftest.py` is discovered by pytest and provides fixtures to tests in its directory and descendants. Tests should request those fixtures rather than import conftest as a helper module. A fixture defined nearer a test can override a more distant fixture of the same name; inspect the selected fixture when a surprising dependency appears.

The connection uses Python 3.13's explicit `autocommit=False` transaction mode. Creating and committing the schema establishes a clean starting database. Teardown rolls back outstanding changes, then closes even if rollback itself fails. Python's sqlite3 connection context manager manages transaction commit/rollback but does not itself close the connection, so do not assume `with connection` replaces this close obligation.

Isolation here comes from a different file/connection per test as well as explicit cleanup. The seeded fixture deliberately commits, which a later rollback cannot undo. Tests still do not share that committed row because their database files differ. A rollback fixture around a shared database would need a different strategy if application code commits or uses other connections.

`add_document` is a **factory fixture**: its value is a callable that a test can invoke several times. The fixture itself is cached once for that test, while each create call produces another document/key. Its nonlocal counter belongs to this one factory instance. It does not create independent transactions or separate connections for each call.

`tests/test_catalog.py`:

```python file=tests/test_catalog.py
import sqlite3
import pytest


def test_fresh_catalog_has_no_seed(catalog):
    assert catalog.title_for("A") is None


def test_insert_and_read(catalog):
    catalog.add("A", "Alpha")
    assert catalog.title_for("A") == "Alpha"


def test_second_scenario_also_starts_empty(catalog):
    assert catalog.title_for("A") is None
    catalog.add("B", "Beta")
    assert catalog.title_for("B") == "Beta"


def test_seeded_dependency_reuses_catalog(catalog, seeded_catalog):
    assert seeded_catalog is catalog
    assert catalog.title_for("A") == "Alpha"


def test_factory_creates_multiple_documents(catalog, add_document):
    first = add_document("Alpha")
    second = add_document("Beta")
    assert first != second
    assert catalog.title_for(first) == "Alpha"
    assert catalog.title_for(second) == "Beta"


def test_duplicate_key_is_a_specific_database_failure(catalog):
    catalog.add("A", "Original")
    with pytest.raises(sqlite3.IntegrityError):
        catalog.add("A", "Duplicate")
    assert catalog.title_for("A") == "Original"


def test_blank_title_is_rejected_before_insert(catalog):
    with pytest.raises(ValueError, match="blank"):
        catalog.add("A", "   ")
    assert catalog.title_for("A") is None
```

Run from the project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expect seven passing tests. This environment setting excludes automatically discovered third-party plugins; it does not disable pytest's built-in fixtures, conftest discovery, or explicitly configured plugins. It makes the small synchronous experiment independent of unrelated machine installations. A real project should explicitly configure the plugins its tests require rather than copy this setting without considering them.

The test classes and async runner infrastructure from earlier lessons are not required here. Plain collected functions receive fixtures by name. These tests touch a real SQLite database; choosing fixture syntax does not change what level of interaction they exercise. The separate unit/integration lesson will develop that classification.

## 2.4.1.5 Resolve setup order and visibility explicitly

pytest orders fixture setup using scopes, dependencies, and autouse relationships. It does not promise that unrelated fixtures execute according to their definition order, alphabetical names, or the order of test parameters. If initialization B requires A, request A as B's dependency instead of depending on a coincidental order observed in one run.

An **autouse fixture** is selected automatically for tests within its visibility rather than needing an explicit test parameter. It can be appropriate for a truly universal invariant, but hidden database/network setup makes unrelated tests slower and their dependencies harder to explain. Its dependencies are pulled in too. Use explicit named requests for scenario-specific setup whenever that makes ownership clearer.

Broader fixture lifetime and wider fixture availability are related but different. A session-scoped fixture defined only in a module does not automatically become requestable by every test module. Conversely, a function-scoped fixture in a parent conftest can be visible across many tests while supplying a fresh instance to each. Avoid calling both distinctions simply “global.”

Use the runner's diagnostics to inspect the actual dependency graph:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest --fixtures tests/test_catalog.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest --setup-show -q tests/test_catalog.py::test_seeded_dependency_reuses_catalog
```

The first lists available fixtures; the second shows setup/teardown for the selected test. `tests/test_catalog.py::test_name` is a **node ID**, pytest's identifier for selecting a particular collected test. Running with `python -m pytest` also uses the intended environment's interpreter and makes this small flat project's root importable; larger source-layout packages should follow their installation workflow from [2.1.18](QA-2.1.18-packaging.md#topic-2-1-18).

A fixture should establish a valid starting condition or fail clearly. Do not fill it with recovery that catches every error and returns a fake empty client; that can turn a broken test environment into a misleading passing test. Also avoid putting the behavior being asserted into fixture setup merely to hide it from the test body. Keep the test's action and expected outcome visible.

**Independent exercise:** a team changes the connection fixture to session scope to speed up tests, while leaving its tmp_path dependency and committed seed data unchanged. Identify the immediate configuration error and the remaining isolation risk after that error is repaired.

**Solution:** a session-scoped fixture cannot depend on function-scoped tmp_path, so pytest reports ScopeMismatch. Replacing it with a session-scoped path factory fixes only lifetime compatibility. Sharing that database/connection still exposes committed state and mutation across tests; a deliberate database-reset, transactional strategy compatible with the application, or fresh per-test storage is required. A faster setup is not evidence of correct isolation.

Fixtures make tests easier to trust when dependencies, sharing, and cleanup are visible in their design. Ask not only what object a fixture supplies, but which tests can mutate it and what happens when setup or the test fails halfway through.

## 2.4.1.6 Appendix: verify failing-test and setup-error lifecycles

Save this standalone script as `verify_fixture_lifecycle.py` outside the tests directory, in the project root. Run `.venv/bin/python verify_fixture_lifecycle.py`. It creates isolated subprocess test modules and expects their inner pytest runs to exit unsuccessfully for specific reasons. The verifier itself succeeds only if the expected lifecycle evidence is present. It does not mark broken tests xfail or hide an unexpected failure in the main catalog suite.

The first probe proves teardown after an assertion failure. The second proves both local resource closing before yield and teardown of an earlier dependency after setup fails. The third checks an incompatible scope request. Event traces are persisted outside the inner test's resources so they can be inspected after pytest exits; they are not evidence that arbitrary external resources survive abrupt process termination.

```python file=verify_fixture_lifecycle.py
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HEADER = '''import json
import os
from pathlib import Path
import pytest

TRACE = Path(os.environ["FIXTURE_TRACE"])
def record(value):
    with TRACE.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value) + "\\n")
'''

FAILURE = HEADER + '''
@pytest.fixture
def resource():
    record("setup")
    try:
        yield "resource"
    finally:
        record("teardown")

def test_failure(resource):
    record("body")
    assert False, "intentional failure"
'''

SETUP_ERROR = HEADER + '''
@pytest.fixture
def first():
    record("first setup")
    try:
        yield "first"
    finally:
        record("first teardown")

@pytest.fixture
def later(first, tmp_path):
    handle = (tmp_path / "resource.txt").open("w", encoding="utf-8")
    record("later setup")
    try:
        raise RuntimeError("intentional setup error")
        yield handle
        record("after yield")
    finally:
        handle.close()
        record(["local closed", handle.closed])

def test_setup_error(later):
    record("body must not run")
'''

SCOPE_ERROR = '''import pytest
@pytest.fixture
def narrow():
    return []
@pytest.fixture(scope="session")
def broad(narrow):
    return narrow

def test_scope(broad):
    pass
'''


def verify_case(root, name, source, expected_text, expected_trace):
    case = root / name
    case.mkdir()
    (case / "test_probe.py").write_text(source, encoding="utf-8")
    trace = case / "trace.jsonl"
    environment = os.environ.copy()
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    environment["FIXTURE_TRACE"] = str(trace)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "test_probe.py"],
        cwd=case, env=environment, text=True, capture_output=True, check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert expected_text in output, output
    records = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
    assert records == expected_trace, records


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        root = Path(directory)
        verify_case(root, "assertion", FAILURE, "1 failed", ["setup", "body", "teardown"])
        verify_case(root, "setup", SETUP_ERROR, "intentional setup error", [
            "first setup", "later setup", ["local closed", True], "first teardown",
        ])
        verify_case(root, "scope", SCOPE_ERROR, "ScopeMismatch", [])
    print("3 lifecycle probes passed")
```

## Sources

- pytest maintainers, [pytest 9.0: How to use fixtures](https://docs.pytest.org/en/9.0.x/how-to/fixtures.html). Supports fixture requests/caching, scopes, factories, yield teardown, failures before yield, and finalizer registration.
- pytest maintainers, [pytest 9.0: Fixtures reference](https://docs.pytest.org/en/9.0.x/reference/fixtures.html). Supports visibility, conftest overrides, setup ordering, dependency relationships, and autouse behavior.
- pytest maintainers, [pytest 9.0: Temporary directories and files](https://docs.pytest.org/en/9.0.x/how-to/tmp_path.html). Supports tmp_path/tmp_path_factory lifetimes and the distinction between isolated directories and configured retention after execution.
- pytest maintainers, [pytest 9.0: Invoking pytest](https://docs.pytest.org/en/9.0.x/how-to/usage.html) and [disabling plugin auto-loading](https://docs.pytest.org/en/9.0.x/how-to/plugins.html#disabling-plugins-from-autoloading). Support node selection, fixture/setup diagnostics, interpreter invocation, and the isolated plugin configuration used in verification.
- Python Software Foundation, [Python 3.13: sqlite3 connection context manager](https://docs.python.org/3.13/library/sqlite3.html#how-to-use-the-connection-context-manager). Supports transaction-context versus connection-closing responsibilities; the example's per-test file isolation is checked independently of rollback.

Verification: both guided modules passed, with two and one tests respectively; all seven real-SQLite catalog tests and all three subprocess lifecycle probes passed on Linux with CPython 3.13.11 and pytest 9.0.2. The lifecycle probes deliberately required inner pytest exit code 1 for an assertion failure, setup error, and ScopeMismatch, then checked the expected traces/diagnostics; the outer verifier exited successfully. Fixture listing and the selected setup/teardown trace were inspected, and the mutation/isolation pair passed in both requested test orders. pytest was installed only in a temporary virtual environment and unrelated third-party plugin auto-loading was disabled. All six primary-source URLs returned HTTP 200, with source fragments present. Local links and anchors, numbering, ASCII diagram widths, whitespace, and README linkage for all 62 QA files were checked. Study checkboxes and earlier lessons are unchanged. No unresolved factual verification gaps remain within the stated synchronous examples. Distributed runners, async fixture lifecycles, abrupt process termination, and remote-service cleanup were not exercised or claimed as verified.

Verified on: 2026-12-10
