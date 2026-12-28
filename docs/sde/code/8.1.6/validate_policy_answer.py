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
