<a id="topic-8-1-6"></a>
# 8.1.6 Structured output

Guide's interface adds two cards, one for badge validity and one for the approver. A paragraph is fine for a reader, but code that tries to extract the first number breaks when Guide opens with a date or describes the employee rule as a comparison. The application needs named fields and an explicit way to represent a fact it could not verify.

## 8.1.6.1 Decide what the application should be able to read

**Structured output** expresses the response in a defined shape. Guide can ask for a JSON object with `duration_days`, `duration_source`, `approver`, `approver_source`, and `status`. **JSON** is a text format for data values such as objects, strings, numbers, and `null`. A **schema** describes the keys and allowed types or values. The status can be `full`, `partial`, or `insufficient`. For a known duration, the numeric field counts days after issuance in this particular contract. For a caller who can read `C42` but cannot verify the approver, the two approver fields are `null`. JSON `null`, read as `None` in Python, explicitly marks the absence of that result. A missing field is a different shape.

For this restricted response, Guide expects the following data. The card can display a fixed explanation wherever the verified approver is absent. It can use the confirmed day count with a fixed “after issuance” label, instead of trying to find words and numbers in a paragraph.

```json
{
  "status": "partial",
  "duration_days": 7,
  "duration_source": "C42",
  "approver": null,
  "approver_source": null
}
```

A prompt that asks for JSON relies on the model to follow that instruction. A provider's JSON-only mode can constrain the syntax, while a supported strict schema mode can constrain allowed keys, types, and values. **Constrained decoding** limits the next tokens to those that can still form a valid result under the constraint. Check the provider's supported schema subset and model. For example, the OpenAI Responses API can take a strict JSON Schema in `text.format` for the final answer. Its Structured Outputs documentation requires all declared fields to be required and shows how to represent an absent value with a nullable field. A request can also be refused or end before the required object is complete. Handle those separately from a successful object whose `status` is `insufficient`. That status is a substantive answer about available evidence.

## 8.1.6.2 Check shape first, then check meaning

`duration_days: "7"` is valid JSON and fails Guide's integer-or-null schema. `duration_days: 30` has the correct type. It still fails for a contractor if the cited `C42` supports seven. A schema can enforce a data shape. Guide needs the exact current, authorized evidence to validate a value that depends on role, site, and date.

The local fixture moves through those checks in order. The provider adapter has already classified the outcome as completed, refused, or incomplete. Only a completed answer goes through JSON parsing and schema validation. `unique_fields` receives the decoder's ordered list of key-value pairs and rejects a repeated name before a later value can overwrite it. Then the JSON Schema validator checks the object, its fields, and the allowed types. The following partial fragment applies the substantive rule after that shape validation.

```python
value, source = payload[field], payload[source_field]
if value is None and source is None:
    continue
if evidence.get(source) != (field, value):
    raise ValueError(f"unsupported claim: {field}")
```

In the regular case, the trusted `evidence` mapping holds `C42` for `duration_days=7` and `W9` for `approver="shift supervisor"`. The tuple comparison catches both a wrong value and a citation that does not support that field. With `approver` and its source both null, the field is absent from the verified set. That only passes the completeness check when the caller's evidence leaves it unavailable. The fixture derives the allowable status from the count of verified fields. This keeps `status="full"` from appearing as a trusted conclusion simply because it was in the allowed list of values.

## 8.1.6.3 Run the two checks on the same fixtures

In a Python 3.13 virtual environment, install `jsonschema==4.25.1` and run the example from `docs/sde`. `Draft202012Validator` implements the JSON Schema Draft 2020-12 rules used in this fixture. Its `validate` method raises `ValidationError` on an invalid shape. The sample output records are prepared strings. The code neither calls a provider nor tests its constrained decoder. In production, choose a provider-compatible schema for generation and preserve the application-level checks when consuming the result.

```sh
python -m pip install 'jsonschema==4.25.1'
python code/8.1.6/validate_policy_answer.py
```

Runnable file [validate_policy_answer.py](code/8.1.6/validate_policy_answer.py).

