<a id="topic-2-5-1"></a>

# 2.5.1 Project structure and dependency boundaries

A summary helper starts as one function. Then it imports the web application's settings to find a document file, and imports a model client to generate text. The web application imports the helper for its route. Soon a command-line script cannot reuse the summary behavior without initializing the web application, and a unit test needs credentials just to import the module.

Moving these files into folders named services and utils does not remove those dependencies. We need to decide which code knows about which other code, and where real objects are constructed. A useful project structure makes those decisions visible and testable.

**Scope:** [2.5.1 Project structure and dependency boundaries](README.md#topic-2-5-1): cohesive modules, import direction, consumer-owned interfaces, dependency injection, composition, entry points, import effects, source layout, and architecture checks. Environment reproducibility, configuration/logging, and resource lifecycles belong to [2.5.2](README.md#topic-2-5-2) through [2.5.5](README.md#topic-2-5-5).

**Prerequisites:** [2.1.18 Packaging](QA-2.1.18-packaging.md#topic-2-1-18), [2.4.3 Mocking](QA-2.4.3-mocking.md#topic-2-4-3), and [2.4.5 Unit vs integration tests](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5). We reuse packaging mechanics and test boundaries rather than reteaching them. All engineering scenarios are hypothetical.

**Setup:** CPython 3.13.11, pytest 9.0.2, build 1.3.0, and hatchling 1.27.0 on Linux. The example has no third-party runtime dependencies. Use a fresh scratch project; build-tool installation needs network access. No provider credentials, model inference, database, or web server is used.

## 2.5.1.1 Find the decisions that change for different reasons

Suppose the behavior is: find a document by key, reject missing or blank input, ask a generator for a short result, and return that result. A command-line interface and an HTTP handler should be able to invoke the same behavior. Replacing a document file with a database should not require rewriting the input policy.

A **module** is an importable unit of Python code. A **dependency** exists when one piece of code needs another's interface or behavior. A **boundary** is a deliberate separation of responsibilities and allowed knowledge. **Cohesion** describes how strongly a module's contents serve one purpose; **coupling** describes how much one part relies on details of another.

In our first design, summary.py reads a global path, decodes JSON, instantiates a provider SDK, validates text, and formats an HTTP response. Each change can disturb several unrelated responsibilities. Separate the reasons for change: application policy, external data access, generator implementation, and the user-facing entry point. This is an engineering choice for this example, not a universal rule that every application needs four layers.

A practical small project can start with a few modules in one package. Create subpackages when their contents need a meaningful boundary or grow together. An empty hierarchy of managers, factories, interfaces, and services makes navigation harder without necessarily reducing coupling. Conversely, a thousand-line utils.py mixing authentication, database sessions, prompts, and string formatting has no useful single ownership rule.

**Try it:** an HTTP status-code change forces edits to the summary calculation and its pure unit tests. What leaked?

**Answer:** transport representation leaked into application behavior. Return a meaningful application result or raise an application exception, then let the HTTP entry point translate it into a response. A CLI can translate that same exception into an exit status.

## 2.5.1.2 Reverse a source dependency without reversing execution

The application needs to ask for document text, but it need not know how JSON files are read. Describe the operation it needs: `documents.get(key)` returns text or None. Similarly, `generator.generate(text, max_words=...)` returns a string. Put those descriptions near their consumer, in ports.py.

A **port** is our name for that consumer-defined interface. An **adapter** translates it to a concrete mechanism. These names are useful vocabulary, not a required framework. A callable argument may suffice for one operation, as in the mocking lesson.

Python's Protocol describes a structurally compatible interface for static type checking: an implementation can provide the required methods without inheriting from the protocol. An annotation does not check method behavior or return values at runtime. It does not prove that an adapter respects cost limits, maps errors correctly, or returns good summaries. Those remain explicit contracts and tests.

```python
# Partial interface; exact imports and full module appear below.
class Documents(Protocol):
    def get(self, key: str) -> str | None: ...
```

The colon annotations describe the expected string key and optional string result; `str | None` means text or absence. The ellipsis is a placeholder method body in the interface, not a retrieval implementation. The actual JSON adapter implements get.

```text
source imports:
  application ------> ports
  adapters ---------> ports
  bootstrap --------> application, adapters
  cli --------------> bootstrap, ports

runtime calls:
  cli -> application -> injected adapter -> file
```

The arrows in the first half mean source-level knowledge. The second half shows execution. Application code can call an adapter object without importing the adapter's concrete class: the bootstrap passes it in. This is **dependency inversion**, making concrete infrastructure conform to an interface needed by application policy. **Dependency injection** is the act of supplying the chosen dependency.

A **composition root** is the small outer location that constructs and connects concrete objects. Our bootstrap module performs that role. It is allowed to know both the application and adapters. Requiring the application to import bootstrap to retrieve a dependency would undo the separation and create hidden global lookup.

**Try it:** should the JSON adapter import an HTTP handler to translate a missing key into a web response?

**Answer:** no. It returns None for a missing document. The application translates that into its missing-document exception; the outer transport translates that exception for its user. The adapter's return contract stays useful to both HTTP and CLI callers.

## 2.5.1.3 Follow one request before arranging the directories

Our command will read `{"guide": "  queues need limits  "}` from a trusted local JSON file. For key guide and a limit of two words, it prints `queues need`. The file adapter returns the string with its original whitespace. Application policy trims it, rejects empty text, and calls the generator with `"queues need limits"` and max_words=2.

The generator in this lesson takes the first words. It is a deterministic teaching implementation, not a model and not a claim about summarization quality. Its limit counts whitespace-separated words, not model tokens. Keeping this distinction explicit prevents an architectural example from pretending to establish a provider's behavior.

Build the application around supplied objects:

```python
# Partial construction; interfaces and validation are completed below.
class Summarizer:
    def __init__(self, documents: Documents, generator: Generator):
        self.documents = documents
        self.generator = generator
```

The two fields are references to collaborators, not constructions of them. A test can supply tiny in-memory implementations. Production construction can supply a database reader and provider adapter without changing the application imports, provided they honor the same contract.

Now add validation in dependency order. Reject a blank key or invalid word limit before any read. If retrieval returns None, raise DocumentMissing. Strip returned text; if empty, reject it before generation. Otherwise return the generated result. The application assumes callers supply string keys; it deliberately enforces exact integer limits, rejecting booleans as well as nonpositive values. It does not claim arbitrary input-schema validation.

SourceUnavailable belongs in the same consumer-owned contract as DocumentMissing. The adapter maps file/JSON/shape errors to SourceUnavailable while retaining the underlying exception as its cause. This prevents the CLI from needing knowledge of JSON parser internals. A future provider error contract would need equivalent deliberate design; we do not silently catch every exception.

## 2.5.1.4 Complete runnable package

Use a source layout, whose installation boundary was developed in 2.1.18. Every module below has a specific reason to exist. This is a small single-feature package; adding a feature should not require copying this entire structure blindly.

```text
structure-demo/
  pyproject.toml
  src/
    summary_app/
      __init__.py
      __main__.py
      ports.py
      application.py
      adapters.py
      bootstrap.py
      cli.py
  tests/
    test_summary.py
    test_boundaries.py
```

```toml file=pyproject.toml
[build-system]
requires = ["hatchling==1.27.0"]
build-backend = "hatchling.build"

[project]
name = "summary-boundaries-demo"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = []

[project.scripts]
summary-demo = "summary_app.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/summary_app"]
```

```python file=src/summary_app/__init__.py
"""Document summary application; importing does not construct resources."""
```

```python file=src/summary_app/ports.py
from typing import Protocol


class DocumentMissing(Exception):
    pass


class SourceUnavailable(Exception):
    pass


class Documents(Protocol):
    def get(self, key: str) -> str | None: ...


class Generator(Protocol):
    def generate(self, text: str, *, max_words: int) -> str: ...
```

```python file=src/summary_app/application.py
from summary_app.ports import DocumentMissing, Documents, Generator


class Summarizer:
    def __init__(self, documents: Documents, generator: Generator):
        self.documents = documents
        self.generator = generator

    def summarize(self, key: str, *, max_words: int) -> str:
        key = key.strip()
        if not key:
            raise ValueError("key must not be blank")
        if type(max_words) is not int or max_words <= 0:
            raise ValueError("max_words must be a positive integer")
        text = self.documents.get(key)
        if text is None:
            raise DocumentMissing(key)
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("document text must not be blank")
        return self.generator.generate(cleaned, max_words=max_words)
```

```python file=src/summary_app/adapters.py
import json
from pathlib import Path
from summary_app.ports import SourceUnavailable


class JsonDocuments:
    def __init__(self, path: Path):
        self.path = path

    def get(self, key: str) -> str | None:
        try:
            values = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(values, dict) or any(
                not isinstance(value, str) for value in values.values()
            ):
                raise ValueError("expected an object of document strings")
        except (OSError, ValueError) as error:
            raise SourceUnavailable("cannot read document source") from error
        return values.get(key)


class FirstWords:
    def generate(self, text: str, *, max_words: int) -> str:
        return " ".join(text.split()[:max_words])
```

Constructing JsonDocuments stores a path; it does not open a file. get loads and validates the complete JSON object, then looks up the key. Invalid JSON and decoding/shape failures fall under ValueError here; filesystem failures fall under OSError. The message exposed to the CLI avoids echoing document contents, while exception chaining preserves cause information for an appropriate diagnostic channel.

Reading the entire file on every call is a material simplification: it avoids a shared cache but costs work proportional to source size and has no configured size bound. This adapter expects a trusted, reasonably sized local fixture. It does not support atomic multi-file updates, authenticated tenants, or arbitrary remote sources. Those concerns require deliberate adapters and policies rather than a different folder name.

```python file=src/summary_app/bootstrap.py
from pathlib import Path
from summary_app.adapters import FirstWords, JsonDocuments
from summary_app.application import Summarizer


def build(path: Path) -> Summarizer:
    return Summarizer(JsonDocuments(path), FirstWords())
```

```python file=src/summary_app/cli.py
import argparse
from pathlib import Path
import sys
from summary_app.bootstrap import build
from summary_app.ports import DocumentMissing, SourceUnavailable


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("key")
    parser.add_argument("--max-words", type=int, default=20)
    arguments = parser.parse_args(argv)
    application = build(arguments.source)
    try:
        answer = application.summarize(arguments.key, max_words=arguments.max_words)
    except DocumentMissing:
        print("document not found", file=sys.stderr)
        return 1
    except (SourceUnavailable, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(answer)
    return 0
```

```python file=src/summary_app/__main__.py
from summary_app.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

The CLI owns argument parsing and exit statuses: zero for success, one for a missing document, two for the handled input/source failures. These are this command's choices, not HTTP codes or universal conventions. __main__.py permits `python -m summary_app`; the installed console entry point invokes the same main function. Neither importing cli nor importing __main__ executes main under its ordinary import name.

No import opens the document source or parses command-line arguments. Python executes module initialization during import, so top-level client construction or environment validation can make even a simple import depend on deployment conditions. Keep package initialization small. This is a design discipline, not an automatic property of src layout.

Install and run from the scratch project root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2 build==1.3.0
.venv/bin/python -m pip install -e .
.venv/bin/python -c 'from pathlib import Path; Path("documents.json").write_text("{\"guide\": \"  queues need limits  \"}", encoding="utf-8")'
.venv/bin/python -m summary_app documents.json guide --max-words 2
```

Expected output is `queues need`. An unknown key reports `document not found` on standard error and exits one. The created documents.json is input data outside the package, selected by the caller; it is not a bundled resource that must be located relative to __file__.

## 2.5.1.5 Check behavior and architectural intent separately

The first tests supply simple collaborators, retaining the application logic. Their objects need not inherit Protocol. This demonstrates ordinary Python compatibility, not execution of a static type checker. No static-type-check result is claimed here.

```python file=tests/test_summary.py
import json
from pathlib import Path
import subprocess
import sys
import pytest
from summary_app.adapters import FirstWords, JsonDocuments
from summary_app.application import Summarizer
from summary_app.ports import DocumentMissing, SourceUnavailable


class MemoryDocuments:
    def __init__(self, value):
        self.value = value
        self.keys = []

    def get(self, key):
        self.keys.append(key)
        return self.value


class RecordingGenerator:
    def __init__(self):
        self.calls = []

    def generate(self, text, *, max_words):
        self.calls.append((text, max_words))
        return "controlled result"


def test_policy_uses_supplied_collaborators():
    documents, generator = MemoryDocuments("  queues need limits  "), RecordingGenerator()
    application = Summarizer(documents, generator)
    assert application.summarize(" guide ", max_words=2) == "controlled result"
    assert documents.keys == ["guide"]
    assert generator.calls == [("queues need limits", 2)]


@pytest.mark.parametrize("limit", [0, -1, True])
def test_invalid_limit_does_not_read(limit):
    documents, generator = MemoryDocuments("text"), RecordingGenerator()
    with pytest.raises(ValueError, match="positive integer"):
        Summarizer(documents, generator).summarize("guide", max_words=limit)
    assert documents.keys == []
    assert generator.calls == []


def test_blank_key_does_not_read():
    documents = MemoryDocuments("text")
    with pytest.raises(ValueError, match="key"):
        Summarizer(documents, RecordingGenerator()).summarize(" ", max_words=2)
    assert documents.keys == []


@pytest.mark.parametrize("value, error", [(None, DocumentMissing), ("  ", ValueError)])
def test_unusable_document_does_not_generate(value, error):
    generator = RecordingGenerator()
    with pytest.raises(error):
        Summarizer(MemoryDocuments(value), generator).summarize("guide", max_words=2)
    assert generator.calls == []


def test_json_adapter_and_missing_key(tmp_path):
    path = tmp_path / "docs.json"
    path.write_text(json.dumps({"guide": "text"}), encoding="utf-8")
    documents = JsonDocuments(path)
    assert documents.get("guide") == "text"
    assert documents.get("absent") is None


@pytest.mark.parametrize("contents", ["{broken", '{"guide": 7}'])
def test_bad_source_is_mapped(tmp_path, contents):
    path = tmp_path / "docs.json"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(SourceUnavailable) as caught:
        JsonDocuments(path).get("guide")
    assert isinstance(caught.value.__cause__, ValueError)


def test_missing_source_is_mapped(tmp_path):
    with pytest.raises(SourceUnavailable) as caught:
        JsonDocuments(tmp_path / "absent.json").get("guide")
    assert isinstance(caught.value.__cause__, OSError)


def test_local_generator_word_contract():
    assert FirstWords().generate("queues  need\nlimits", max_words=2) == "queues need"


@pytest.mark.parametrize("key, code, stdout, stderr", [
    ("guide", 0, "queues need\n", ""),
    ("missing", 1, "", "document not found\n"),
])
def test_installed_module_entry_point(tmp_path, key, code, stdout, stderr):
    path = tmp_path / "docs.json"
    path.write_text(json.dumps({"guide": "queues need limits"}), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", "-m", "summary_app", str(path), key, "--max-words", "2"],
        cwd=tmp_path, capture_output=True, text=True, timeout=10)
    assert (result.returncode, result.stdout, result.stderr) == (code, stdout, stderr)
```

The subprocess executes from a temporary directory with Python's isolated flag -I, so the source project's current directory and PYTHONPATH cannot accidentally supply the import. An installed editable package is still a source link; repeat verification against a wheel installation to check the delivered package, as in the packaging lesson.

Application behavior can still pass after someone adds an unwanted import. A focused architecture check states the import rule directly. Save this second test file:

```python file=tests/test_boundaries.py
import ast
import inspect
import subprocess
import sys
import summary_app.application as application
import summary_app.ports as ports


def test_inner_modules_do_not_import_outer_layers():
    forbidden = {"adapters", "bootstrap", "cli", "__main__"}
    for module in (application, ports):
        tree = ast.parse(inspect.getsource(module))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or "")
        assert not any(name.startswith("summary_app.") and
                       name.split(".")[1] in forbidden for name in imports)


def test_import_does_not_construct_application_or_parse_arguments(tmp_path):
    source = '''import summary_app.bootstrap as bootstrap
    def forbidden(*args, **kwargs):
        raise AssertionError("constructed during import")
    bootstrap.build = forbidden
    import summary_app.cli
    import summary_app.__main__
    print("imports complete")
    '''
    source = "\n".join(line[4:] if line.startswith("    ") else line
                       for line in source.splitlines())
    result = subprocess.run([sys.executable, "-I", "-c", source], cwd=tmp_path,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "imports complete\n"
```

The ast module parses source into a syntax tree; Import and ImportFrom nodes identify ordinary import statements. The rule checks these two inner modules' absolute imports of named outer layers. It does not analyze dynamic import calls, hidden re-exports, relative-import tricks, transitive dependencies, or all filesystem/network effects. The import probe checks that cli and __main__ do not call the composition function during import; it is not a universal no-I/O sandbox.

Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q tests`. The expected count is sixteen passing cases. Review the import rules along with code changes; a directory name alone supplies no enforcement. For larger projects, choose an import-analysis tool appropriate to your real rules rather than expanding this small check into a second Python import implementation.

## 2.5.1.6 Keep boundaries useful as the service grows

A circular import often reveals unclear ownership: application imports an adapter, which imports the application to obtain a shared exception or result type. Python can encounter a partially initialized module before the requested name has been defined. Move genuinely shared consumer contracts into a lower dependency module and inject implementations; placing an import inside a function can defer an immediate error without repairing the dependency direction. Not every import cycle fails immediately, so absence of an ImportError is not proof of a good boundary.

| Design choice | Useful when | Cost or limitation |
| --- | --- | --- |
| A few modules in one package | One small feature and few collaborators | Boundaries rely heavily on discipline |
| Feature packages | Separate capabilities evolve with clear owners | Cross-feature contracts need deliberate ownership |
| Shared infrastructure adapters | Several features use the same concrete capability | A generic adapter must not absorb unrelated business policy |
| Separate services | Independent deployment or operational isolation is required | Network failures, contracts, and operational cost increase |

A package boundary is not a process, security, transaction, or deployment boundary. A protocol does not stop an adapter from leaking resources. A composition root makes ownership visible, but real clients still need shutdown logic and compatible async lifetimes. Those responsibilities are developed in the upcoming resource/client units.

For a model provider adapter, keep SDK response objects, authentication, provider-specific error mapping, and streaming mechanics outside the application contract where practical. Choose the contract to expose the real semantics needed: a string result, an async iterator of events, or a structured result are different promises. Hiding a streaming SDK behind an inaccurate synchronous generate interface would erase cancellation and partial-result behavior rather than simplify it.

**Independent exercise:** replace JsonDocuments with a database-backed reader and FirstWords with a remote model adapter. Which files should need construction changes? Where should timeout errors be translated? What would prove that the new adapter conforms?

**Solution:** add concrete adapters and change bootstrap to select and supply them; the application should remain unchanged if its required semantics still fit. Define the application-facing failure contract alongside the port and map provider-specific errors at the adapter boundary. Use application tests with controlled collaborators, real adapter/transport tests, and relevant compatibility checks. If the application now needs partial streamed output, redesign the port explicitly instead of forcing that requirement through a string-returning method.

A useful project structure tells the next engineer where a decision belongs and which details it is allowed to know. Preserve that direction as the system grows, and replacing infrastructure becomes a change you can reason about rather than a search through accidental dependencies.

## Sources

- Python Software Foundation, [Python 3.13: The import system](https://docs.python.org/3.13/reference/import.html). Supports module initialization, name binding, caching, and partially initialized modules; architecture recommendations are design choices explained by the example.
- Python Software Foundation, [Python 3.13: typing.Protocol](https://docs.python.org/3.13/library/typing.html#typing.Protocol). Supports structural interfaces and the qualification that annotations are not runtime enforcement.
- Python Packaging Authority, [src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/), and Hatch, [Build configuration: packages](https://hatch.pypa.io/1.12/config/build/#packages). Support the installation-oriented layout and explicit package selection; the example pins hatchling 1.27.0 and verifies its built artifact.
- Python Software Foundation, [Python 3.13: __main__](https://docs.python.org/3.13/library/__main__.html) and [Command-line isolated mode](https://docs.python.org/3.13/using/cmdline.html#cmdoption-I). Support a small module entry point, main function, and guarding execution during imports.

Verification: executed on CPython 3.13.11 with pytest 9.0.2, build 1.3.0, and an isolated hatchling 1.27.0 build. All 16 cases passed with an editable installation, then all 16 passed against the built wheel installed into a fresh environment, with tests copied outside the source project and isolated Python mode enabled. Both module and console entry points printed queues need; the wheel import path was confirmed inside its environment site-packages. A temporary forbidden adapter import caused the intended architecture assertion to fail; the scratch source was restored. Primary references and fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Prior lessons and study checkboxes remain unchanged. No static type checker, real provider, database adapter, async lifecycle, or comprehensive import-side-effect analysis was run.

Verified on: 2026-12-10
