<a id="topic-2-5-2"></a>

# 2.5.2 Reproducible environments

Yesterday's deployment worked. Today the same source revision installs a newer indirect dependency and fails before handling its first request. Both deployments used a virtual environment. Both installed the same top-level client version. Neither recorded the complete set of installation inputs.

A reproducible environment needs a stated target and controlled inputs, not merely a directory named .venv. We will capture a concrete package selection, retain its wheel files, reconstruct two fresh environments, and deliberately break the inputs to see where verification stops us.

**Scope:** [2.5.2 Reproducible environments](README.md#topic-2-5-2): interpreter identity, dependency resolution, exact selections, artifact hashes, target-specific wheel bundles, fresh reconstruction, consistency versus behavioral checks, update policy, and limits of environment reproducibility. Packaging mechanics are in [2.1.18](QA-2.1.18-packaging.md#topic-2-1-18); deployment configuration follows in [2.5.3](README.md#topic-2-5-3).

**Prerequisites:** virtual environments, wheels, runtime/build dependencies, and editable installations from [2.1.18](QA-2.1.18-packaging.md#topic-2-1-18), plus evidence boundaries from [2.4.5](QA-2.4.5-unit-vs-integration-tests.md#topic-2-4-5). A wheel is an installable package archive; the environment will contain HTTPX and its resolved dependencies, not a model provider or a deployed application.

**Setup:** CPython 3.13.11, Linux, pip 25.3. Use a new scratch directory. Python's venv bootstrap in the verified interpreter supplies pip 25.3; inspect your own version and explicitly provision the intended installer if it differs. Bootstrapping the interpreter/installer is a trusted prerequisite here, not an artifact reconstructed by the example. The initial download needs network access. Subsequent installation uses retained local wheels with index lookup disabled.

## 2.5.2.1 Define what must be reproduced

Suppose requirements.in contains `httpx==0.28.1`. That pins one direct dependency. HTTPX itself requires other packages, some with ranges. A **transitive dependency** is a package needed through another package; **resolution** selects versions satisfying the applicable requirements. Rerunning resolution later can choose different permitted transitive versions without changing requirements.in.

A **version pin** selects a particular version. An **artifact hash** identifies the bytes of an approved distribution file. A **target** describes the interpreter and platform for which the selection is intended. A **lock file** records a tool's dependency solution and associated target/artifact information according to that tool's format. A plain requirements file is an installation input; it is not automatically a complete, portable lock merely because someone names it requirements.lock.

| Input | What it controls | What remains open |
| --- | --- | --- |
| Direct package pin | Version of that package | Indirect selections and artifact choice |
| Full exact selection | Listed package versions | Platform artifacts, interpreter, external libraries |
| Selection with hashes | Accepted distribution bytes | Trust in those bytes and runtime behavior |
| Retained wheel bundle | Availability of chosen local artifacts | Compatibility with another platform |
| Interpreter/platform record | Intended reconstruction target | Provisioning that target and all external state |

Here **reconstruction** means creating fresh virtual environments on the same supplied interpreter/platform, installing the same chosen third-party wheel files, and observing the same declared package versions and smoke-test result. It does not mean byte-for-byte identical environment directories. Generated wrappers, paths, caches, and timestamps can differ.

A container image can additionally capture user-space operating-system files and libraries. Pinning its digest identifies an image artifact, but does not fix a remote database, model endpoint, mounted configuration, or the host kernel. Environment reconstruction and identical application outcomes are different claims.

**Try it:** if two machines report the same package names and versions but select different native-extension wheels, have you established identical binary inputs?

**Answer:** no. The version identifies a release, not necessarily one binary. Python ABI (the binary interface an extension expects), operating system, CPU architecture, and external library requirements can change which artifact works. Record the target and accepted artifact hashes; test each supported target.

## 2.5.2.2 Separate intent, selection, and observation

requirements.in states intent: this experiment asks for HTTPX 0.28.1. We will resolve once into a clean **wheelhouse**, a directory retaining the wheel files selected for this target. A helper then reads each wheel's package metadata and computes its SHA-256 hash, a digest used to detect changed file contents. It writes exact installation requirements and a manifest recording target and artifact identity.

This helper is a teaching capture tool, not a dependency resolver or a general lockfile generator. pip performs resolution. The helper rejects duplicate project entries and records one wheel per project. It does not implement optional-dependency logic, conditional requirements for multiple targets, source builds, or provenance verification.

`pip freeze` reports installed packages; it does not compute a dependency solution. It can capture unexpected development packages from a contaminated environment, and it does not by itself provide artifact hashes or the intended interpreter/platform. It is useful as an observation, but preserve intentional inputs separately. A **constraints file** restricts allowed versions during resolution; listing a package in constraints does not itself request installation of that package.

```text
requirements.in + target + resolver/index inputs
                      |
                      v
             selected wheelhouse
                      |
                      v
        exact requirements + hashes + manifest
                      |
                      v
           two fresh environments
                      |
                      v
       package checks + controlled smoke behavior
```

The initial selection can change if you regenerate it later. Routine reconstruction must consume the retained selection, not resolve requirements.in again. Updates are deliberate new selection events, followed by review and verification. Never regenerate a trusted hash after an unexpected mismatch merely to make installation succeed.

## 2.5.2.3 Capture real artifacts, then understand one requirement line

Save requirements.in in the scratch project:

```text file=requirements.in
httpx==0.28.1
```

Prepare the tool interpreter and acquire wheels:

```bash
python3 -m venv tools
tools/bin/python -m pip --version
tools/bin/python -m pip download --only-binary=:all: \
  --dest wheelhouse -r requirements.in
```

Start with an absent wheelhouse directory. Reusing an old one could mix releases or unrelated packages. --only-binary=:all: rejects source distributions instead of building them with an uncontrolled compiler/build environment. It may therefore fail when a required wheel is unavailable; that is a limitation to investigate, not a reason to silently switch deployment policy.

The verified acquisition selected seven distributions: HTTPX 0.28.1, httpcore 1.0.9, h11 0.16.0, AnyIO 4.16.0, idna 3.21, certifi 2026.11.20, and typing_extensions 4.16.0. These are observed selections on the verification date, not recommendations or promises about a later resolution. Reconstructing this exact observation requires retaining its artifacts and generated records. Running the initial resolution yourself may produce different indirect versions.

A generated requirement contains the distribution name, exact version, and `--hash=sha256:` followed by the computed digest. Do not invent or copy a placeholder hash into an installation command. Hash checking requires all installed requirements and dependencies to have appropriate pins and hashes; a pin for only HTTPX is insufficient for this graph.

The helper constructs that line after computing two distinct facts: metadata supplies the package's declared name/version, while hashing the entire wheel supplies the artifact digest. It records the filename too, so a reviewer can connect a requirement to a retained file.

```python file=capture.py
from email.parser import BytesParser
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys
import sysconfig
from zipfile import ZipFile


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def target():
    return {
        "implementation": platform.python_implementation(),
        "python": platform.python_version(),
        "platform": sysconfig.get_platform(),
        "machine": platform.machine(),
        "pip": importlib.metadata.version("pip"),
    }


def capture(root):
    artifacts = {}
    for wheel in sorted((root / "wheelhouse").glob("*.whl")):
        with ZipFile(wheel) as archive:
            metadata_paths = [name for name in archive.namelist()
                              if name.endswith(".dist-info/METADATA")]
            if len(metadata_paths) != 1:
                raise ValueError("expected one wheel metadata file")
            metadata = BytesParser().parsebytes(archive.read(metadata_paths[0]))
        name, version = metadata["Name"], metadata["Version"]
        if not name or not version:
            raise ValueError("missing package name or version")
        name = canonical(name)
        if name in artifacts:
            raise ValueError("multiple wheels for the same project")
        artifacts[name] = {
            "version": version,
            "filename": wheel.name,
            "sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        }
    if "httpx" not in artifacts:
        raise ValueError("HTTPX wheel is required")
    lines = [f'{name}=={item["version"]} --hash=sha256:{item["sha256"]}'
             for name, item in sorted(artifacts.items())]
    (root / "requirements.hashed.txt").write_text("\n".join(lines) + "\n",
                                                 encoding="utf-8")
    manifest = {"target": target(), "artifacts": artifacts}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                        encoding="utf-8")
    print(f"Captured {len(artifacts)} distributions")


if __name__ == "__main__":
    capture(Path(__file__).resolve().parent)
```

canonical normalizes the spelling of a distribution name for consistent comparison. Metadata is read from the archive, not inferred by splitting a filename. The artifacts dictionary rejects a second wheel for an already recorded project. Sorting makes the output easier to review; it does not make two different resolutions equivalent. Reading whole files is adequate for this small bundle; large artifacts would benefit from incremental hashing.

Run `tools/bin/python capture.py`. Inspect requirements.hashed.txt and manifest.json. Capture records the artifacts you obtained; it does not establish that their publishers or contents are trustworthy. Acquisition source, repository permissions, dependency review, and provenance (evidence about where an artifact came from) remain separate controls. Both a malicious wheel and its freshly calculated hash can agree perfectly.

## 2.5.2.4 Reconstruct from the recorded selection

To reconstruct one environment manually after capture:

```bash
tools/bin/python -m venv runtime-a
runtime-a/bin/python -m pip install --no-index --no-cache-dir \
  --find-links=wheelhouse --only-binary=:all: --require-hashes \
  -r requirements.hashed.txt
runtime-a/bin/python -m pip check
```

--no-index prevents package-index lookup; --find-links points at the local bundle. --no-cache-dir removes cache involvement in this experiment. --require-hashes makes local expected hashes mandatory, and --only-binary prevents a fallback source build. No --no-deps is used: pip must still check that dependencies have been supplied consistently.

A successful pip check verifies declared installed dependency compatibility. It does not execute the application, establish binary compatibility of every optional path, or audit vulnerabilities. A matching version inventory does not establish matching import origins if PYTHONPATH or a source checkout shadows installed code; use a clean working directory and isolated interpreter mode for the behavior probe.

The complete verifier below automates this manual construction twice. If you already ran the manual command, use a new scratch copy for the verifier; it deliberately refuses to overwrite an existing runtime directory. The complete file set is:

```text
reproduce-demo/
  requirements.in
  capture.py
  smoke.py
  verify.py
  tools/
  wheelhouse/
  requirements.hashed.txt     (generated)
  manifest.json               (generated)
```

```python file=smoke.py
import httpx


def answer(request):
    assert request.method == "GET"
    assert request.url.path == "/documents/guide"
    return httpx.Response(200, json={"title": "Backend notes"})


with httpx.Client(transport=httpx.MockTransport(answer), trust_env=False) as client:
    response = client.get("https://example.invalid/documents/guide")
    response.raise_for_status()
    assert response.json() == {"title": "Backend notes"}
print("controlled HTTPX smoke passed")
```

MockTransport sends the request to our handler instead of a socket. The assertions exercise HTTPX request construction and JSON response handling using the installed package. trust_env=False avoids environment-derived client configuration here. This is a controlled smoke test, a small check that a selected behavior works. It establishes no real DNS, TLS (encrypted transport), proxy, or remote-service compatibility.

## 2.5.2.5 Verify agreement and the failure boundaries

The verifier creates two ordinary runtimes plus three intentionally broken experiments. It compares third-party distribution names and versions with the captured manifest, excluding only pip, which is checked separately as a tool prerequisite. The two environments must agree with the manifest, not merely with each other; identical wrong environments would otherwise pass.

It then appends bytes to a copy of the HTTPX wheel and expects a hash mismatch. A second experiment omits httpcore from the exact requirements and expects hash-checking mode to reject the dependency without its recorded hash. Finally, it intentionally installs only HTTPX with --no-deps into a disposable environment and expects pip check to report missing dependencies. That last command illustrates a failure mode; it is not the reconstruction policy.

```python file=verify.py
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv
from capture import target

ROOT = Path(__file__).resolve().parent


def execute(command, *, code=0, contains=None, cwd=ROOT):
    result = subprocess.run(command, cwd=cwd, capture_output=True,
                            text=True, timeout=60)
    output = result.stdout + result.stderr
    assert result.returncode == code, output
    if contains is not None:
        assert contains.lower() in output.lower(), output
    return result.stdout


def environment(path):
    if path.exists():
        raise FileExistsError(path)
    venv.EnvBuilder(with_pip=True).create(path)
    python = path / "bin" / "python"
    version = execute([str(python), "-I", "-c",
                       "import importlib.metadata as m; print(m.version('pip'))"])
    assert version.strip() == target()["pip"], "installer bootstrap differs"
    return str(python)


def install(python, requirements, house, *, code=0, contains=None, no_deps=False):
    command = [python, "-m", "pip", "install", "--no-index", "--no-cache-dir",
               "--find-links", str(house), "--only-binary=:all:", "--require-hashes",
               "-r", str(requirements)]
    if no_deps:
        command.append("--no-deps")
    execute(command, code=code, contains=contains)


if __name__ == "__main__":
    manifest = json.loads((ROOT / "manifest.json").read_text())
    assert target() == manifest["target"], "different target or installer"
    requirements = ROOT / "requirements.hashed.txt"
    house = ROOT / "wheelhouse"
    expected = {name: item["version"] for name, item in manifest["artifacts"].items()}
    inventory_code = '''import importlib.metadata as m, json, re
canonical = lambda name: re.sub(r"[-_.]+", "-", name).lower()
print(json.dumps({canonical(d.metadata["Name"]): d.version
                  for d in m.distributions() if canonical(d.metadata["Name"]) != "pip"}))
'''
    for name in ("runtime-a", "runtime-b"):
        python = environment(ROOT / name)
        install(python, requirements, house)
        execute([python, "-m", "pip", "check"], contains="No broken requirements found")
        actual = json.loads(execute([python, "-I", "-c", inventory_code]))
        assert actual == expected, (actual, expected)
        with TemporaryDirectory() as outside:
            execute([python, "-I", str(ROOT / "smoke.py")], cwd=outside,
                    contains="controlled HTTPX smoke passed")
    with TemporaryDirectory() as directory:
        temporary = Path(directory)
        altered = temporary / "wheelhouse"
        shutil.copytree(house, altered)
        wheel = altered / manifest["artifacts"]["httpx"]["filename"]
        with wheel.open("ab") as stream:
            stream.write(b"changed artifact")
        python = environment(temporary / "bad-hash")
        install(python, requirements, altered, code=1,
                contains="DO NOT MATCH THE HASHES")
        incomplete = temporary / "incomplete.txt"
        incomplete.write_text("\n".join(line for line in requirements.read_text().splitlines()
                                        if not line.startswith("httpcore==")) + "\n")
        python = environment(temporary / "missing-pin")
        install(python, incomplete, house, code=1,
                contains="Hashes are required")
        only_httpx = temporary / "only-httpx.txt"
        only_httpx.write_text(next(line for line in requirements.read_text().splitlines()
                                  if line.startswith("httpx==")) + "\n")
        python = environment(temporary / "missing-dependencies")
        install(python, only_httpx, house, no_deps=True)
        execute([python, "-m", "pip", "check"], code=1, contains="not installed")
    print("2 reconstructions and 3 failure probes passed")
```

Run `tools/bin/python verify.py` after capture, without first creating runtime-a or runtime-b manually. Expected output is `2 reconstructions and 3 failure probes passed`. Installer output is captured and shown through an assertion only on unexpected behavior. The 60-second subprocess timeout is a diagnostic guard for this small local experiment, not a deployment performance target.

The verifier checks the target record before reconstruction and each seeded installer before installing packages. It does not provision another interpreter or prove that a matching platform label implies identical system libraries. Installation failure can leave a partially populated environment; discard a failed disposable environment and recreate it after identifying the defect. Hash checking is not transactional environment rollback.

**Try it:** the altered wheel has the same filename and version as the original. Why should pip reject it? Would changing the manifest's hash to match solve the underlying incident?

**Answer:** the retained expected digest describes the original bytes, so the changed wheel no longer matches the accepted artifact. Replacing the expected digest without investigating would discard that evidence. Recover the intended artifact or perform a deliberate reviewed update; do not treat a checksum failure as an instruction to approve new bytes.

## 2.5.2.6 Reproducibility includes an update and recovery policy

Check deliberate source inputs and generated dependency records into appropriate version control; retain wheels or store them in an artifact system with controlled access and retention. Do not commit whole virtual environments. Their executable paths and relationship to the base interpreter make directory copying an unreliable deployment method. Recreate them at the target location instead.

For updates, resolve on each supported target, compare the full selection and hashes, inspect changes, run dependency consistency and relevant application tests, and publish an immutable candidate artifact. Record which interpreter, installer, application wheel, dependency record, and operating-system image belong together. Keep the previous release's inputs available so rollback selects a known set rather than asking today's resolver to recreate yesterday's guesses.

Build dependencies form another graph. Downloading wheels avoids source builds for this runtime example; it does not lock a separate application build's backend, compiler, native headers, or transitive build requirements. An editable installation still depends on its source checkout. Install and test the actual application artifact alongside the selected runtime dependencies before claiming a deployable release.

For GenAI deployments, also identify model/provider settings, tokenizer artifacts where applicable, prompt templates, retrieval index/data revisions, and evaluation inputs. A Python dependency manifest cannot freeze a remotely updated model, database contents, environment variables, secrets, or nondeterministic generation. A fixed seed is not a universal promise of identical results across different hardware or provider revisions. State which inputs are controlled and measure the behavior that matters.

**Independent exercise:** a team copies .venv, stores only `httpx==0.28.1`, and records a successful pip check. The service uses a native vector-search library and a remote model. Explain four unanswered questions before accepting a reproducibility claim.

**Solution:** identify the actual interpreter and target platform instead of assuming the copied directory is portable; record the complete dependency/artifact selection, including native wheel and external-library requirements; run the application's relevant behaviors because pip check only inspects declared dependency compatibility; and identify model/data/configuration revisions rather than assuming Python versions freeze external behavior. The remedy is controlled reconstruction plus appropriately scoped verification, not a stronger label on the same incomplete record.

Reproducibility is the ability to explain and reconstruct the inputs you chose to control. Preserve those inputs, test reconstruction, and state the remaining boundaries so a successful rebuild is evidence you can defend.

## Sources

- pip maintainers, [Repeatable installs, pip 25.3](https://github.com/pypa/pip/blob/25.3/docs/html/topics/repeatable-installs.md) and [Secure installs, pip 25.3](https://github.com/pypa/pip/blob/25.3/docs/html/topics/secure-installs.md). Exact-version guidance for full selections, wheel bundles, hash-checking restrictions, and their limitations. Local installation behavior is exercised with pip 25.3.
- Python Software Foundation, [Python 3.13: venv](https://docs.python.org/3.13/library/venv.html). Supports environment isolation, base-interpreter dependence, disposable reconstruction, and portability limits.
- pip maintainers, [pip freeze](https://pip.pypa.io/en/stable/cli/pip_freeze/), [pip download](https://pip.pypa.io/en/stable/cli/pip_download/), [pip check](https://pip.pypa.io/en/stable/cli/pip_check/), and [Constraints files](https://pip.pypa.io/en/stable/user_guide/#constraints-files). Support observation versus resolution, acquisition, constraints semantics, and declared-dependency consistency checks. These rolling command references were checked on the verification date; the experiment reports its actual pinned installer version.
- Encode, [HTTPX: Mock transports](https://www.python-httpx.org/advanced/transports/#mock-transports). Supports controlled request/response execution without a network transport; the smoke behavior is executed with HTTPX 0.28.1.

Verification: executed with CPython 3.13.11, pip 25.3, and target linux-x86_64. Capture recorded the 7 distributions listed in section 2.5.2.3 with actual wheel hashes. Two fresh environments installed that selection with index lookup disabled, passed pip check, matched the manifest inventory exactly, and passed the isolated controlled HTTPX smoke. All 3 failure probes passed: altered wheel rejection, missing dependency hash rejection, and pip check failure after intentionally omitting dependencies. The complete corrected verifier was executed in a fresh scratch copy. All 8 primary reference URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Other platforms, native-extension compatibility, interpreter/installer artifact provenance, application builds, container reconstruction, and live model/provider behavior were not verified.

Verified on: 2026-12-10