```python file=validate_policy_answer.py
"""Validate a completed Guide fixture using jsonschema 4.25.1 and trusted facts."""

import json

from jsonschema import Draft202012Validator, ValidationError


ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["full", "partial", "insufficient"]},
        "duration_days": {"type": ["integer", "null"]},
        "duration_source": {"type": ["string", "null"]},
        "approver": {"type": ["string", "null"]},
        "approver_source": {"type": ["string", "null"]},
    },
    "required": ["status", "duration_days", "duration_source", "approver", "approver_source"],
    "additionalProperties": False,
}
VALIDATOR = Draft202012Validator(ANSWER_SCHEMA)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field: {key}")
        result[key] = value
    return result


def accept_answer(outcome, raw, evidence):
    if outcome != "completed":
        raise ValueError(f"no structured answer: {outcome}")
    payload = json.loads(raw, object_pairs_hook=unique_fields)
    VALIDATOR.validate(payload)

    verified = set()
    for field, source_field in (("duration_days", "duration_source"),
                                ("approver", "approver_source")):
        value, source = payload[field], payload[source_field]
        if value is None and source is None:
            continue
        if evidence.get(source) != (field, value):
            raise ValueError(f"unsupported claim: {field}")
        verified.add(field)

    if verified != {field for field, _ in evidence.values()}:
        raise ValueError("answer omits an available fact")
    status = ("insufficient", "partial", "full")[len(verified)]
    if payload["status"] != status:
        raise ValueError("status disagrees with verified facts")
    return payload


def main():
    Draft202012Validator.check_schema(ANSWER_SCHEMA)
    trusted = {"C42": ("duration_days", 7), "W9": ("approver", "shift supervisor")}
    full = {"status": "full", "duration_days": 7, "duration_source": "C42",
            "approver": "shift supervisor", "approver_source": "W9"}
    partial = dict(full, status="partial", approver=None, approver_source=None)
    assert accept_answer("completed", json.dumps(full), trusted) == full
    assert accept_answer("completed", json.dumps(partial), {"C42": trusted["C42"]}) == partial

    wrong_value = dict(full, duration_days=30)
    wrong_type = dict(full, duration_days="7")
    for outcome, raw, expected_error in (
        ("completed", json.dumps(wrong_value), ValueError),
        ("completed", json.dumps(wrong_type), ValidationError),
        ("completed", json.dumps(partial), ValueError),
        ("completed", '{"status":"full","status":"partial"}', ValueError),
        ("incomplete", '{"status":', ValueError),
        ("refusal", None, ValueError),
    ):
        try:
            accept_answer(outcome, raw, trusted)
        except expected_error:
            continue
        raise AssertionError(f"accepted invalid response: {outcome}, {raw}")
    print("Accepted full and restricted partial answers.")
    print("Rejected wrong type, wrong fact, omission, duplicate field, incomplete output, and refusal.")


if __name__ == "__main__":
    main()
```

The run accepted the full answer and the restricted partial answer. It rejected the wrong type at the schema boundary and the wrong value at the evidence boundary. It also rejected a partial answer when both facts were available. A refusal or incomplete response followed a separate path before parsing. Record those outcomes separately when monitoring the rate at which the app receives a usable object. On interface changes, version the shape with its consumers and test old and new fields before relying on both sides to interpret them the same way.

## 8.1.6.4 Try it when a schema accepts a tempting field

Someone proposes adding `review_approved` as a Boolean and treating `true` in a valid response as proof of approval. What additional evidence does Guide need?

**Worked answer.** Check an authorized action record from the system that owns approvals. A valid Boolean is only the model's claim. For the Guide draft workflow, the allowed side effect is draft creation, and confirmation must follow the verified draft result. The next lesson moves from receiving structured data to deciding whether the application should call a tool.

## Sources

- [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs). OpenAI documents strict schema outputs, supported shape rules, and handling refusals or incomplete results.
- [Understanding JSON Schema, object](https://json-schema.org/understanding-json-schema/reference/object). Explains properties, required fields, and additional properties.
- [jsonschema 4.25.1](https://pypi.org/project/jsonschema/4.25.1/). Identifies the validator version and supported JSON Schema drafts.
- [Python 3.13 `json`](https://docs.python.org/3.13/library/json.html#json.loads). Documents decoding and the `object_pairs_hook` used here.

Verified on: 2026-12-28
