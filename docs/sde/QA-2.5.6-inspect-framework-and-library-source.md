<a id="topic-2-5-6"></a>

# 2.5.6 Inspect framework and library source when behavior is unclear

A helper passes `headers={}` because its author wants a request without the client's default API-key header. A captured request still contains that header. Another helper passes `timeout=None` expecting the usual timeout, but the request's timeout settings are now disabled. The function signatures were familiar; the meanings of empty, omitted, and None were not.

Reading source is useful when it answers a precise behavioral question. The skill is to identify the code actually running, follow the smallest relevant path, predict its result, and test that prediction. Browsing an unrelated release or copying a private helper into application code does not establish that understanding.

**Scope:** [2.5.6 Inspect framework and library source when behavior is unclear](README.md#topic-2-5-6): runtime identity, installed metadata versus imported objects, documentation/source evidence, signatures and sentinels, targeted call-path tracing, public/private boundaries, controlled probes, and regression decisions. The next section begins concurrency correctness at [2.6.1](README.md#topic-2-6-1).

**Prerequisites:** [2.5.1 Dependency boundaries](QA-2.5.1-project-structure-and-dependency-boundaries.md#topic-2-5-1), [2.5.2 Reproducible environments](QA-2.5.2-reproducible-environments.md#topic-2-5-2), [2.5.5 Client lifecycles](QA-2.5.5-sync-and-async-client-lifecycles.md#topic-2-5-5), and [2.4.3 Mocking](QA-2.4.3-mocking.md#topic-2-4-3). Basic Python imports, dictionaries, and method calls are assumed; inspection tools are introduced below.

**Setup:** CPython 3.13.11, HTTPX 0.28.1, pytest 9.0.2, Linux. Save files in a fresh scratch directory. Installation needs network access; all requests use HTTPX MockTransport, a controlled in-memory request/response boundary. No credentials or remote service are involved. The example API-key value is a public fixture.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install httpx==0.28.1 pytest==9.0.2
```

## 2.5.6.1 Turn uncertainty into competing predictions

Start with one question: when a client has default headers, does an empty request dictionary replace them or add no changes to them? Those predict different outgoing requests. A minimal observation is more useful than an application-wide trace containing unrelated retries, middleware, and provider SDK layers.

Run this independent guided script:

```python
import httpx

with httpx.Client(headers={"X-Api-Key": "public-fixture"}, trust_env=False) as client:
    request = client.build_request("GET", "https://example.invalid/check", headers={})
    assert "X-Api-Key" in request.headers
    assert client.headers["X-Api-Key"] == "public-fixture"
print("empty request headers retained the client header")
```

build_request constructs an HTTPX Request without sending it. The expected output tells us which prediction matched: an empty mapping did not erase the client header. The assertion does not print a credential value. It establishes construction behavior for this client, not the final network bytes after every possible authentication hook or redirect.

The next question is causal: where does the default survive? The public Clients documentation describes merging client/request headers. That is already a reason to stop assuming that every keyword argument replaces an entire configuration object. We will inspect the installed implementation to understand the exact mechanism and its boundaries.

**Try it:** if the request dictionary contains only X-Mode, should an unrelated client X-Api-Key disappear?

**Answer:** not under a merge rule. The new key affects its own entry while the unrelated default remains. The regression suite below checks empty, omitted, and overriding headers separately instead of treating them as synonyms.

## 2.5.6.2 Establish which code is in front of you

A **distribution version** is package metadata visible to an installer, such as HTTPX 0.28.1. An **import origin** is the module/object location Python actually loaded. These can disagree with your expectation because the shell selected another interpreter, a checkout shadows the installation, or a wrapper/replacement changed the callable.

Use the intended interpreter explicitly. importlib.metadata.version reads a distribution's metadata; a module's __file__ identifies its reported location. Neither fact alone proves unmodified code or trustworthy provenance. Record both before comparing a bug with an upstream source tag.

```python
import importlib.metadata
import inspect
import sys
import httpx

print("interpreter:", sys.executable)
print("distribution:", importlib.metadata.version("httpx"))
print("import origin:", httpx.__file__)
print("method source:", inspect.getsourcefile(httpx.Client.build_request))
```

Expected version is 0.28.1; absolute paths vary with installation. Inspecting the specific method avoids assuming that a publicly re-exported class is defined in the public package's initialization file. Distribution names and import names need not be identical, as the packaging lesson explained.

A **source tag** identifies a selected upstream revision by name. Use the matching release to investigate, then compare it with the installed artifact where exact identity matters. A tag is a useful locator, not a cryptographic guarantee against local patching or a mutable remote repository. Retaining an artifact digest or immutable revision strengthens that evidence.

Do not paste full environment dumps, authorization values, request bodies, or traceback locals into a public issue. For this question, interpreter/version, method location, a small public-fixture reproduction, and observed header presence are enough. Inspecting a package imports it, which executes its initialization; use a disposable environment for code you are not already prepared to execute.

## 2.5.6.3 Follow data through one relevant branch

inspect.signature displays the accepted parameters and defaults. inspect.getsourcelines returns source lines plus their starting line number; inspect.getsourcefile locates the file. With a Python function, these tools let you read the actual method instead of searching the whole dependency tree for a familiar word.

For this installation, start at Client.build_request, then follow its header-merging helper. In 0.28.1 that helper is named _merge_headers. The leading underscore marks an implementation detail: it is a reading target, not an API our application should call.

```python
# Partial investigation commands; the reusable inspector follows below.
method = httpx.Client.build_request
lines, first_line = inspect.getsourcelines(method)
print(inspect.signature(method))
for number, line in enumerate(lines, start=first_line):
    print(f"{number}: {line}", end="")
```

Read that local output in your own installation. Do not depend on the exact displayed line numbers in application code; they identify a particular source copy. The important trace is the changing data:

```text
client headers:    X-Api-Key, X-Mode=client
request headers:  X-Mode=request
        |
        v
copy client header collection
        |
        v
update the copy with request headers
        |
        v
request has: X-Api-Key, X-Mode=request
client still has: X-Api-Key, X-Mode=client
```

The helper creates a new Headers collection from client headers and updates that copy. An empty mapping adds/replaces nothing. A request X-Mode value overrides that header in the constructed collection without changing the client's X-Mode. Headers is HTTPX's header-aware collection, not just an arbitrary dict; avoid generalizing this branch to cookies, URLs, or every other option without reading their own rules.

If you need finer detail, follow Headers.update in the same installed release. Stop when the mechanism explains your prediction and relevant edge cases. Opening transport sockets, TLS, or event-loop implementations would add no evidence to this header-copy question.

**Try it:** would assigning an empty dictionary to the local variable headers inside your wrapper erase a header already stored on the client?

**Answer:** no. It changes the wrapper's argument, not the client's configuration or the library's merge rule. Test the constructed Request rather than trusting the variable's name or emptiness.

## 2.5.6.4 Compare omitted values with explicit None

A **sentinel** is a distinct marker representing a special state such as “use the configured default.” It lets an API distinguish omission from a meaningful user-supplied value. In HTTPX 0.28.1, the timeout default in build_request is a use-client-default sentinel; passing None is a different branch.

Follow this branch only when no timeout entry was already supplied in request extensions, the auxiliary metadata mapping carried by a Request. The ordinary calls in this lesson do not supply custom extensions. Omission selects the client's Timeout object; an explicit timeout value is interpreted separately. None represents disabled timeout phases here.

For a client configured with read/write defaults of five seconds, connect of one second, and pool of half a second:

| Request construction | Selected connect/read/write/pool values |
| --- | --- |
| timeout omitted | 1 / 5 / 5 / 0.5 |
| timeout=None | None / None / None / None |
| timeout=1.25 | 1.25 / 1.25 / 1.25 / 1.25 |

These are configuration observations, not measured elapsed times. The tests inspect the version-specific request timeout extension to verify our branch reading. A mock transport does not exercise real timer expiry, DNS, network inactivity, or pool waits. Those claims require a different experiment, such as the real pool test in 2.5.5.

The practical wrapper rule follows from the distinction: if the caller omitted a timeout, omit that argument when delegating too. A wrapper whose timeout defaults to None and always forwards it can accidentally disable the client's configured limits. Choose your own sentinel or conditionally construct keyword arguments; do not assume None means “leave unchanged” across all APIs.

## 2.5.6.5 Preserve a compact inspection record

Save inspect_installation.py below. Its report records version, import origin, signature, source location, starting line, and a SHA-256 digest of each containing file. A digest detects differing file contents; it does not establish publisher authenticity. The script deliberately records no client instance, header values, environment variables, or frame locals.

```python file=inspect_installation.py
import hashlib
import importlib.metadata
import inspect
import json
from pathlib import Path
import sys
import httpx


def describe(callable_object):
    path = inspect.getsourcefile(callable_object)
    if path is None:
        raise ValueError("no Python source file for this object")
    _, first_line = inspect.getsourcelines(callable_object)
    return {
        "qualified_name": callable_object.__qualname__,
        "signature": str(inspect.signature(callable_object)),
        "file": str(Path(path).resolve()),
        "first_line": first_line,
        "file_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
    }


def report():
    return {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "httpx_distribution": importlib.metadata.version("httpx"),
        "httpx_import": httpx.__file__,
        "objects": [describe(httpx.Client.build_request),
                    describe(httpx.Client._merge_headers),
                    describe(httpx.Headers.update)],
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
```

Run `.venv/bin/python inspect_installation.py`. The three entries connect the public construction method with the specific header helpers we read. The application-level experiment below never calls those private helpers; the diagnostic script intentionally depends on their 0.28.1 names and may need revision for another release.

Not every object has inspectable Python source. Compiled extension functions, dynamically produced functions, stripped deployments, or inaccessible source files can make source retrieval fail. inspect APIs can raise OSError or TypeError; this diagnostic intentionally lets those failures surface rather than invent a source location. For a native implementation, use its matching source/build symbols and a boundary experiment; a Python wrapper may reveal only part of the work.

Decorators introduce another distinction: inspect.signature normally follows a wrapped callable's metadata, whereas the executed wrapper may do work before forwarding. inspect.unwrap can help locate an advertised underlying callable, but unwrapping can also skip the wrapper behavior you are investigating. Follow the actual call and exception path; inspect a relevant wrapper and implementation separately when necessary.

## 2.5.6.6 Turn the finding into a small public-API correction

For a request that must omit one default header, HTTPX documents building a Request and modifying its headers before send. We will use that public path and a controlled transport that reports only whether X-Api-Key arrived and which X-Mode arrived. It never returns the fixture key's value.

```python file=request_probe.py
import httpx


def observe(request):
    return httpx.Response(200, json={
        "has_api_key": "X-Api-Key" in request.headers,
        "mode": request.headers.get("X-Mode"),
    })


def make_client():
    return httpx.Client(
        base_url="https://example.invalid",
        headers={"X-Api-Key": "public-fixture", "X-Mode": "client"},
        timeout=httpx.Timeout(5.0, connect=1.0, pool=0.5),
        transport=httpx.MockTransport(observe), trust_env=False,
    )


def fetch_without_default_key(client):
    request = client.build_request("GET", "/check")
    del request.headers["X-Api-Key"]
    return client.send(request).json()
```

This helper borrows the client, removes the header from one constructed request, and leaves client defaults intact. It assumes that default header exists and uses no separate auth mechanism that could re-add credentials. That limited contract is deliberate. For a real separation of identities or destinations, a dedicated credential-free client can be easier to audit; removing one header does not sanitize cookies, auth flows, redirects, or every credential source.

The minimal experiment answered our actual question without changing the installed library. A broad monkeypatch of _merge_headers would affect unrelated requests and bind the application to a private implementation. A source edit in site-packages could disappear on reinstall and make distribution metadata misleading. Prefer a supported call pattern, or a documented version upgrade/fix with regression evidence when the public behavior is defective.

## 2.5.6.7 Appendix: behavior and inspection checks

Save test_investigation.py beside the two modules above. Behavior tests check the public Request/client boundary. One explicitly version-scoped test checks the timeout extension because that internal representation is the branch under investigation. Inspection tests check the report, including what happens when the live method is replaced while installed metadata remains unchanged.

```python file=test_investigation.py
import importlib.metadata
import inspect
from pathlib import Path
import httpx
import pytest
from inspect_installation import describe, report
from request_probe import make_client, fetch_without_default_key


@pytest.mark.parametrize("arguments, expected_mode", [
    ({}, "client"), ({"headers": {}}, "client"),
    ({"headers": {"X-Mode": "request"}}, "request"),
])
def test_header_merge_behavior(arguments, expected_mode):
    with make_client() as client:
        request = client.build_request("GET", "/check", **arguments)
        assert request.headers["X-Api-Key"] == "public-fixture"
        assert request.headers["X-Mode"] == expected_mode
        assert client.headers["X-Mode"] == "client"
        observed = client.send(request).json()
        assert observed == {"has_api_key": True, "mode": expected_mode}


def test_one_request_can_remove_header_without_mutating_client():
    with make_client() as client:
        assert fetch_without_default_key(client) == {"has_api_key": False, "mode": "client"}
        assert client.headers["X-Api-Key"] == "public-fixture"
        assert client.get("/check").json()["has_api_key"] is True


@pytest.mark.parametrize("arguments, expected", [
    ({}, {"connect": 1.0, "read": 5.0, "write": 5.0, "pool": 0.5}),
    ({"timeout": None}, {"connect": None, "read": None, "write": None, "pool": None}),
    ({"timeout": 1.25}, {"connect": 1.25, "read": 1.25, "write": 1.25, "pool": 1.25}),
])
def test_timeout_branch_in_pinned_release(arguments, expected):
    assert importlib.metadata.version("httpx") == "0.28.1"
    with make_client() as client:
        request = client.build_request("GET", "/check", **arguments)
        assert request.extensions["timeout"] == expected


def test_report_records_real_source_and_signature():
    evidence = report()
    assert evidence["httpx_distribution"] == "0.28.1"
    assert len(evidence["objects"]) == 3
    for item in evidence["objects"]:
        assert Path(item["file"]).is_file()
        assert item["first_line"] > 0
        assert len(item["file_sha256"]) == 64
    assert "headers" in inspect.signature(httpx.Client.build_request).parameters


def test_live_replacement_changes_inspection_without_changing_metadata(monkeypatch):
    before = describe(httpx.Client.build_request)
    def replacement(self, *args, **kwargs):
        raise AssertionError("diagnostic replacement must not be called")
    monkeypatch.setattr(httpx.Client, "build_request", replacement)
    after = describe(httpx.Client.build_request)
    assert importlib.metadata.version("httpx") == "0.28.1"
    assert after["file"] == str(Path(__file__).resolve())
    assert after["file"] != before["file"]
    assert after["signature"] != before["signature"]


def test_builtin_source_failure_is_not_silently_fabricated():
    with pytest.raises(TypeError):
        inspect.getsource(len)
```

Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q`. Expected result: ten passing cases, seven behavior/configuration cases and three inspection cases. The controlled replacement is restored by pytest's monkeypatch fixture; it is not an application patch or an invocation of the replacement.

## 2.5.6.8 Apply the investigation method to frameworks and failures

In a framework, the path may pass through a decorator, middleware (code wrapping a request handler), dependency injection, a lifespan manager, and an underlying client. Write down the specific disputed behavior first: when an exception is translated, which scope owns a dependency, or whether a response iterator is closed after consumer exit. Locate the executing wrapper and follow only the relevant branch into its delegate.

A traceback shows a path an exception actually traversed, but not necessarily every earlier mutation or suppressed exception. A debugger breakpoint can inspect branch conditions, while a focused test can preserve the observation. Avoid interpreting elapsed time, one stack frame, or a log line as proof of the full lifecycle. Async task creation and callbacks can move work away from the synchronous stack; use explicit task/state evidence where required.

| Evidence | What it contributes | What it cannot establish alone |
| --- | --- | --- |
| Public versioned documentation | Intended supported behavior | That your loaded code matches it |
| Installed source and upstream revision | Mechanism for a particular implementation | Compatibility promises for future releases |
| Upstream test | Maintainer's tested scenario | Your wrapper/configuration/runtime behavior |
| Focused local reproduction | Observation under stated conditions | Every backend, race, or production deployment |
| Application regression test | Guard for the behavior your code needs | Correctness of unrelated private internals |

Compare releases only after identifying both versions and obtaining comparable reproductions. A change on an upstream main branch is not evidence that your installed release contains it. If source and documentation disagree, preserve the small reproducer, target details, and relevant revision; determine whether to adjust usage, pin a known release, upgrade with testing, or report a defect. Do not describe a workaround as a new library guarantee.

For GenAI SDKs, check the wrapper's retry/error/timeout mapping and then its underlying transport when the question crosses that boundary. A provider response or model inference may remain opaque even after local source is understood. Local client cancellation does not prove the provider cancelled generation; source inspection must stop claiming authority at the external system's boundary.

**Independent exercise:** a wrapper defaults timeout to None and always forwards it. A teammate cites the client's configured five-second timeout as proof every call is bounded, then suggests editing a private timeout helper in site-packages. Explain the investigation and a supported correction.

**Solution:** verify the loaded wrapper and client versions/locations, inspect the wrapper's actual delegation, and compare omitted versus explicit None in the installed client's branch. Use a controlled configuration probe to establish whether timeout phases are disabled; use a real transport experiment for actual timeout behavior. Make the wrapper distinguish omission and forward an override only when one is intended, then add regression tests. Avoid patching private installed code, and do not reinterpret a phase timeout as a total request deadline.

Reading source becomes valuable when it changes a prediction you can test. Keep the question narrow, the revision explicit, and the evidence tied to the boundary you actually observed.

## Sources

- Python Software Foundation, [Python 3.13: inspect](https://docs.python.org/3.13/library/inspect.html) and [importlib.metadata](https://docs.python.org/3.13/library/importlib.metadata.html). Support signatures, source retrieval/location failures, wrapper inspection, and distribution metadata versus import identity.
- Encode, [HTTPX: Clients, configuration merging and request instances](https://www.python-httpx.org/advanced/clients/). Supports the public merge rule and constructing/modifying a Request before sending; the example's correction uses those public interfaces.
- Encode, [HTTPX 0.28.1: client implementation](https://github.com/encode/httpx/blob/0.28.1/httpx/_client.py) and [header/model implementation](https://github.com/encode/httpx/blob/0.28.1/httpx/_models.py). Exact-release sources support the copied-header/update path and timeout-sentinel branch. Private names are used for diagnosis only.
- Encode, [HTTPX: Timeouts](https://www.python-httpx.org/advanced/timeouts/) and [Mock transports](https://www.python-httpx.org/advanced/transports/#mock-transports). Support explicit timeout disabling and the non-network observation boundary. No timer-expiry or remote-service result is inferred from the mock.

Verification: executed on Linux with CPython 3.13.11, HTTPX 0.28.1, and pytest 9.0.2, with unrelated plugin auto-loading disabled. Both independent guided scripts and the complete inspection report ran successfully. All 10 regression cases passed after the header cases were made to exercise actual omission, empty mapping, and override separately. Collection confirmed 7 behavior/configuration and 3 inspection cases. Installed _client.py and _models.py bytes matched the corresponding upstream 0.28.1 release files; their SHA-256 digests were computed during that comparison. All 7 primary URLs and applicable fragments, relative links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. No real network timeout, transport pool, provider behavior, alternate HTTPX release, or native-extension implementation was exercised; the installed-file comparison is not a publisher-authenticity proof.

Verified on: 2026-12-10
