<a id="topic-2-1-18"></a>

# 2.1.18 Packaging

A revision-checking utility works when its author runs it from the repository. A colleague installs the release and gets an import error. After that is fixed, the command starts but cannot find its policy text. The Python calculation was correct; the delivered program was incomplete.

Packaging makes the boundary between a working source tree and an installable product explicit. We will build a small command, inspect what was shipped, and run it where the source tree cannot rescue a broken installation.

**Scope:** [2.1.18 Packaging](README.md#topic-2-1-18): modules and import packages, distribution metadata, source layout, build tools, dependencies, editable installation, wheels and source distributions, entry points, package resources, and artifact verification. This is one study-unit page, not a deployment or public-release tutorial. The example is hypothetical.

**Prerequisites:** functions, imports, files, and the distinction between validation and handling failures from [2.1.17 Exceptions](QA-2.1.17-exceptions.md#topic-2-1-17). Basic import organization also appears in [Python 11.5 Packages and `__init__.py`](../python/p1c11.5-packages-and-init.md). We develop the packaging vocabulary here before using it.

**Setup:** CPython 3.13 on Linux or another POSIX shell; commands use `bin/python`. Windows virtual environments use `Scripts\python.exe` and different shell syntax. The worked project has no third-party runtime dependencies. Build-tool versions are deliberately fixed at `build==1.3.0` and `hatchling==1.27.0` for this experiment; they are not claims about the newest releases. Network access is needed to obtain build tools and their dependencies. All environments and project files below belong in a fresh scratch directory, separate from this textbook repository. No upload is required.

## 2.1.18.1 Separate the names that Python and installers understand

Suppose `core.py` defines a revision parser. A Python source file is a **module**: an importable unit of code. A directory containing `__init__.py` forms a **regular import package**, which can contain modules and other packages. Importing a regular package executes its initialization code; keep that file small so importing a utility does not unexpectedly start its command.

A **distribution** is the project an installer installs, including its metadata and delivered files. It can supply several import packages, a command, and non-Python resources. Its installation name need not equal its import name.

Our project deliberately uses three names:

| Purpose | Name in this lesson | Where it is used |
| --- | --- | --- |
| Distribution | `revision-tools-demo` | Installation and distribution metadata |
| Import package | `revision_tool` | `import revision_tool` |
| Installed command | `revision-check` | Shell invocation |

The hyphenated distribution name is not a valid identifier for an ordinary import statement. Replacing hyphens with underscores is not a general method for discovering a project's import interface; inspect its documentation and files instead. A successful installation therefore does not prove that an arbitrary similarly spelled import will work.

A **virtual environment** gives a Python interpreter its own installed-package directory. We will use one environment for development/building and another for release testing. It isolates installed Python packages by default; it is not a sandbox for untrusted build code, a separate operating system, or a replacement for selecting the correct interpreter. Explicit `environment/bin/python -m pip` calls make that selection visible without relying on shell activation.

Namespace packages can combine portions from different locations without an ordinary shared `__init__.py`. That is useful for some extensible namespaces, but this one-owner utility needs only a regular package. Avoid adding that complexity before it solves a real organizational problem.

## 2.1.18.2 Make accidental source imports harder

An obvious first layout puts the package next to the README. Running Python in that directory can make the local package importable even if installation omitted it. The source checkout then hides the defect.

Instead, place importable code under `src`. This **source layout** separates the repository root from the import root:

```text
revision-demo/
+-- pyproject.toml
+-- README.md
+-- src/
|   +-- revision_tool/
|       +-- __init__.py
|       +-- core.py
|       +-- cli.py
|       +-- __main__.py
|       +-- policy.txt
+-- tests/
    +-- test_revision_tool.py
```

Here `src` is a container, not part of the public import name. We want `revision_tool.core`, not `src.revision_tool.core`. An installed distribution will make the correct package location available to Python.

For a controlled experiment, assume a clean virtual environment, no customized import paths, and a working directory containing this tree. Before installation, `python -I -c 'import revision_tool'` should fail with `ModuleNotFoundError`. The `-I` option uses Python's isolated mode: among other changes, it excludes the current directory and ignores `PYTHONPATH`. It still permits the interpreter's installed packages. This gives us a useful test boundary, not an execution sandbox.

The source layout alone cannot stop every import mistake. A stale editable installation or a manually configured path can still expose the checkout. Later we will use both a fresh interpreter environment and a directory outside the project.

## 2.1.18.3 Construct the small behavior before describing its delivery

Our command accepts one text argument. Input `0002` should print `2`; `0`, `1_000`, and an Arabic numeral should be rejected. This command consumes already-decoded text, unlike the byte-oriented file loader in 2.1.17. The deliberately narrow contract accepts one to seven ASCII digits representing a value from one through 1,000,000. It accepts leading zeroes within that length; it does not strip whitespace.

The first decision is lexical: are all characters permitted? Only after that should integer conversion determine the value. Otherwise `int` would accept syntax outside our chosen input format. This independently runnable guided fragment establishes that boundary:

```python
def parse_revision(text):
    if not 1 <= len(text) <= 7:
        raise ValueError("revision needs one to seven ASCII digits")
    if any(character not in "0123456789" for character in text):
        raise ValueError("revision needs one to seven ASCII digits")
    value = int(text)
    if not 1 <= value <= 1_000_000:
        raise ValueError("revision must be between 1 and 1000000")
    return value

assert parse_revision("0002") == 2
try:
    parse_revision("1_000")
except ValueError as error:
    assert "ASCII digits" in str(error)
else:
    raise AssertionError("underscores were accepted")
```

For `0002`, the length is four, each character passes, conversion produces two, and the range check succeeds. For `1_000`, the underscore fails before conversion. For `0`, the character check succeeds but the range check fails. These are different decisions even though both rejected inputs produce ValueError.

Now expose that behavior through a command-line interface. Python's `argparse` library reads command arguments and presents usage errors. Its `parse_args` returns an object whose named attributes hold the parsed values. We will accept an optional argument list in `main(argv=None)` so tests can supply arguments directly; None asks argparse to use the process's actual command arguments.

The command's description comes from `policy.txt`. Reading `open("policy.txt")` would ask for a file relative to the caller's working directory. That would work accidentally in one directory and fail elsewhere. Instead, `importlib.resources.files("revision_tool")` locates resources associated with the installed package. Calling `joinpath` selects its policy resource, and `read_text` decodes the content. This interface does not require us to assume a resource always has an ordinary filesystem path.

The following fragment shows the intended control flow; it is partial code until combined with the imports and functions in the complete project below:

```python
# Partial fragment from main; not a standalone program.
args = parser.parse_args(argv)
try:
    value = parse_revision(args.revision)
except ValueError as error:
    parser.error(str(error))
print(value)
return 0
```

With `0002`, `args.revision` is the string `0002`, the parser returns integer two, and the command prints it. With `0`, ValueError crosses the narrow validation boundary and `parser.error` prints a usage message and exits with status two. It does not return to the print. We catch only the value-validation failure; a missing resource is a packaging defect and must remain visible rather than becoming “invalid revision.”

An **exit status** is the integer a command reports to its parent process. Here zero means successful validation; argparse's status two means a command-usage error. We do not assert that every external program uses those same meanings.

**Try it:** if the user runs the command from `/tmp`, where should the policy description come from? Would putting `policy.txt` next to the repository README solve the installed command's problem?

**Answer:** it must come from the installed package's resources. A repository-root file is not automatically shipped or installed alongside that package. Both resource lookup and build-file selection must be correct.

## 2.1.18.4 Give the builder an explicit contract

A build needs two participants. A **build frontend** coordinates the operation; we use the `build` command-line tool. A **build backend** implements project-specific artifact construction; we use Hatchling. The frontend asks the backend to build according to the metadata and file-selection rules in `pyproject.toml`.

TOML is a configuration format with named tables such as `[project]`, key/value assignments, and arrays. This guided fragment declares only the build contract; the complete configuration appears in the next section:

```toml
[build-system]
requires = ["hatchling==1.27.0"]
build-backend = "hatchling.build"
```

`requires` names packages needed to run the build backend. It does not declare what an installed revision checker needs at runtime. The backend string names the Python module providing the build interface.

A separate `[project]` table declares the distribution name, version, supported Python versions, description, and runtime dependencies. We set `dependencies = []` because the implementation uses only Python's standard library. `requires-python = ">=3.13"` restricts the interpreter versions an installer may choose; it does not install Python or prove compatibility with every future Python release. This experiment tests 3.13.11 only.

A command needs one more mapping: `[project.scripts]` associates `revision-check` with `revision_tool.cli:main`. The colon separates a module from an object inside that module. Installation creates a command wrapper that invokes that callable; it does not mean that merely importing `revision_tool` runs the command. For `python -m revision_tool`, we separately provide `__main__.py`.

Finally, Hatchling's wheel configuration selects `src/revision_tool` and removes the `src` prefix from delivered paths. The source-distribution configuration explicitly selects source, tests, and metadata. We will inspect both products rather than infer correctness from a green build message.

### 2.1.18.4.1 Keep dependency roles distinct

A **runtime dependency** is needed by installed application code. A **build dependency** is needed to construct artifacts. A **development dependency** is needed for work such as testing or linting. A library's optional **extra** declares an additional installable feature's dependencies, not merely every tool its maintainers use.

For a hypothetical library, a runtime requirement such as `some-client>=2,<3` permits compatible candidates within the stated interval. A deployment needs a concrete resolved environment, including indirect dependencies: packages required by other packages. The range is a compatibility statement, not a lock of that environment. The actual project below intentionally has no such client dependency.

A **lock file** records a tool's selected dependency solution for its supported targets. A requirements file can also record exact selections, but merely writing down top-level versions leaves indirect selections open. Hash checking can verify that downloaded files match expected bytes; it cannot establish that those bytes are trustworthy or compatible. Build tools have indirect dependencies too: fixing the frontend and backend versions in this lesson does not fully lock every build input.

Do not add a runtime dependency just because its name appears in an import: standard-library imports need no separately installed project. Conversely, if an optional code path imports a third-party client, decide how users obtain that feature instead of depending on whatever happens to be installed on a developer's machine.

## 2.1.18.5 Complete runnable project

Create a fresh `revision-demo` directory and save the following files with these exact paths. These blocks replace the guided fragments; they are the complete implementation. The focused tests appear in the appendix and should also be saved before building.

`pyproject.toml`:

```toml file=pyproject.toml
[build-system]
requires = ["hatchling==1.27.0"]
build-backend = "hatchling.build"

[project]
name = "revision-tools-demo"
version = "0.1.0"
description = "A small revision argument checker for packaging practice"
readme = "README.md"
requires-python = ">=3.13"
dependencies = []

[project.scripts]
revision-check = "revision_tool.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/revision_tool"]

[tool.hatch.build.targets.sdist]
include = ["/src", "/tests", "/pyproject.toml", "/README.md"]
```

`README.md` inside the example project:

```markdown file=README.md
# Revision tools demo

Educational example. Validate one ASCII decimal revision argument.
No public release is performed by this exercise.
```

`src/revision_tool/__init__.py`:

```python file=src/revision_tool/__init__.py
"""Revision argument utilities; importing does not run the command."""
```

`src/revision_tool/core.py`:

```python file=src/revision_tool/core.py
def parse_revision(text: str) -> int:
    if not 1 <= len(text) <= 7:
        raise ValueError("revision needs one to seven ASCII digits")
    if any(character not in "0123456789" for character in text):
        raise ValueError("revision needs one to seven ASCII digits")
    value = int(text)
    if not 1 <= value <= 1_000_000:
        raise ValueError("revision must be between 1 and 1000000")
    return value
```

`src/revision_tool/policy.txt`, with a final newline:

```text file=src/revision_tool/policy.txt
Accept one to seven ASCII digits with value 1 through 1000000.
```

`src/revision_tool/cli.py`:

```python file=src/revision_tool/cli.py
import argparse
from importlib.resources import files

from .core import parse_revision


def main(argv=None) -> int:
    description = (
        files("revision_tool")
        .joinpath("policy.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("revision")
    args = parser.parse_args(argv)
    try:
        value = parse_revision(args.revision)
    except ValueError as error:
        parser.error(str(error))
    print(value)
    return 0
```

`src/revision_tool/__main__.py`:

```python file=src/revision_tool/__main__.py
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

The relative import `.core` means the core module within the same package. The `__name__` guard runs the command when the module is executed as the program, while an ordinary import avoids executing that guarded call. `SystemExit` communicates the return status to the process, as distinguished from ordinary application failures in 2.1.17.

There is no version string copied into several Python files. Distribution metadata owns `0.1.0`; installed code or tooling can query that value through `importlib.metadata.version("revision-tools-demo")`. Metadata lookup uses the distribution name, not the import-package name.

### 2.1.18.5.1 Install for development, then build

Run these commands from the example project root after saving the appendix test file. `.build-env` is a disposable environment inside the example, not a repository dependency change.

```bash
python3 -m venv .build-env
.build-env/bin/python -m pip install build==1.3.0 hatchling==1.27.0
.build-env/bin/python -m pip install -e .
.build-env/bin/python -I -m unittest discover -s tests -v
.build-env/bin/revision-check 0002
.build-env/bin/python -I -m revision_tool 0002
.build-env/bin/python -m build
```

Both command forms should print `2`. All seven tests should pass. Leave build isolation enabled for the editable installation: a backend can request additional build requirements for that operation. Hatchling 1.27.0 uses the `editables` package for this editable build. Merely installing Hatchling does not provide every requirement needed by every backend operation. Disabling isolation transfers responsibility for those requirements to the caller; it is not a general cure for dependency errors.

An **editable installation** connects the installed project to its development source. With this pure-Python example, editing `core.py` can affect the next invocation without reinstalling it. Changing metadata or command mappings requires reinstalling; compiled extensions introduce additional build requirements. Editable behavior depends on the backend, so it is development convenience rather than proof of release correctness.

The final `build` command uses its normal isolated-build workflow. It creates a **source distribution**, an archive of source and build inputs, and then builds a wheel from that source distribution. This second step matters: a wheel built only from the checkout can succeed while an incomplete source distribution cannot reproduce it.

A **wheel** is an installation-ready archive containing code, resources, and distribution metadata. It does not require running the project's build backend during its installation. That does not make installed code safe to execute. A source distribution can require build-time code execution to produce its installable wheel.

For this project the expected artifacts are:

```text
source tree -> backend -> source archive
source archive -> backend -> wheel
wheel -> installer -> installed package and command
```

The observed filenames should be `revision_tools_demo-0.1.0.tar.gz` and `revision_tools_demo-0.1.0-py3-none-any.whl`. In the wheel name, `py3` is the Python compatibility tag, `none` indicates no required Python binary-interface tag, and `any` indicates no specific platform tag. Those tags do not override the `Requires-Python` metadata or certify that all Python 3 versions pass our tests.

## 2.1.18.6 Inspect the product, then leave the checkout behind

A successful build proves that the builder produced artifacts. It does not prove that the wheel contains every required resource or that its installed command works. Save the inspection script below as `inspect_artifacts.py` in the example root and run it with the build environment's Python.

```python file=inspect_artifacts.py
from pathlib import Path
import tarfile
import zipfile

root = Path(__file__).resolve().parent
wheel = root / "dist/revision_tools_demo-0.1.0-py3-none-any.whl"
source = root / "dist/revision_tools_demo-0.1.0.tar.gz"
with zipfile.ZipFile(wheel) as archive:
    names = set(archive.namelist())
    assert "revision_tool/core.py" in names
    assert "revision_tool/policy.txt" in names
    assert not any(name.startswith("src/") for name in names)
    metadata_name = next(name for name in names if name.endswith(".dist-info/METADATA"))
    metadata = archive.read(metadata_name).decode("utf-8")
    assert "Name: revision-tools-demo\n" in metadata
    assert "Version: 0.1.0\n" in metadata
    assert "Requires-Python: >=3.13\n" in metadata
    entries_name = next(name for name in names if name.endswith(".dist-info/entry_points.txt"))
    assert "revision-check = revision_tool.cli:main" in archive.read(entries_name).decode()
with tarfile.open(source) as archive:
    names = set(archive.getnames())
    prefix = "revision_tools_demo-0.1.0/"
    assert prefix + "src/revision_tool/policy.txt" in names
    assert prefix + "tests/test_revision_tool.py" in names
    assert prefix + "pyproject.toml" in names
print("artifact contents OK")
```

A wheel stores installed metadata in a `.dist-info` directory. Here we inspect its declared interpreter constraint and command mapping alongside the actual package files. The `src` prefix must be gone. In the source archive it must remain, because the backend expects that layout when rebuilding. Opening these archives to inspect names does not extract their contents or run their code.

Now install the wheel into a fresh environment and run from another directory. This block continues in the same POSIX shell; `project_dir` captures the example's absolute path before changing directories. The local wheel has no runtime dependencies, so the installation can explicitly avoid contacting an index.

```bash
.build-env/bin/python inspect_artifacts.py
project_dir="$PWD"
python3 -m venv .release-env
.release-env/bin/python -m pip install --no-index --no-deps dist/*.whl
outside_dir=$(mktemp -d)
cd "$outside_dir"
"$project_dir/.release-env/bin/python" -I -m unittest discover -s "$project_dir/tests" -v
"$project_dir/.release-env/bin/revision-check" 0002
"$project_dir/.release-env/bin/python" -I -m revision_tool 0002
"$project_dir/.release-env/bin/python" -I -c 'import revision_tool; print(revision_tool.__file__)'
"$project_dir/.release-env/bin/python" -I -c 'from importlib.metadata import version; print(version("revision-tools-demo"))'
"$project_dir/.release-env/bin/python" -m pip check
cd "$project_dir"
```

The tests should pass, both command forms should print `2`, the module path should point inside `.release-env`, and the metadata version should be `0.1.0`. `pip check` should report no broken requirements. Its scope is declared dependency consistency; it does not execute every feature, inspect all system libraries, or establish security.

Using `dist/*.whl` assumes this fresh project's dist directory contains exactly this release's single wheel. In an automated release, select the intended artifact explicitly rather than allowing accumulated files to determine what gets installed. `--no-deps` is valid here because we deliberately declared none; copying it into a dependency-bearing application could create a broken environment.

The tests live in the checkout but import only the installed package. Isolated mode and an outside working directory prevent the project root from becoming an accidental import fallback. The separate environment also prevents the earlier editable install from satisfying imports. This tests the delivery boundary that a source-only test misses.

**Predict a failure:** remove `policy.txt` before building a new artifact. Which checks should expose the defect even if `core.py` still imports?

**Explanation:** the archive-content check detects the omitted resource. Installed CLI and help tests also fail when resource reading attempts to construct the parser. A test that calls only `parse_revision` would miss the delivery defect.

## 2.1.18.7 Defend the boundary in a real backend project

Our exercise has one small package and no third-party runtime graph. A backend with model clients, database drivers, or native extensions has additional delivery constraints. A wheel containing compiled code can depend on a particular interpreter binary interface, operating system, or architecture. Building on a developer laptop is not evidence that the result will install or run on the deployment target. Test the artifact on supported targets; the `py3-none-any` observation belongs to this pure-Python example.

Configuration is another boundary. A packaged policy description is versioned application content. Credentials and per-environment connection strings are deployment inputs, not resources to bake into a wheel. Inspect distribution contents for accidental inclusion of local files before sharing an artifact. Build isolation separates build dependencies from the invoking environment; it does not prevent a malicious backend from reading accessible files or contacting the network.

A useful diagnostic order follows the failure's location. If installation fails, inspect interpreter constraints, dependency resolution, and artifact compatibility. If imports fail, check the interpreter, installed distribution, selected files, and possible local name shadowing. If only the command fails, inspect entry-point metadata and the environment's generated wrapper. If resource access fails, compare the archive contents with the package-relative lookup. Rebuilding until something changes does not identify which boundary was broken.

Publishing adds ownership of the distribution name, authentication, licensing, release provenance, and a recovery policy for bad versions. This lesson does not publish `revision-tools-demo` or assert that its illustrative name is available. An internal service may deliver the wheel inside a container image rather than publish it to a public index; the artifact and interpreter still need to agree. A container, an environment lock, and a wheel solve different parts of delivery.

**Independent exercise:** a teammate tests an editable install, records only the top-level runtime dependency versions, and proposes sending that environment's directory to production. Identify three missing pieces of evidence.

**Solution:** first, an editable install may still depend on the source checkout; install and test the built wheel separately. Second, top-level versions do not capture indirect dependencies and target constraints; resolve and record the full intended deployment environment using an appropriate locking workflow. Third, a virtual environment is not a generally portable release archive; reconstruct the target environment from controlled inputs and test its actual interpreter and artifacts. Passing `pip check` is useful but cannot substitute for those behavioral checks.

The deliverable is the program another environment can install and run, not the directory in which its author happened to succeed. Packaging becomes reliable when source, metadata, resources, and interpreter assumptions are tested together at that boundary.

## 2.1.18.8 Appendix: focused behavior and installed-resource tests

Save this file before running the build commands. The same seven tests run once against the editable install and again against the installed wheel. Subprocess checks exercise the package entry path with isolated mode; direct `main` checks capture output and the specific usage-error status.

`tests/test_revision_tool.py`:

```python file=tests/test_revision_tool.py
from contextlib import redirect_stderr, redirect_stdout
from importlib.resources import files
from io import StringIO
import subprocess
import sys
import unittest

from revision_tool.cli import main
from revision_tool.core import parse_revision


class RevisionToolTests(unittest.TestCase):
    def test_valid_values(self):
        for text, expected in [("1", 1), ("0002", 2), ("1000000", 1000000)]:
            with self.subTest(text=text):
                self.assertEqual(parse_revision(text), expected)

    def test_invalid_values(self):
        for text in ["", "0", "1000001", "00000001", " 2", "2 ", "1_000", "١"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_revision(text)

    def test_policy_resource(self):
        text = files("revision_tool").joinpath("policy.txt").read_text(encoding="utf-8")
        self.assertEqual(text, "Accept one to seven ASCII digits with value 1 through 1000000.\n")

    def test_main_success(self):
        output = StringIO()
        with redirect_stdout(output):
            status = main(["0002"])
        self.assertEqual(status, 0)
        self.assertEqual(output.getvalue(), "2\n")

    def test_main_rejects_zero(self):
        errors = StringIO()
        with redirect_stderr(errors), self.assertRaises(SystemExit) as caught:
            main(["0"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("between 1 and 1000000", errors.getvalue())

    def test_module_entry(self):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "revision_tool", "0002"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(result.stdout, "2\n")
        self.assertEqual(result.stderr, "")

    def test_help_reads_installed_resource(self):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "revision_tool", "--help"],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("Accept one to seven ASCII digits", result.stdout)


if __name__ == "__main__":
    unittest.main()
```

## Sources

- Python Packaging Authority, [Distribution package vs. import package](https://packaging.python.org/en/latest/discussions/distribution-package-vs-import-package/) and [src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/). Support naming distinctions and the source-layout motivation.
- Python Packaging Authority, [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/). Defines project metadata, build requirements, interpreter constraints, runtime dependencies, extras, and script mappings. The example's package name and validation policy are illustrative.
- Hatch maintainers, [Build configuration at Hatchling v1.27.0](https://raw.githubusercontent.com/pypa/hatch/hatchling-v1.27.0/docs/config/build.md). Supports target-specific selection, package-path rewriting, and inclusion rules for the tested backend version. Its [versioned build-hook implementation](https://raw.githubusercontent.com/pypa/hatch/hatchling-v1.27.0/backend/src/hatchling/build.py) confirms the extra editable-build requirement.
- Python Packaging Authority, [build 1.3.0 usage documentation](https://raw.githubusercontent.com/pypa/build/1.3.0/docs/index.rst). Supports the frontend and isolated builds; the [1.3.0 command implementation](https://raw.githubusercontent.com/pypa/build/1.3.0/src/build/__main__.py) defines the default source-distribution-to-wheel workflow.
- Python Packaging Authority, [Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/). Defines wheel archives, compatibility-tag positions, metadata, and installation layout.
- pip maintainers, [Local project installs](https://pip.pypa.io/en/stable/topics/local-project-installs/) and [Repeatable Installs](https://pip.pypa.io/en/stable/topics/repeatable-installs/). Support regular/editable differences, reinstallation boundaries, dependency pinning, and hash-checking limits. Live documentation is distinct from the pip version recorded in verification.
- Python Software Foundation, [Python 3.13: importlib.resources](https://docs.python.org/3.13/library/importlib.resources.html), [venv](https://docs.python.org/3.13/library/venv.html), and [Command line and environment](https://docs.python.org/3.13/using/cmdline.html#cmdoption-I). Support package-relative resources, environment isolation and portability limits, and isolated-mode behavior. The same version's [argparse error documentation](https://docs.python.org/3.13/library/argparse.html#argparse.ArgumentParser.error) and [distribution version lookup](https://docs.python.org/3.13/library/importlib.metadata.html#distribution-versions) support command-usage errors and metadata queries.

Verification: the guided parser check, editable installation, all seven tests against that installation, isolated source-distribution-to-wheel build, archive inspection, and all seven tests against a fresh wheel installation passed on Linux with CPython 3.13.11, pip 25.3, build 1.3.0, and Hatchling 1.27.0. Installed command/module success, command rejection with status two, quiet ordinary import, pre-install import failure, installed version/path, and pip dependency consistency were also checked. Release checks ran outside the checkout. All 15 primary-source links returned HTTP 200; source fragments, local links, numbering, ASCII diagram widths, and whitespace were checked. README links all 51 QA files; study checkboxes and earlier lessons are unchanged. No unresolved verification gaps remain within this Linux/Python 3.13 example. Other platforms, native extensions, public publication, security provenance, and a fully locked build dependency graph were not tested or claimed.

Verified on: 2026-12-10
