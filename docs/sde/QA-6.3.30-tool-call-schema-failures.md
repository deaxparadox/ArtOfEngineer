<a id="topic-6-3-30"></a>
# 6.3.30 Tool-call and schema failures

Guide starts telling editors that it cannot check the indexing status of their manuals. The model response contains a tool proposal, but the executor reports a validation error. A **schema** defines the fields and types a request must contain. Determine whether the failure came from no call being available, the proposed arguments, or the service that executes an accepted call.

## 6.3.30.1 Read the outcome at each side of the call

Compare the tool definition sent with the request, the completed model call item, its parameters, the server's validation result, and the tool response returned under the same call ID. An incomplete streamed argument should be assembled before it is used. A refusal or a truncated response needs its own outcome handling. A valid request that reaches the tool and times out is a dependency problem. In this incident the model sends `document_id` from an older schema while the executor requires `source_id`. The selector and model are producing a call, but two independent deployments disagree about its contract.

## 6.3.30.2 Restore a compatible contract and keep execution checks

Pause exposure to the mismatched version and use the compatible tool definition and handler as a pair. Keep tool schemas versioned and generated from the server contract where practical. Test compatibility before deployments can overlap. On OpenAI endpoints where strict function schemas are supported and enabled, they help constrain the structure. Authorization, business rules, and existence checks still require application enforcement. Reject an invalid proposal or request one bounded correction where it is appropriate. For side-effecting operations, reconcile any prior execution before asking the model to issue another call.

Verify allowed and unavailable requests, coercion pitfalls, incomplete responses, and result-to-call correlation. Track the stage and reason for failures so a schema mismatch does not get folded into an undifferentiated tool error.

## 6.3.30.3 Run the smallest local boundary

Use Python 3.13 and run `python code/6.3.30/validate_tool_arguments.py` from `docs/sde`. The parser reads JSON, checks that its keys match the two expected fields, and returns a source ID and positive revision. Python treats booleans as integers in some number operations, so the example checks the exact type of `revision`. The same valid arguments become the trusted tenant's `(tenant, source_id, revision)` key in the executor. An entitlement set from the server determines whether that key is available. The Acme fixture succeeds and the same arguments for Beta return `unavailable`. The example uses direct fixtures and no model, network requests, or general schema engine. [validate_tool_arguments.py](code/6.3.30/validate_tool_arguments.py)

```python file=validate_tool_arguments.py
"""Check Guide's read-only tool boundary with local fixtures."""

import json


def parse_lookup(arguments: str) -> tuple[str, int]:
    payload = json.loads(arguments)
    if not isinstance(payload, dict) or payload.keys() != {"source_id", "revision"}:
        raise ValueError("expected source_id and revision")
    source_id = payload["source_id"]
    revision = payload["revision"]
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be a non-empty string")
    if type(revision) is not int or revision < 1:
        raise ValueError("revision must be a positive integer")
    return source_id, revision


def read_index_status(
    arguments: str,
    tenant: str,
    allowed: set[tuple[str, str, int]],
    index_status: dict[tuple[str, str, int], str],
) -> str:
    source_id, revision = parse_lookup(arguments)
    key = (tenant, source_id, revision)
    if key not in allowed:
        return "unavailable"
    return index_status.get(key, "unavailable")


def main() -> None:
    index_status = {("acme", "manual", 42): "indexed", ("beta", "manual", 42): "pending"}
    allowed = {("acme", "manual", 42)}
    current = '{"source_id":"manual","revision":42}'
    assert read_index_status(current, "acme", allowed, index_status) == "indexed"
    assert read_index_status(current, "beta", allowed, index_status) == "unavailable"
    assert read_index_status(
        '{"source_id":"manual","revision":43}', "acme", allowed, index_status
    ) == "unavailable"

    for arguments, expected in (
        ('{"document_id":"manual","revision":42}', "expected source_id and revision"),
        ('{"source_id":"manual","revision":true}', "revision must be a positive integer"),
        ('{"source_id":"","revision":42}', "source_id must be a non-empty string"),
    ):
        try:
            parse_lookup(arguments)
        except ValueError as exc:
            assert str(exc) == expected
        else:
            raise AssertionError(f"expected argument rejection for {arguments}")

    print("Current schema accepted. Invalid shape and unavailable lookups handled.")


if __name__ == "__main__":
    main()
```

## 6.3.30.4 Try it with a valid but unavailable source

Arguments pass the schema and the indexed document exists, but the editor cannot access it. Do you treat this as a malformed model request and ask the model to retry?

**Worked answer.** The executor should deny access or return the product's unavailable result without exposing document details. A valid argument shape establishes only that the request can be understood. It grants no permission to act on that resource.

## Sources

- OpenAI. Tool invocation lifecycle, argument assembly, schema constraints, and result correlation. [Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- OpenAI. Handling refusals and incomplete output alongside structured schemas. [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

Verified on: 2026-12-28
