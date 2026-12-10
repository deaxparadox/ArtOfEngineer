<a id="topic-2-4-3"></a>

# 2.4.3 Mocking

A summary test calls a remote model service. Today it passes; tomorrow the same prompt produces different text, an account runs out of credit, or the network fails. You want to test whether your application sends the right request and handles a timeout. A live request makes those questions expensive and difficult to control.

Replace the service at the application's boundary, and those decisions become reproducible. The danger is equally important: a replacement can agree with your assumptions while the real service disagrees. Good mocking makes a particular claim easier to investigate and leaves the remaining claims visible.

**Scope:** [2.4.3 Mocking](README.md#topic-2-4-3): test doubles, explicit dependency injection, Mock and autospec, patch lookup and lifetime, side effects, interaction assertions, mutable call arguments, monkeypatch, AsyncMock, and evidence boundaries. Async pytest configuration belongs to [2.4.4](README.md#topic-2-4-4); the wider testing strategy belongs to [2.4.5](README.md#topic-2-4-5).

**Prerequisites:** references and aliasing from [2.1.1](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1), exceptions from [2.1.17](QA-2.1.17-exceptions.md#topic-2-1-17), fixtures from [2.4.1](QA-2.4.1-pytest-fixtures.md#topic-2-4-1), and case tables from [2.4.2](QA-2.4.2-parametrized-tests.md#topic-2-4-2). The async example also uses coroutine ownership from [2.3.1](QA-2.3.1-event-loop-and-coroutines.md#topic-2-3-1).

**Setup:** CPython 3.13.11 and pytest 9.0.2. unittest.mock is in Python's standard library; no pytest-mock plugin is required. All service scenarios here are hypothetical. No provider SDK, credentials, or network access is needed.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
```

Save each guided module separately. Later, assemble the complete project using its exact file names and run tests from that project's root. The examples use synchronous pytest tests; one calls asyncio.run explicitly, so it does not require pytest-asyncio.

## 2.4.3.1 Replace one uncertainty while keeping application logic real

Suppose summarize receives text, trims surrounding whitespace, sends the result to a generator with a fixed output limit, and returns the generated text after trimming it. For input `"  notes  "`, a generator that returns `"  brief  "` should produce `"brief"`. Empty input must fail before a paid request is made.

The simplest controlled dependency is an ordinary function. Save this as the independent module `test_injection.py`:

```python
import pytest


def summarize(text, generate):
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("text must not be blank")
    return generate(cleaned, max_tokens=80).strip()


def test_result_and_request():
    requests = []

    def fixed_answer(prompt, *, max_tokens):
        requests.append((prompt, max_tokens))
        return "  brief  "

    assert summarize("  notes  ", fixed_answer) == "brief"
    assert requests == [("notes", 80)]


def test_blank_does_not_send():
    def forbidden(*args, **kwargs):
        raise AssertionError("blank input reached generator")

    with pytest.raises(ValueError, match="blank"):
        summarize("   ", forbidden)
```

Trace the successful path. cleaned becomes `"notes"`; fixed_answer records `("notes", 80)`; its return value becomes `"brief"` after stripping. The failure path stops at the blank check, so forbidden never runs. We have replaced the remote boundary while executing the application's transformation and decision logic.

Passing generate explicitly is **dependency injection**: the caller chooses the collaborator. A **test double** is any replacement used for testing. Common vocabulary distinguishes a **stub**, which supplies configured answers; a **spy**, which records interactions; a **fake**, which implements a simplified working system; and a **mock**, which supports expectations about interactions. These roles overlap in practice: fixed_answer supplies an answer and records a request. Python's Mock can perform several of these roles.

A fake document store might genuinely insert and retrieve records in a dictionary. That can be more useful than configuring a long chain of Mock return values when the test concerns state transitions. It still does not reproduce database constraints, isolation, or persistence. Pick the replacement whose behavior is small enough to understand and strong enough for the question.

**Try it:** what does replacing summarize itself with a function returning `"brief"` establish?

**Answer:** it establishes nothing about summarize's input validation, request, or output processing. Keep the behavior under investigation real; replace the collaborator whose uncertainty obstructs that investigation.

## 2.4.3.2 Give the replacement an interface, not unlimited permission

A plain Mock accepts many attributes that your real object may not have. A misspelled collaborator method can become another mock instead of exposing a bug. Its default return value can also be another mock, so forgetting to configure a realistic result may let surprisingly meaningless operations continue.

For our generator boundary, first write the callable contract. The star in its signature makes max_tokens keyword-only. The annotation describes a string result; it does not itself enforce that type at runtime.

The next block is a partial construction step, completed in the project below:

```python
# Partial fragment: imports and application use follow below.
def generate(prompt: str, *, max_tokens: int) -> str:
    raise NotImplementedError("configure a real generator adapter")
```

`create_autospec(generate, spec_set=True)` constructs a replacement checked against that callable's signature. Calling it without max_tokens fails rather than silently accepting an impossible request. For an object, spec limits readable attributes to the specification, spec_set also restricts assigning unknown attributes, and autospec adds signature checking for supported callables. Autospec is not a runtime type checker: a correctly shaped call can still contain a wrong type or an invalid value.

Configure a concrete string return_value because our application calls strip on the result. After the action, `assert_called_once_with("notes", max_tokens=80)` verifies both the call count and arguments. `assert_called_with` alone only checks the most recent call; it would miss an unwanted duplicate request with the same arguments.

Autospec also has limits when discovering an object. Attributes created only by an instance constructor may be absent from a class specification, and inspecting properties or other descriptors can execute their code. Prefer a small, safely inspectable interface; use a representative instance only when constructing and inspecting it is safe. A stricter double catches local interface drift, not every mismatch with a remote system.

For a class replacement, remember that invoking the patched class produces its return_value. Methods on the constructed instance are configured on that object, not on the mock representing the class constructor. MagicMock additionally supports many special operations such as context-manager methods; convenience does not make its default behavior realistic. Prefer a narrow callable or small object boundary over a deeply nested invented SDK response.

**Try it:** if autospec accepts `generate(7, max_tokens=-1)`, has it verified the provider contract?

**Answer:** no. The signature has the right shape. Neither the string annotation nor a provider's allowed token range is enforced by that signature check. Application validation and adapter tests must establish those separate requirements.

## 2.4.3.3 Patch the reference the caller will actually read

Explicit injection is easiest when you control the design. Existing code may import its dependency at module scope. To test that code, temporarily replace the imported name. This is **patching**: changing a binding for a controlled interval, then restoring it.

Our project will contain generator_adapter.py with generate, and summary.py with `from generator_adapter import generate`. Importing this way binds a name in summary to the current function object. Later replacement of generator_adapter.generate does not rewrite summary.generate.

```text
before patch:
  adapter.generate ----> original function
  summary.generate ----> original function

patch adapter.generate:
  adapter.generate ----> replacement
  summary.generate ----> original function

patch summary.generate:
  summary.generate ----> replacement
```

The last patch reaches the name summarize looks up when it runs. If summary instead used `import generator_adapter` and called `generator_adapter.generate(...)`, the lookup path would change accordingly. Resolve the expression the caller executes rather than memorizing a package name.

We will use `with patch("summary.generate", autospec=True) as replacement:`. The context manager provides a replacement and restores the old binding when the block exits, including when an assertion raises. Context-manager syntax also avoids confusion about the argument order of stacked patch decorators; their injected mocks follow the decorators from the bottom upward.

Restoration is not concurrency isolation. While the patch is active, other code reading that same module attribute can see it. A reference saved earlier in a closure, a default argument, or another alias is not rewritten. In particular, `def summarize(text, generate=generate)` captures its default when the function is defined; patching a later module binding does not replace that saved default. Prefer explicit arguments or a call-time lookup when those are the intended control points.

**Try it:** generator_adapter.generate deliberately raises NotImplementedError. What should happen if the test patches only generator_adapter.generate after summary has imported it?

**Answer:** summary still calls the original function and raises. The complete suite verifies this wrong-target case without making an accidental network request.

## 2.4.3.4 Make failure behavior an explicit sequence

Suppose a transient timeout should permit one retry. **Transient** means a failure that may disappear on a later attempt; it does not mean that every timeout is safe to retry. We will handle only built-in TimeoutError, make at most two calls, and allow other exceptions to propagate.

Develop the control flow before configuring its test double:

```python
# Partial function body; complete definition appears below.
for attempt in range(2):
    try:
        answer = generate(cleaned, max_tokens=80)
    except TimeoutError:
        if attempt == 1:
            raise
    else:
        return answer.strip()
```

range(2) yields zero and one. A first timeout enters the exception branch with attempt zero and reaches the next loop iteration. A second timeout executes bare raise, preserving that exception. A successful call enters else and returns; an unrelated exception has no matching handler and leaves immediately. Output processing is outside the protected call's exception handler, so a defect while stripping an answer is not mistaken for a generator timeout.

For the retry test, set side_effect to `[TimeoutError("temporary"), "  brief  "]`. On the first call the mock raises the exception; on the second it returns the string. We then assert the exact call_args_list, a list of recorded argument descriptions built with call. Checking only that the final result is brief could miss an unwanted third call. An exhausted iterable side_effect raises StopIteration for a synchronous mock; an accidental extra call should not quietly produce another successful response.

For this hypothetical remote operation, retrying may duplicate compute and billing: the remote side might have finished before the response was lost. The example establishes a two-attempt application policy only. It has no deadline, delay, backoff, idempotency guarantee, or provider-specific error classification. Real adapters need a deliberate policy for those constraints; this deterministic example does not establish one.

**Predict before reading the tests:** for two timeouts, is the final outcome fallback text or an exception? Does ValueError trigger a second attempt?

**Answer:** the second TimeoutError propagates. ValueError propagates after one call because the handler is deliberately narrow. Returning a fabricated summary on arbitrary failure would conceal missing output rather than verify recovery.

## 2.4.3.5 Complete runnable project

Create the following files in a fresh directory. The adapter deliberately fails unless replaced: it is an explicit boundary placeholder, not a working provider integration. The application itself, including validation and retry logic, remains executable and real.

```text
mocking-demo/
  generator_adapter.py
  summary.py
  test_summary.py
  test_mock_semantics.py
```

```python file=generator_adapter.py
def generate(prompt: str, *, max_tokens: int) -> str:
    raise NotImplementedError("configure a real generator adapter")
```

```python file=summary.py
from generator_adapter import generate


def summarize(text: str) -> str:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("text must not be blank")
    for attempt in range(2):
        try:
            answer = generate(cleaned, max_tokens=80)
        except TimeoutError:
            if attempt == 1:
                raise
        else:
            return answer.strip()
    raise AssertionError("unreachable retry state")
```

```python file=test_summary.py
from unittest.mock import call, patch
import pytest
import generator_adapter
import summary


def test_success_and_restoration():
    original = summary.generate
    with patch("summary.generate", autospec=True) as generate:
        generate.return_value = "  brief  "
        assert summary.summarize("  notes  ") == "brief"
        generate.assert_called_once_with("notes", max_tokens=80)
    assert summary.generate is original


@pytest.mark.parametrize("text", ["", "  ", "\n\t"])
def test_blank_never_requests(text):
    with patch("summary.generate", autospec=True) as generate:
        with pytest.raises(ValueError, match="blank"):
            summary.summarize(text)
        generate.assert_not_called()


def test_timeout_then_success():
    with patch("summary.generate", autospec=True) as generate:
        generate.side_effect = [TimeoutError("temporary"), "  brief  "]
        assert summary.summarize(" notes ") == "brief"
        assert generate.call_args_list == [
            call("notes", max_tokens=80),
            call("notes", max_tokens=80),
        ]


def test_second_timeout_propagates():
    first = TimeoutError("first")
    second = TimeoutError("second")
    with patch("summary.generate", autospec=True) as generate:
        generate.side_effect = [first, second]
        with pytest.raises(TimeoutError) as caught:
            summary.summarize("notes")
        assert caught.value is second
        assert generate.call_count == 2


def test_other_errors_are_not_retried():
    with patch("summary.generate", autospec=True) as generate:
        generate.side_effect = ValueError("bad configuration")
        with pytest.raises(ValueError, match="configuration"):
            summary.summarize("notes")
        generate.assert_called_once_with("notes", max_tokens=80)


def test_wrong_namespace_does_not_replace_imported_alias():
    original = summary.generate
    with patch("generator_adapter.generate", autospec=True) as generate:
        generate.return_value = "brief"
        assert generator_adapter.generate is not original
        assert summary.generate is original
        with pytest.raises(NotImplementedError, match="adapter"):
            summary.summarize("notes")
        generate.assert_not_called()


def test_patch_restores_after_exception():
    original = summary.generate
    with pytest.raises(RuntimeError, match="test interrupted"):
        with patch("summary.generate", autospec=True):
            raise RuntimeError("test interrupted")
    assert summary.generate is original
```

The blank-input table contributes three cases. Together these functions contribute nine application cases. They establish transformed output, request arguments, no call on blank input, bounded retry, exception identity, wrong-target behavior, and restoration. The next file adds focused framework checks developed in the following sections.

## 2.4.3.6 Preserve the evidence you actually meant to record

Mock call records contain references to arguments. Suppose you pass `{"labels": []}` to a recorder, then append urgent to that same dictionary's list. Inspecting the earlier call now shows urgent too. The mock did not take a historical snapshot.

When the contract concerns values at call time, capture them deliberately. The first two tests below use deepcopy to snapshot this small nested data structure inside side_effect. That is suitable for these lists and strings; arbitrary database connections, generators, or live SDK clients do not become meaningful snapshots merely because deepcopy exists. Another option is a purpose-built immutable record containing only the fields the contract needs.

For configuration, pytest's monkeypatch fixture can replace an environment entry and restore it at teardown. Its context method permits a shorter interval that we can verify inside one test. A restored environment variable does not undo a configuration value that another module already cached during import. Avoid patching broad built-in operations when replacing a narrow application boundary would suffice.

The final test demonstrates a different distinction: an async mock can be called without being awaited. A call assertion alone cannot establish that the asynchronous operation ran. AsyncMock's await-specific assertions check that separate action. Here asyncio.run owns a new loop and awaits the exact coroutine we created; this pattern is for ordinary synchronous tests, not for code already running inside an event loop.

```python file=test_mock_semantics.py
import asyncio
from copy import deepcopy
import os
from unittest.mock import AsyncMock, Mock, create_autospec
import pytest
from generator_adapter import generate


def test_calls_retain_references():
    record = Mock()
    payload = {"labels": []}
    record(payload)
    payload["labels"].append("urgent")
    assert record.call_args.args[0] is payload
    assert record.call_args.args[0] == {"labels": ["urgent"]}


def test_explicit_snapshot_captures_call_time_value():
    snapshots = []
    record = Mock(side_effect=lambda value: snapshots.append(deepcopy(value)))
    payload = {"labels": []}
    record(payload)
    payload["labels"].append("urgent")
    assert snapshots == [{"labels": []}]


def test_autospec_checks_shape_not_annotation():
    replacement = create_autospec(generate, spec_set=True)
    replacement.return_value = "brief"
    with pytest.raises(TypeError):
        replacement("notes")
    with pytest.raises(TypeError):
        replacement("notes", tokens=80)
    assert replacement(7, max_tokens=-1) == "brief"


def test_spec_set_rejects_unknown_object_attributes():
    class Generator:
        def generate(self, prompt, *, max_tokens):
            return "real"

    replacement = create_autospec(Generator, instance=True, spec_set=True)
    with pytest.raises(AttributeError):
        replacement.genrate("notes", max_tokens=80)
    with pytest.raises(AttributeError):
        replacement.unexpected = True
    with pytest.raises(TypeError):
        replacement.generate("notes")


def test_exhausted_side_effect_is_not_another_success():
    replacement = Mock(side_effect=["only result"])
    assert replacement() == "only result"
    with pytest.raises(StopIteration):
        replacement()
    assert replacement.call_count == 2


def test_monkeypatch_context_restores_configuration(monkeypatch):
    key = "SDE_MOCKING_MODEL"
    before = os.environ.get(key)
    with monkeypatch.context() as context:
        context.setenv(key, "test-model")
        assert os.environ[key] == "test-model"
    assert os.environ.get(key) == before


def test_async_call_is_distinct_from_await():
    async def generate_async(prompt, *, max_tokens):
        return "real"

    replacement = AsyncMock(spec=generate_async, return_value="brief")
    pending = replacement("notes", max_tokens=80)
    replacement.assert_called_once_with("notes", max_tokens=80)
    replacement.assert_not_awaited()
    assert asyncio.run(pending) == "brief"
    replacement.assert_awaited_once_with("notes", max_tokens=80)
```

The async test uses spec to describe its collaborator; it does not claim that this choice alone enforces every call signature. For signature enforcement, use create_autospec on the async function and verify await behavior as well. AsyncMock is a substitute for an async callable, not automatically a realistic async iterator, streaming connection, or cancellation protocol.

Run the complete project from its root with:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Place the prepared .venv in that root, or use the absolute path to its Python executable. Expected result: 16 passing cases, comprising nine application cases and seven framework checks. Disabling plugin auto-loading excludes unrelated installed entry-point plugins; it does not disable pytest's built-in fixtures.

## 2.4.3.7 Choose assertions that survive useful change

The result assertion asks whether the application returned the right text. The interaction assertion asks whether it obeyed a boundary contract: cleaned input, output limit, and permitted call count. Both matter here. Asserting every private helper call or the precise order of unrelated internal operations would instead make a harmless refactor break the suite.

| Question | Useful evidence | Evidence still missing |
| --- | --- | --- |
| Does blank input avoid a request? | Real validation plus assert_not_called | Adapter/network behavior |
| Is a timeout retried once? | Controlled exception sequence and exact calls | Whether a real error is classified as TimeoutError |
| Does an adapter parse a response? | Real adapter plus controlled transport response | Live provider compatibility |
| Is generated text useful? | Task-specific evaluation with real model outputs | Not answered by a fixed mock string |

A **contract test** checks that a boundary agrees with the interface its consumer relies on. For a real adapter, exercise serialization and response parsing with controlled transport responses, including malformed payloads and mapped exceptions. Where appropriate, add an explicitly authorized live compatibility check with bounded cost and protected credentials. A locally autospecced placeholder cannot detect that a provider renamed a response field or changed an authentication requirement.

Mocks can reduce test latency and request charges, but those savings say nothing about model quality or actual service latency. Never copy secret tokens or sensitive prompts into expected-call assertions that may appear in failure logs. Avoid building a fake provider that reimplements so much logic it becomes a second production system needing its own large verification effort.

**Independent exercise:** a developer changes the application to call generate three times, returns the final answer, and changes the test to assert only `generate.called`. Another developer proposes replacing the entire summary module with a mock to make the tests stable. Explain the defect each proposal would hide. Then choose a test for a provider returning malformed JSON.

**Solution:** called establishes at least one call, so it misses the two-attempt limit and extra charge exposure. Replacing summary removes the application behavior being investigated, including validation and recovery. Keep the exact call list or count for the retry contract. Malformed JSON belongs in a test executing the real adapter against a controlled transport response; mocking that adapter to return a string would skip the parser whose failure behavior needs investigation.

A replacement is useful when you can say exactly which uncertainty it removes and which behavior still runs. Make that boundary explicit, and a passing test becomes a defensible piece of evidence rather than an agreement between two invented stories.

## Sources

- Python Software Foundation, [Python 3.13: unittest.mock](https://docs.python.org/3.13/library/unittest.mock.html). API reference for Mock, autospec, specs, side_effect, call assertions, patch lookup/lifetime, class return values, and AsyncMock. Local examples verify these behaviors on CPython 3.13.11; the versioned documentation may receive later 3.13 maintenance updates.
- Python Software Foundation, [Python 3.13: unittest.mock examples](https://docs.python.org/3.13/library/unittest.mock-examples.html). Supports construction patterns and the mutable-argument reference pitfall, including deliberate call-time copying.
- pytest maintainers, [pytest 9.0: How to monkeypatch/mock modules and environments](https://docs.pytest.org/en/9.0.x/how-to/monkeypatch.html). Supports environment replacement, scoped contexts, restoration, and narrow patch boundaries. Tested with pytest 9.0.2.

Verification: on CPython 3.13.11 with pytest 9.0.2 and unrelated plugin auto-loading disabled, the independent injection module passed 2 cases. The complete project collected and passed all 16 cases, including wrong-target patching, exception-path restoration, timeout exhaustion, autospec restrictions, argument snapshots, scoped environment restoration, and await-specific assertions. The three primary source links, relative links and anchors, numbering, and ASCII diagram widths were checked. No real provider, transport adapter, third-party test plugin, concurrent patch consumer, or model-quality evaluation was exercised.

Verified on: 2026-12-10
