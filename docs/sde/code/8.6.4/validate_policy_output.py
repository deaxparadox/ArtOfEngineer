"""Admit a prepared model result only after shape and evidence checks."""

import json

from jsonschema import Draft202012Validator


SCHEMA = {
    "type": "object",
    "properties": {
        "approver": {"type": "string", "minLength": 1, "maxLength": 80},
        "citation": {"type": "string", "minLength": 1, "maxLength": 32},
    },
    "required": ["approver", "citation"],
    "additionalProperties": False,
}
VALIDATOR = Draft202012Validator(SCHEMA)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON property")
        result[key] = value
    return result


def admit(status, raw, eligible):
    if status != "completed":
        return "no_completed_answer", None
    try:
        if len(raw.encode("utf-8")) > 512:
            return "invalid_shape", None
        proposed = json.loads(raw, object_pairs_hook=unique_pairs)
    except ValueError:
        return "invalid_shape", None
    if not VALIDATOR.is_valid(proposed):
        return "invalid_shape", None
    citation = proposed["citation"]
    if citation not in eligible:
        return "ineligible_evidence", None
    authoritative_name = eligible[citation]
    if authoritative_name != proposed["approver"]:
        return "unsupported_claim", None
    return "verified", f"{authoritative_name} ({citation})"


def main():
    Draft202012Validator.check_schema(SCHEMA)
    current = {"W10": "site access manager"}
    good = '{"approver":"site access manager","citation":"W10"}'
    cases = (
        ("completed", good, "verified"),
        ("refused", good, "no_completed_answer"),
        ("incomplete", good, "no_completed_answer"),
        ("completed", " " * 513 + good, "invalid_shape"),
        ("completed", '{"approver":7,"citation":"W10"}', "invalid_shape"),
        ("completed", '{"approver":"manager","citation":"W9","citation":"W10"}', "invalid_shape"),
        ("completed", '{"approver":"shift supervisor","citation":"W9"}', "ineligible_evidence"),
        ("completed", '{"approver":"shift supervisor","citation":"W10"}', "unsupported_claim"),
    )
    for status, raw, expected in cases:
        outcome, text = admit(status, raw, current)
        assert outcome == expected
        assert text == ("site access manager (W10)" if outcome == "verified" else None)
        print(outcome, text)


if __name__ == "__main__":
    main()
