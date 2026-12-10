<a id="topic-2-4-2"></a>

# 2.4.2 Parametrized tests

A batching helper passes a test for six documents in groups of three. Production receives seven documents and silently schedules only two batches. Someone adds a loop over more examples, but its first failed assertion prevents later examples from running. Another table creates dozens of reported cases that all share the same mutable dictionary.

Parametrization turns a test contract into separately collected cases. Its value comes from choosing meaningful variations, preserving case identity, and keeping each case's state and setup under deliberate ownership—not merely from running one function many times.

**Scope:** [2.4.2 Parametrized tests](README.md#topic-2-4-2): case tables, descriptive IDs, success/error contracts, independent dimensions, fixture parameters, indirect setup, collection-time behavior, mutable values, case marks, and empty parameter sets. Mocking belongs to [2.4.3](README.md#topic-2-4-3); async test execution belongs to [2.4.4](README.md#topic-2-4-4).

**Prerequisites:** functions, integer arithmetic, assertions, and exception tests from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17); fixture requests, caching, and lifetime from [2.4.1](QA-2.4.1-pytest-fixtures.md#topic-2-4-1). The example helper counts batches; it does not call a model provider or claim a provider-specific batch limit. All engineering scenarios are hypothetical.

**Setup:** CPython 3.13.11, pytest 9.0.2, standard library only. Use a new scratch directory and environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
```

Run guided blocks as separate pytest modules. The complete project and appendix have exact file names below. Verification disables unrelated installed plugin auto-loading, as in the fixture lesson. No distributed runner, real service, or exhaustive input-space proof is claimed.

## 2.4.2.1 Develop cases from the contract before choosing the syntax

For a document count and a positive batch size, return the smallest number of batches that can hold all documents. Zero documents need zero batches. Partial final batches count as one batch. This is the behavior we want to test.

The obvious integer division `count // size` counts only full batches. For seven documents and size three, it returns two, but the groups have sizes three, three, and one. A partial batch remains, so the correct answer is three.

Python's `divmod(count, size)` returns two integers: the quotient, counting full groups, and the remainder, counting leftover documents. For seven and three it returns `(2, 1)`. Add one batch when the remainder is nonzero. For six and three, `(2, 0)` needs no extra batch; for zero and three, `(0, 0)` stays zero.

Choose cases that distinguish these decisions:

| Input count / size | Expected batches | Reason for the case |
| --- | --- | --- |
| 0 / 3 | 0 | Empty workload |
| 1 / 3 | 1 | Work smaller than one full batch |
| 3 / 3 | 1 | Exact boundary |
| 4 / 3 | 2 | One past the boundary |
| 7 / 3 | 3 | More than one full batch plus a remainder |

A table full of exact multiples would not expose the original defect, regardless of its length. An **oracle** is the evidence or reasoning used to establish an expected result. Here the small grouping trace supplies the oracle; copying the implementation's expression into the expected column would weaken the test.

A loop inside one test can check these rows, but pytest still sees one test item. A failed assertion ordinarily exits that item before later rows execute. Parametrization gives each row its own collected test item and failure identity. A fail-fast runner option can still stop the overall run early; separate cases do not override the runner's chosen policy.

## 2.4.2.2 Turn a table into collected test cases

Save this independent guided block as `test_small_batches.py`, then run `python -m pytest -q test_small_batches.py` in the prepared environment:

```python
import pytest


def batches_needed(count, size):
    full, remainder = divmod(count, size)
    return full + int(remainder != 0)


@pytest.mark.parametrize("count, size, expected", [
    pytest.param(0, 3, 0, id="empty"),
    pytest.param(6, 3, 2, id="exact-multiple"),
    pytest.param(7, 3, 3, id="partial-tail"),
])
def test_batch_counts(count, size, expected):
    assert batches_needed(count, size) == expected
```

`parametrize` names the test parameters to fill. Each row supplies those values in the same order. `pytest.param` additionally gives that row a readable ID. The function body remains one assertion of the shared contract; pytest invokes it once per row.

Collection produces these conceptual items:

```text
test_batch_counts[empty]
test_batch_counts[exact-multiple]
test_batch_counts[partial-tail]
```

The bracketed suffix is part of the case's **node ID**, the runner's selection/reporting identity. It is not another function you need to define. To run one case, quote the complete selector so the shell does not interpret its brackets:

```bash
python -m pytest -q 'test_small_batches.py::test_batch_counts[partial-tail]'
```

A useful ID names the decision being exercised, such as one-over-boundary, rather than only a row index. Avoid secrets and private payloads in IDs; they appear in reports, command histories, and logs. For simple cases pytest can generate IDs automatically, or an ids list/callable can customize them. Explicit per-row IDs make this example's failure reports stable and intentional.

IDs do not establish isolation or cause different resource lifetimes. Two differently named rows can still point to the same mutable object, as we will examine below.

**Try it:** change only the `partial-tail` expected value to two. Which case should fail, and will pytest still be able to report the other two separately?

**Answer:** the partial-tail case should fail with that ID. Without a fail-fast option, the two other items still have their own pass/fail reports. The edit changes the oracle, not the function's behavior; deliberately wrong expectations are a diagnostic experiment, not a fix.

## 2.4.2.3 Separate successful values from failure contracts

Our complete helper accepts exact built-in integers, rejects booleans, requires a nonnegative document count, and requires a positive batch size. Type errors are TypeError; invalid integer ranges are ValueError. These are illustrative application decisions, not automatic rules pytest supplies.

A normal result table should describe successful outputs. An invalid-input table should describe the required exception category and an intentional stable diagnostic fragment. This keeps each test body focused on one kind of outcome rather than containing a large conditional for every row.

The partial negative-test shape is:

```python
# Partial test fragment; batches_needed is defined later.
@pytest.mark.parametrize("count, size, error, message", [
    pytest.param(-1, 3, ValueError, "nonnegative", id="negative-count"),
    pytest.param(1, 0, ValueError, "positive", id="zero-size"),
])
def test_invalid(count, size, error, message):
    with pytest.raises(error, match=message):
        batches_needed(count, size)
```

The exception class is a value in the row, not a fixture name. `pytest.raises` verifies the failure rather than treating any exception as success. Its match argument is a regular-expression pattern applied to the diagnostic; use deliberate stable fragments, not incidental platform-dependent wording. A TypeError caused by a typo in the test should not pass a test expecting ValueError for a negative count.

Prefer cases that violate one condition at a time before testing combinations of invalid inputs. Otherwise the expected precedence of two simultaneous defects may be unclear. The implementation below checks both types before range arithmetic, and the negative table keeps the reason for each row explicit.

Also include a large integer case when exact arithmetic is part of the contract. Converting counts to floating-point just to round division can lose integer precision. A count of `2**53 + 1` with batch size one must return that same count; this exact expected value guards against unnecessary float conversion without pretending a few test cases prove all integer behavior.

## 2.4.2.4 Combine dimensions only when their combinations matter

If counts and batch sizes vary independently, stacked parametrize decorators can form a **Cartesian product**, every value of one dimension paired with every value of another:

```python
# Partial matrix declaration; the assertion is developed below.
@pytest.mark.parametrize("count", [0, 1, 4])
@pytest.mark.parametrize("size", [1, 3])
def test_matrix(count, size):
    required = batches_needed(count, size)
    assert required * size >= count
```

Three counts times two sizes produce six cases. A single table of `(count, size, expected)` rows instead defines exactly those rows; it does not independently combine the columns. Choose a product when the dimensions are genuinely independent, and explicit rows when only particular combinations are meaningful.

Products also multiply cost. Three clients, four storage modes, five sizes, and six failure points produce 360 combinations before adding any more dimensions. More combinations are not automatically more useful evidence. Keep important interaction and boundary cases explicit and inspect the collected count before paying for expensive setup.

Fixture parametrization creates another dimension. `@pytest.fixture(params=[1, 3])` asks pytest to provide a fixture instance for each listed value; the fixture reads it through `request.param`. Here request is pytest's FixtureRequest context, not an HTTP request. A test that also parametrizes six document counts will run twelve count/fixture combinations.

Fixture lifetime rules still apply. Function-scoped fixtures normally establish fresh mutable state for each test invocation, but a broad parametrized fixture can share a selected instance across tests using that fixture parameter. Scope does not mean the fixture executes once for every possible parameter value forever; pytest manages cached instances within that parametrization/lifetime model. Keep cleanup attached to each established resource.

A direct parameter with the same name as a fixture supplies that test's argument instead of running that fixture for the argument. It does not automatically become fixture configuration. The complete suite deliberately uses direct batch_size values in its explicit tables and the parametrized batch_size fixture in its independent matrix, so their collected counts differ for a reason.

## 2.4.2.5 Defer resource creation with indirect parameters

A decorator's argument list is evaluated while the test module is imported for collection. Calling a database constructor or writing a temporary file while building that list creates resources before ordinary fixture setup/teardown owns them. Even `--collect-only` can then trigger expensive or unsafe side effects.

Use lightweight descriptors in the table and let a fixture create the resource during setup. **Indirect parametrization** sends the selected value to the named fixture as request.param; the fixture's returned value is what reaches the test.

The flow for a file-backed count is:

```text
collection: row value 7, expected answer 3
                  |
                  v
setup: fixture writes a temporary JSON manifest for 7
                  |
                  v
test: receives Path, reads count, checks answer 3
```

With `indirect=["manifest_path"]`, only that named argument goes through its fixture; expected remains a direct test value. `indirect=True` instead applies the mechanism to all named arguments in that parametrization. Be precise when mixing resource descriptors and ordinary expected values.

The full fixture uses tmp_path, writes and closes the file through Path.write_text, and returns the Path. It does not need yield solely to look like a resource fixture: no open handle remains to close. Temporary-path retention still follows the fixture lesson's rules. A database connection or live client would need its own corresponding teardown.

### 2.4.2.5.1 Complete runnable project

Create this project in a fresh scratch directory. The helper uses exact integer quotient/remainder reasoning. The tests separately cover stated answers, failure categories, minimal capacity, and indirect setup.

```text
parametrize-demo/
+-- batch_plan.py
+-- pytest.ini
+-- tests/
    +-- conftest.py
    +-- test_batches.py
```

`batch_plan.py`:

```python file=batch_plan.py
def batches_needed(document_count, batch_size):
    if type(document_count) is not int or type(batch_size) is not int:
        raise TypeError("count and batch size must be integers")
    if document_count < 0:
        raise ValueError("count must be nonnegative")
    if batch_size <= 0:
        raise ValueError("batch size must be positive")
    full, remainder = divmod(document_count, batch_size)
    return full + int(remainder != 0)
```

`pytest.ini`:

```ini file=pytest.ini
[pytest]
testpaths = tests
addopts = -ra
empty_parameter_set_mark = fail_at_collect
```

`tests/conftest.py`:

```python file=tests/conftest.py
import json
import pytest


@pytest.fixture(params=[1, 3], ids=["size-one", "size-three"])
def batch_size(request):
    return request.param


@pytest.fixture
def manifest_path(request, tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"document_count": request.param}), encoding="utf-8")
    return path
```

`tests/test_batches.py`:

```python file=tests/test_batches.py
import json
import pytest

from batch_plan import batches_needed


@pytest.mark.parametrize("document_count, batch_size, expected", [
    pytest.param(0, 3, 0, id="empty"),
    pytest.param(1, 3, 1, id="smaller-than-batch"),
    pytest.param(3, 3, 1, id="exact-boundary"),
    pytest.param(4, 3, 2, id="one-over-boundary"),
    pytest.param(7, 3, 3, id="partial-tail"),
    pytest.param(2**53 + 1, 1, 2**53 + 1, id="large-exact-integer"),
])
def test_stated_answers(document_count, batch_size, expected):
    assert batches_needed(document_count, batch_size) == expected


@pytest.mark.parametrize("document_count, batch_size, error, message", [
    pytest.param(-1, 3, ValueError, "nonnegative", id="negative-count"),
    pytest.param(1, 0, ValueError, "positive", id="zero-size"),
    pytest.param(1, -1, ValueError, "positive", id="negative-size"),
    pytest.param(True, 3, TypeError, "integers", id="boolean-count"),
    pytest.param(1, False, TypeError, "integers", id="boolean-size"),
    pytest.param(None, 3, TypeError, "integers", id="missing-count"),
    pytest.param(1, 2.5, TypeError, "integers", id="fractional-size"),
    pytest.param("7", 3, TypeError, "integers", id="text-count"),
])
def test_invalid_values(document_count, batch_size, error, message):
    with pytest.raises(error, match=message):
        batches_needed(document_count, batch_size)


@pytest.mark.parametrize("document_count", [0, 1, 2, 3, 4, 7],
                         ids=["zero", "one", "two", "three", "four", "seven"])
def test_capacity_is_sufficient_and_minimal(document_count, batch_size):
    required = batches_needed(document_count, batch_size)
    assert required * batch_size >= document_count
    if document_count == 0:
        assert required == 0
    else:
        assert (required - 1) * batch_size < document_count


@pytest.mark.parametrize("manifest_path, expected", [
    pytest.param(0, 0, id="empty-manifest"),
    pytest.param(7, 3, id="partial-manifest"),
], indirect=["manifest_path"])
def test_count_from_manifest(manifest_path, expected):
    count = json.loads(manifest_path.read_text(encoding="utf-8"))["document_count"]
    assert batches_needed(count, 3) == expected
```

The minimal-capacity test checks a different statement from simply repeating the implementation expression. The chosen number of batches must have enough slots, while one fewer must be insufficient for nonzero input. Each inequality connects to the capacity contract developed at the start of the lesson. These are finite examples of that invariant, not an exhaustive proof.

There are six direct answer cases, eight invalid-input cases, twelve count/fixture matrix cases, and two indirect-file cases: 28 collected items. Direct batch_size parameters in the first two tables do not multiply by the fixture's two values. The matrix does request that fixture, so its six counts do multiply by two.

Run and inspect collection from the project root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest --collect-only -q
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q 'tests/test_batches.py::test_stated_answers[one-over-boundary]'
```

Expect 28 collected items, 28 passes, and one pass for the selected node. The setting disables unrelated plugin auto-loading; this synchronous project uses pytest's built-ins and local conftest. Future plugin-dependent lessons must configure their required plugins explicitly.

## 2.4.2.6 Parameter values are not automatically fresh copies

pytest passes parameter values as supplied; it does not deep-copy a list or dictionary for every case. Distinct rows can reference one shared object. Mutating it in one invocation changes what another invocation sees. A function-scoped fixture does not make an already shared parameter object private unless its setup deliberately constructs independent state.

Prefer immutable descriptions and create local mutable state when the operation requires mutation. This independent module, `test_local_labels.py`, runs two cases without sharing a list:

```python
import pytest


@pytest.mark.parametrize("initial", [(), ("urgent",)], ids=["empty", "prelabelled"])
def test_add_local_label(initial):
    labels = list(initial)
    labels.append("processed")
    assert labels == [*initial, "processed"]
    assert isinstance(initial, tuple)
```

`list(initial)` constructs a new outer list for this invocation. This is sufficient because the initial elements are immutable strings. It is not a deep-copy strategy for arbitrary nested dictionaries or shared clients. The copying lesson in [2.1.2](QA-2.1.2-shallow-copy-vs-deepcopy.md#topic-2-1-2) explains that wider object-graph boundary.

The appendix deliberately passes the same dictionary twice and confirms that the second invocation fails its fresh-state assertion. The purpose is to verify the sharing mechanism, not to endorse an order-dependent suite or repair it by arranging cases in a preferred order.

**Try it:** replace initial tuples with two references to one dictionary whose labels entry is a list. Does assigning a different case ID create independent nested lists?

**Answer:** no. IDs label reports; they do not allocate data. Construct independent scenario state through a suitable factory/copy policy or keep immutable descriptors and let each fixture build its owned objects.

## 2.4.2.7 Make missing coverage and expected failures visible

A dynamically generated empty case list can quietly remove intended coverage. pytest's empty-parameter behavior is configurable; its default handling does not mean the absent cases successfully exercised the contract. This example chooses `empty_parameter_set_mark = fail_at_collect` so an empty required table stops collection instead of looking like a successful check. That is an explicit project policy, not the only valid choice for every optional platform case.

Do not make network calls or rely on unstable remote state simply to discover cases during collection. Store controlled descriptors, validate required data sources, and distinguish “no applicable cases” from “test input discovery broke.” A huge or unbounded generator of case values also does not turn collection into a bounded streaming test executor.

Per-case marks belong on pytest.param when one row needs different treatment. A **skip** means the case is not executed under the stated condition. **XFAIL** records an expected failure for a documented unresolved limitation; **XPASS** means it unexpectedly passed. With `xfail(strict=True)`, XPASS fails the run so the stale expectation is visible. An expected-failure marker is not a passing test and should not be used to hide an inconvenient defect without an explicit reason.

The appendix's strict-XPASS case is an intentionally constructed framework experiment, not a claim that this batching helper has a known bug. The real 28-case suite has no skips or expected failures. In a real suite, tie exceptions to a specific supported condition or tracked defect and review them when behavior changes.

**Independent exercise:** you have a manifest with five document counts, three independently supported batch sizes, and two storage backends. Only one backend supports one of the file formats. Should you blindly produce every combination and mark most invalid cases as expected failures?

**Solution:** first separate independent dimensions from compatibility constraints. The count/size capacity contract may deserve its full 15-case product. Backend/file-format support should be represented by valid combinations plus explicit tests of unsupported-input behavior, or justified skips where execution truly does not apply. Expected failure should describe an unresolved defect, not an ordinary unsupported configuration. Inspect the collected node list so the intended coverage is auditable.

A useful parameter table is a compact argument about the behavior you need, with every row carrying a reason. Separate execution makes failures easier to locate; deliberate inputs, state ownership, and trustworthy oracles make those failures meaningful.

## 2.4.2.8 Appendix: verify collection, aliasing, and reporting rules

Save as `verify_parametrization.py` in the complete project's root, outside tests. Run `.venv/bin/python verify_parametrization.py`. It creates isolated inner pytest projects and checks their exact intended exit categories. Failing inner runs are successful verification only when their expected diagnostics appear; the real batching suite must pass normally.

The four probes check that indirect resources are not created by collect-only, shared mutable values remain shared, empty required tables fail collection, and strict unexpected success fails the run. They do not establish behavior for every third-party collection plugin.

```python file=verify_parametrization.py
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

INDIRECT = '''import os
from pathlib import Path
import pytest

@pytest.fixture
def resource(request):
    Path(os.environ["SETUP_MARKER"]).write_text("created", encoding="utf-8")
    return request.param

@pytest.mark.parametrize("resource", [7], indirect=True)
def test_value(resource):
    assert resource == 7
'''

ALIASED = '''import pytest
shared = {"labels": []}
@pytest.mark.parametrize("payload", [shared, shared], ids=["first", "second"])
def test_starts_empty(payload):
    assert payload["labels"] == []
    payload["labels"].append("used")
'''

EMPTY = '''import pytest
@pytest.mark.parametrize("value", [])
def test_required_value(value):
    assert value
'''

STRICT = '''import pytest
@pytest.mark.parametrize("value", [pytest.param(1, id="unexpected-pass", marks=
    pytest.mark.xfail(strict=True, reason="intentional framework probe"))])
def test_known_result(value):
    assert value == 1
'''


def make_case(root, name, source, *, configuration=""):
    case = root / name
    case.mkdir()
    (case / "test_probe.py").write_text(source, encoding="utf-8")
    (case / "pytest.ini").write_text("[pytest]\n" + configuration, encoding="utf-8")
    return case


def run(case, expected_code, expected_text, *, collect=False):
    environment = os.environ.copy()
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    environment["SETUP_MARKER"] = str(case / "setup.txt")
    command = [sys.executable, "-m", "pytest", "-q", "test_probe.py"]
    if collect:
        command.append("--collect-only")
    result = subprocess.run(command, cwd=case, env=environment,
                            text=True, capture_output=True, check=False)
    output = result.stdout + result.stderr
    assert result.returncode == expected_code, output
    assert expected_text in output, output


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        root = Path(directory)
        indirect = make_case(root, "indirect", INDIRECT)
        run(indirect, 0, "1 test collected", collect=True)
        assert not (indirect / "setup.txt").exists()
        run(indirect, 0, "1 passed")
        assert (indirect / "setup.txt").read_text() == "created"
        aliased = make_case(root, "aliased", ALIASED)
        run(aliased, 1, "1 failed, 1 passed")
        empty = make_case(root, "empty", EMPTY,
                          configuration="empty_parameter_set_mark = fail_at_collect\n")
        run(empty, 2, "Empty parameter set")
        strict = make_case(root, "strict", STRICT)
        run(strict, 1, "XPASS(strict)")
    print("4 parametrization probes passed")
```

## Sources

- pytest maintainers, [pytest 9.0: How to parametrize fixtures and test functions](https://docs.pytest.org/en/9.0.x/how-to/parametrize.html). Supports collected cases, direct tables, stacked dimensions, per-case marks, mutable values passed without copying, and configurable empty sets.
- pytest maintainers, [pytest 9.0: Parametrizing tests examples](https://docs.pytest.org/en/9.0.x/example/parametrize.html). Supports IDs, fixture parameters, indirect setup, and applying indirect to selected arguments while keeping other values direct.
- pytest maintainers, [pytest 9.0 API: parametrize](https://docs.pytest.org/en/9.0.x/reference/reference.html#pytest-mark-parametrize). Defines parameter values, IDs, indirect/scope options, and associated configuration. Collection counts are additionally checked against the executed example.
- pytest maintainers, [pytest 9.0: Skip and xfail](https://docs.pytest.org/en/9.0.x/how-to/skipping.html). Supports distinct skip/expected-failure outcomes, per-case marking, and strict unexpected-pass behavior.
- Python Software Foundation, [Python 3.13: divmod](https://docs.python.org/3.13/library/functions.html#divmod) and [Floating-Point Arithmetic: Issues and Limitations](https://docs.python.org/3.13/tutorial/floatingpoint.html). Support integer quotient/remainder semantics and the qualification about converting exact integer counts to floating-point; batching expectations follow the worked capacity contract.

Verification: executed with CPython 3.13.11 and pytest 9.0.2 with unrelated plugin auto-loading disabled. The two independent guided modules passed 3 and 2 cases. The complete project collected and passed 28 cases; selection of the one-over-boundary case passed independently. All four appendix probes passed, including checks of intentionally failing inner runs. Primary source links, local links and anchors, numbering, and ASCII diagram widths were checked. Third-party collection plugins, distributed execution, and real external services were not tested.

Verified on: 2026-12-10
