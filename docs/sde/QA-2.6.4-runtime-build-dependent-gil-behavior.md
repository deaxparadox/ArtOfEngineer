<a id="topic-2-6-4"></a>

# 2.6.4 Runtime/build-dependent GIL behavior vs application guarantees

The document service's reservation tests pass. A proposed deployment upgrade promises more CPU throughput from threads. One engineer sees Python 3.13 in the image and assumes the GIL is gone. Another sees a free-threaded executable and assumes the process must be running without it. A third proposes removing the slot lock because dictionaries now have internal protection.

These are three different claims: which interpreter was built, which mode this process is running, and which operations preserve the service's admission rule. We will inspect the first two directly, then run the same reservation tests under three real configurations to keep the third question separate.

**Scope:** [2.6.4 Runtime/build-dependent GIL behavior vs application guarantees](README.md#topic-2-6-4): interpreter/build/process distinctions, post-import runtime checks, extension compatibility, GIL-related execution boundaries, portable application synchronization, and a version-qualified verification matrix. The next drill is [2.7.1 Bounded async ingestion](README.md#topic-2-7-1).

**Prerequisites:** [2.2.1 GIL](QA-2.2.1-gil.md#topic-2-2-1), [2.6.1 Shared mutable state and locks](QA-2.6.1-shared-mutable-state-and-locks.md#topic-2-6-1), and [2.5.2 Reproducible environments](QA-2.5.2-reproducible-environments.md#topic-2-5-2). We reuse the reservation implementation and tests from 2.6.1; no new synchronization implementation is needed to answer a build/runtime question.

**Setup:** Linux, conventional CPython 3.13.11, free-threaded CPython 3.13.10, and pytest 9.0.2. Both interpreters were available for verification. The free-threaded interpreter is exercised with its GIL disabled and explicitly enabled. Those patch versions differ, so this is a correctness/configuration matrix, not a controlled performance comparison. Python 3.14 policy is documented separately; it is not tested here. All document-service scenarios are hypothetical.

## 2.6.4.1 A language version does not identify an execution mode

Our service wants threads to calculate document scores on separate processor cores. On a conventional CPython interpreter with the Global Interpreter Lock enabled, Python execution in that interpreter is constrained by that lock. Some I/O and native-library operations release it, so thread overlap can still help other parts of the service. “Written in C” alone does not tell us whether a particular operation releases it.

A **build configuration** describes how the interpreter executable was produced. CPython 3.13 introduced an experimental optional free-threaded build, which supports running Python threads without the GIL. That does not mean every executable carrying version 3.13 was built that way. PEP 779 moved free-threaded Python to supported but still optional status for 3.14; it did not make every 3.14 process GIL-free.

A **runtime configuration** describes the current process using that executable. A free-threaded build can run with the GIL enabled. Therefore “this is a free-threaded build” and “the GIL is currently disabled” require different observations.

Start with this independent guided probe, using each interpreter you actually intend to deploy:

```python
import sys
import sysconfig

print("Python:", sys.version.split()[0])
print("free-threaded build flag:", sysconfig.get_config_var("Py_GIL_DISABLED"))
print("GIL enabled now:", sys._is_gil_enabled())
```

Py_GIL_DISABLED equal to one identifies free-threading build support. On the verified conventional build it is zero. The diagnostic also accepts a missing flag, reported as None, when the other observations identify conventional GIL-enabled CPython. sys._is_gil_enabled is the CPython-specific runtime probe available in the target releases. Its leading underscore is a reminder to qualify this diagnostic by implementation/version rather than pretend every Python runtime provides it.

The local observations are:

| Executable/configuration | Python | Build flag | GIL enabled now |
| --- | --- | --- | --- |
| Conventional interpreter | 3.13.11 | 0 | True |
| Free-threaded interpreter, default local configuration | 3.13.10 | 1 | False |
| Same free-threaded interpreter, `-X gil=1` | 3.13.10 | 1 | True |

The last two rows use the same executable. Only the process option changes. That is the concrete reason a version label or executable name cannot answer the whole question.

**Try it:** if the build flag is one and the runtime probe returns True, which observation is wrong?

**Answer:** neither necessarily is. The executable supports free-threading, while this process currently runs with its GIL enabled. Investigate its startup options and imports before interpreting a throughput result.

## 2.6.4.2 Recheck after the code the service really imports

The service then imports a tokenizer or database extension. An **extension module** contains native compiled code loaded into Python. In a free-threaded build, an extension that does not declare free-threading support can trigger a warning and enable the GIL. A process observed before application imports may therefore no longer have the same mode afterward.

```text
interpreter build -> process startup mode -> application imports
                                                 |
                                                 v
                                     observe actual runtime mode
                                                 |
                                                 v
                                  test behavior and performance
```

The extension can have additional thread-safety and dependency requirements even when import succeeds. Declaring support is not an automatic audit of every mutable native object the application shares. Forcing the GIL off does not make incompatible native code safe; inspect support for the exact extension build and its own usage rules.

The service needs an observation after its representative imports, not a claim based on a successful pip install. Native wheels may depend on a particular **ABI**, the binary interface expected between compiled code and the interpreter. A compatible Python version number alone is not sufficient evidence that a conventional wheel can be reused in a free-threaded environment. Create separate environments with their intended interpreters rather than copying site-packages between builds.

For our small experiment, the representative imports are math, sqlite3, and its native module _sqlite3. All three tested configurations kept their observed mode after those imports. This is a local result for those builds, not evidence that every tokenizer, numerical library, provider SDK dependency, or extension behaves the same way. The extension-triggered fallback described above is verified from official documentation, not deliberately triggered by an incompatible extension in this experiment.

**Small variation:** a startup check expects the GIL to be disabled but finds it enabled after importing the application. Should it silently change the expected value so deployment succeeds?

**Answer:** no. Preserve the observation, identify the configuration/import responsible, and decide whether the deployment should use that mode. A mode guard is useful only when a mismatch remains visible; it does not make the chosen mode correct or fast.

## 2.6.4.3 Observe the mode without inventing certainty

We will write a small report that captures interpreter identity, compiler, ABI, build flag, runtime flag, and the state after each requested import. The compiler is recorded because two builds of the same Python release can still differ. No package contents, credentials, environment dump, or application payload is printed.

Before the complete report, develop its classification rule. It must distinguish a free-threaded build running with the GIL from a conventional GIL-enabled build. It must also preserve an unknown result if the implementation/probe combination is unsupported or inconsistent.

```python
# Partial classification cases; complete function follows below.
if free_threaded_flag == 1 and gil_enabled is False:
    return "free-threaded-build/gil-disabled"
if free_threaded_flag == 1 and gil_enabled is True:
    return "free-threaded-build/gil-enabled"
```

The conditions describe observations, not worker-count recommendations. Unknown is not False: a missing runtime API must not be reported as proof of GIL-free execution. The complete function accepts conventional CPython's missing/zero build flag only when the runtime probe reports the GIL enabled.

Save runtime_report.py:

```python file=runtime_report.py
import argparse
import importlib
import json
import platform
import sys
import sysconfig


def classify(implementation, free_threaded_flag, gil_enabled):
    if implementation != "CPython" or type(gil_enabled) is not bool:
        return "unknown"
    if free_threaded_flag == 1:
        return ("free-threaded-build/gil-enabled" if gil_enabled
                else "free-threaded-build/gil-disabled")
    if free_threaded_flag in (None, 0) and gil_enabled:
        return "gil-enabled-build"
    return "unknown"


def snapshot():
    probe = getattr(sys, "_is_gil_enabled", None)
    enabled = probe() if callable(probe) else None
    implementation = platform.python_implementation()
    flag = sysconfig.get_config_var("Py_GIL_DISABLED")
    return {
        "implementation": implementation,
        "python": platform.python_version(),
        "executable": sys.executable,
        "compiler": platform.python_compiler(),
        "abi": sysconfig.get_config_var("SOABI"),
        "free_threaded_flag": flag,
        "gil_enabled": enabled,
        "classification": classify(implementation, flag, enabled),
        "explicit_gil_option": sys._xoptions.get("gil"),
    }


def audit(module_names):
    before = snapshot()
    imports = []
    for name in module_names:
        module = importlib.import_module(name)
        imports.append({"module": name, "origin": getattr(module, "__file__", None),
                        "state": snapshot()})
    return {"before_requested_imports": before, "imports": imports, "after": snapshot()}


def matches(state, expected):
    return state["classification"] != "unknown" and state["gil_enabled"] is (expected == "on")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--import", dest="modules", action="append", default=[])
    parser.add_argument("--expect-gil", choices=["on", "off"])
    arguments = parser.parse_args(argv)
    report = audit(arguments.modules)
    print(json.dumps(report, indent=2))
    if arguments.expect_gil is not None and not matches(report["after"], arguments.expect_gil):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

The first snapshot is after the reporting module's own standard-library imports. It is not a claim about the pristine instant the interpreter started. audit then takes a new snapshot after each selected import. Importing modules executes their initialization; pass trusted, deliberate names, not an untrusted request's arbitrary module list.

matches makes the guard conservative: an unknown classification fails either requested expectation. A mismatch returns exit status two while still printing the evidence. The guard never changes the GIL mode. If an import fails, the script fails rather than claiming compatibility with a module it could not load.

Run with the conventional interpreter:

```bash
python runtime_report.py --import math --import sqlite3 --import _sqlite3 --expect-gil on
```

Expected result on the verified conventional runtime: JSON snapshots with gil_enabled true and exit zero. Changing only the expectation to off returns status two. On the free-threaded interpreter in its verified default configuration, off is the matching expectation; with `-X gil=1`, on matches instead.

## 2.6.4.4 Keep the reservation guarantee independent of that report

The runtime report still cannot decide whether two document jobs may enter a single slot. In 2.6.1, the unsafe path let both workers read the old capacity before either reserved it. A free-threaded build does not make either stale observation fresher. A conventional GIL does not combine the separated check and write into one application transaction.

Our repaired ThreadSlots guards its private state transition with one shared threading lock. Once A inserts a reservation token, B's protected check observes that occupation and rejects when full. Release requires a held token, and snapshots are copied under that same discipline. The application guarantee comes from those operations and their participating callers.

Internal locks used by built-in containers in free-threaded CPython address their implementation's shared-state needs. They do not establish the compound invariant “check available capacity, then reserve exactly one slot.” The official free-threading guidance recommends explicit synchronization instead of relying on container internals. Different runtimes or future versions may change those internals without changing our need for a correct admission rule.

We therefore rerun the same slot tests in each mode. We do not delete the lock in one configuration or rewrite the expected number admitted. Build-dependent parallelism changes which executions are possible; it does not change the service requirement that a one-slot pool admit at most one outstanding reservation.

The async tests from 2.6.1 remain relevant too. The absence of a GIL does not make one event loop run its ordinary tasks on multiple threads automatically. An asyncio.Lock still coordinates compatible tasks in that runtime, not arbitrary OS threads. Native callbacks, other loop threads, and worker processes introduce boundaries that a local runtime flag does not resolve.

**Try it:** both runtimes happen to pass an unlocked increment stress loop. Does that let us remove the reservation lock?

**Answer:** no. A stress observation did not prove every admissible interleaving safe, and a counter loop is not the complete reservation protocol. Keep the concrete invariant and controlled schedule tests. A runtime's accidental serialization is not a replacement for application synchronization.

## 2.6.4.5 Replay one correctness suite in three real configurations

Place slots.py and test_slots.py from the complete implementation/appendix in [2.6.1](QA-2.6.1-shared-mutable-state-and-locks.md#topic-2-6-1) beside runtime_report.py. Those are the exact two reused dependencies; their code is not duplicated here. Add the two files below. The project contains:

```text
runtime-check/
  runtime_report.py
  test_runtime_report.py
  verify_mode.py
  slots.py                 (from 2.6.1)
  test_slots.py            (from 2.6.1)
```

```python file=test_runtime_report.py
import json
from pathlib import Path
import subprocess
import sys
import sysconfig
import pytest
from runtime_report import classify, snapshot, audit, matches


@pytest.mark.parametrize("implementation, flag, enabled, expected", [
    ("CPython", None, True, "gil-enabled-build"),
    ("CPython", 0, True, "gil-enabled-build"),
    ("CPython", 1, True, "free-threaded-build/gil-enabled"),
    ("CPython", 1, False, "free-threaded-build/gil-disabled"),
    ("CPython", None, False, "unknown"),
    ("CPython", 1, None, "unknown"),
    ("OtherPython", None, None, "unknown"),
])
def test_classification(implementation, flag, enabled, expected):
    assert classify(implementation, flag, enabled) == expected


def test_actual_snapshot_matches_live_probes():
    state = snapshot()
    assert state["free_threaded_flag"] == sysconfig.get_config_var("Py_GIL_DISABLED")
    assert state["gil_enabled"] is sys._is_gil_enabled()
    assert state["classification"] != "unknown"
    assert state["abi"] and state["executable"]


def test_after_import_observations():
    report = audit(["math", "sqlite3", "_sqlite3"])
    assert [item["module"] for item in report["imports"]] == ["math", "sqlite3", "_sqlite3"]
    assert report["after"]["gil_enabled"] is sys._is_gil_enabled()
    assert all(item["state"]["classification"] != "unknown" for item in report["imports"])


def python_command():
    command = [sys.executable]
    if "gil" in sys._xoptions:
        command.extend(["-X", "gil=" + str(sys._xoptions["gil"])])
    return command


@pytest.mark.parametrize("matching", [True, False])
def test_cli_mode_guard(matching):
    expected = "on" if sys._is_gil_enabled() else "off"
    if not matching:
        expected = "off" if expected == "on" else "on"
    result = subprocess.run(
        [*python_command(), str(Path(__file__).with_name("runtime_report.py")),
         "--import", "math", "--import", "sqlite3", "--import", "_sqlite3",
         "--expect-gil", expected], capture_output=True, text=True, timeout=15)
    assert result.returncode == (0 if matching else 2), result.stderr
    report = json.loads(result.stdout)
    assert matches(report["after"], expected) is matching
```

The seven classification rows are simulated input records used to test the decision function, not seven interpreter executions. The actual matrix runs below provide separate real-interpreter evidence. python_command preserves an explicit gil process option when creating a subprocess; sys.executable by itself identifies the executable, not all the flags used to launch this process.

Save verify_mode.py to make the expected mode part of the test run:

```python file=verify_mode.py
import argparse
import json
from pathlib import Path
from runtime_report import snapshot, matches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect-gil", choices=["on", "off"], required=True)
    arguments = parser.parse_args()
    import pytest
    before = snapshot()
    if not matches(before, arguments.expect_gil):
        print(json.dumps({"before_tests": before, "mode_mismatch": True}, indent=2))
        return 2
    root = Path(__file__).resolve().parent
    status = pytest.main(["-q", str(root / "test_runtime_report.py"),
                         str(root / "test_slots.py")])
    after = snapshot()
    print(json.dumps({"before_tests": before, "after_tests": after}, indent=2))
    if not matches(after, arguments.expect_gil):
        return 2
    return int(status)


if __name__ == "__main__":
    raise SystemExit(main())
```

The initial check occurs after importing pytest; the final check occurs after the suite and its imports. A test suite that unexpectedly enabled the GIL cannot be reported as a successful GIL-disabled run merely because its assertions passed. This is a mode check for the selected experiment, not a startup guard for an untested production dependency set.

Use a separate virtual environment for each interpreter build. In this local verification, conventional Python was 3.13.11 and the free-threaded executable was 3.13.10. The following assumes those interpreters have been selected explicitly and their virtual environments named normal-env and free-env; executable names/locations vary by installation:

```bash
python3.13 -m venv normal-env
python3.13t -m venv free-env
normal-env/bin/python -m pip install pytest==9.0.2
free-env/bin/python -m pip install pytest==9.0.2
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 normal-env/bin/python verify_mode.py --expect-gil on
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 free-env/bin/python verify_mode.py --expect-gil off
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 free-env/bin/python -X gil=1 verify_mode.py --expect-gil on
```

Check the probes before trusting either shell command to select the desired build; a binary's name is not the evidence. The expected suite size is twenty-eight cases in each run: eleven report/guard cases and seventeen reused reservation cases. All three configurations passed locally and retained their expected mode before and after the suite. A missing free-threaded interpreter on another machine is a verification gap to report, not a reason to relabel a conventional run as the missing matrix row.

## 2.6.4.6 Decide whether the new build actually helps this service

Passing the matrix means the selected reservation scenarios still meet their assertions in these configurations. It does not measure simultaneous CPU execution or prove that every application path is thread-safe. The mode flag says which interpreter constraint is active; it is not a performance result.

The service may spend time waiting for provider responses, executing Python scoring code, running a native library with its own thread pool, or contending for the reservation lock. Those phases respond differently to more Python threads. A native numerical library may already use several worker threads, so multiplying application workers can create more runnable work than available CPU capacity. Inspect the actual library and deployment limits rather than assuming GIL-disabled means “increase every thread count.”

For a useful performance comparison, keep input data, application revision, supported dependency artifacts, resource limits, and worker configuration explicit. Check result correctness first. Then compare representative throughput, latency distributions, CPU use, and memory across repeated runs, including a single-worker baseline. Different patch releases, compilers, builds, or CPU quotas are confounding inputs; state them instead of attributing every difference to the GIL switch.

The free-threading documentation describes memory-management and synchronization changes whose details vary by Python release. Do not promote one release's implementation detail or benchmark figure into a permanent Python guarantee. This page intentionally reports no throughput speedup, memory ratio, or native-library compatibility benchmark.

**Independent exercise:** deployment reports a free-threaded build flag of one, but gil_enabled is True after application imports. The reservation tests pass. An engineer proposes forcing the GIL off and deleting ThreadSlots._lock to obtain the promised speedup. Explain what each piece of evidence actually says and the next useful experiments.

**Solution:** the executable supports free-threading, while the observed process currently has its GIL enabled. Passing reservation tests demonstrates selected application behavior, not that every dependency supports forced GIL-free execution or that the lock is unnecessary. Identify the option/import that enabled the GIL, verify exact extension support, retain the application's synchronization, and rerun correctness under an intentionally supported GIL-disabled configuration. Only then run controlled representative performance tests. Neither the build flag nor passing tests supplies a speedup figure.

The runtime tells you which execution mechanisms are present; the application must still preserve its own decisions and ownership rules. Keep those claims separate, and a Python upgrade becomes an experiment with evidence rather than a change of folklore.

## Sources

- Python Software Foundation, [Python 3.13: experimental free-threading HOWTO](https://docs.python.org/3.13/howto/free-threading-python.html) and [Python 3.14: free-threading HOWTO](https://docs.python.org/3.14/howto/free-threading-python.html). Support build/runtime probes, optional runtime GIL enabling, extension-triggered fallback, and container-lock limitations for the stated versions.
- Python Steering Council/PEP authors, [PEP 779: Criteria for supported status for free-threaded Python](https://peps.python.org/pep-0779/), accepted for Python 3.14 in 2025. Supports the distinction between supported optional status and making free-threading the default. No PEP benchmark figures are used as this service's measurements.
- Python Software Foundation, [Python 3.13: Thread state and the GIL](https://docs.python.org/3.13/c-api/init.html#thread-state-and-the-global-interpreter-lock) and [C API extension support for free threading](https://docs.python.org/3.13/howto/free-threading-extensions.html). Support conventional interpreter execution constraints, release around appropriate native work, and extension compatibility declarations/limitations.
- Python Software Foundation, [Python 3.13: sys._is_gil_enabled](https://docs.python.org/3.13/library/sys.html#sys._is_gil_enabled). Defines the runtime probe used by this CPython-qualified diagnostic. It is not treated as a portable API for every Python implementation.

Verification: executed on Linux with conventional CPython 3.13.11 (build flag 0, GIL enabled), free-threaded CPython 3.13.10 (flag 1, GIL disabled), and the same free-threaded executable with -X gil=1 (flag 1, GIL enabled). pytest 9.0.2 passed all 28 cases in each configuration: 11 diagnostic/guard cases plus 17 reused reservation cases, for 84 passing matrix executions. Mode checks before/after each suite and separate math/sqlite3/_sqlite3 import audits retained the expected runtime state. The guided probe ran in all 3 modes; matching/mismatching CLI guards were exercised by the suite. All 6 primary URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, exact reused-code correspondence, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Python 3.14 execution, unsupported-extension fallback, native-library compatibility beyond the selected imports, production workload performance, and exhaustive schedule exploration were not verified. No speedup or memory ratio was measured.

Verified on: 2026-12-10
