<a id="topic-8-6-4"></a>
# 8.6.4 Output validation

Guide's model returns a tidy JSON object. It names the shift supervisor as the Saturday approver and cites `W10`. Both fields have the advertised types. The current policy names the site access manager. The UI could render the object without an error and still tell the contractor whom to ask incorrectly.

## 8.6.4.1 Check the boundary that each claim crosses

**Output validation** decides whether a generated result meets the requirements for a particular destination. [8.1.6](QA-8.1.6-structured-output.md#topic-8-1-6) explains how structured generation constrains the shape of a model response. Here the application treats provider completion, parsing, schema, evidence, and rendering as separate checks. A provider may return an incomplete response or refusal. An HTTP success reply can carry one of those outcomes. Normalize the provider status before treating the payload as a completed answer.

Once a response is complete, parse it under explicit size and type limits. **JSON Schema** describes the required properties and allowed values of a JSON object. A schema can rule out a number in an approver field, excessive length, and unexpected properties. It usually cannot determine whether a citation is the allowed current revision or whether the policy actually supports the claim. Use the authorized evidence packet to check applicability, and compare proposed facts with trusted structured values when the source provides them.

```text
Model outcome -> parse -> validate shape
   -> verify eligible evidence -> verify facts -> render
```

For a free-text summary, evidence is harder to verify programmatically. A citation may refer to the right manual but the wrong section. One option is to ask for smaller claims with verifiable source spans, then evaluate support and send uncertain cases to a human or return a narrower answer. Cap repair attempts and keep the original failure outcome. A second model can help identify questionable grounding. It still needs evidence, evaluation, and appropriate limits.

The final destination imposes its own checks. Render values as text or use the destination's safe rendering controls. Avoid treating generated strings as executable markup or instructions. A downstream network call or write needs the application authorization and typed argument checks in [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7). For streaming, buffer any part that must pass a blocking check before the user sees it. [6.10.2](QA-6.10.2-partial-stream-failure.md#topic-6-10-2) explains why an intermediate line and a confirmed outcome are different observations.

## 8.6.4.2 Run the result through each gate

The lab rejects responses that the provider adapter did not mark complete. The adapter's `refused` and `incomplete` labels are prepared statuses for this example. Restricting the input to a small size makes parsing work bounded for this narrow response. The JSON decoder's `object_pairs_hook` gives the function each object's property pairs, so it can reject an ambiguous repeated property before the decoder would normally keep one value. Then the schema requires exactly two strings. Finally check the citation and compare its authoritative approver with the proposal.

```python
citation = proposed["citation"]
if citation not in eligible:
    return "ineligible_evidence", None
authoritative_name = eligible[citation]
if authoritative_name != proposed["approver"]:
    return "unsupported_claim", None
```

The verified path renders the checked value and citation. Other outcomes carry no display text from the model. The caller can render a fixed partial or unavailable response appropriate to the reason. The current evidence dictionary is supplied by the trusted same-case lookup. Run with Python 3.13 and `jsonschema==4.25.1`. [validate_policy_output.py](code/8.6.4/validate_policy_output.py)

```sh
python -m pip install 'jsonschema==4.25.1'
python code/8.6.4/validate_policy_output.py
```

```python file=validate_policy_output.py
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
```

The run verified `site access manager (W10)`. It withheld refusal and incomplete outcomes, malformed shape, a duplicate property, the superseded citation, and the wrong claim with the correct citation. The fixture uses exact matching against one structured field. It does not attempt to grade general prose or authenticate the evidence service. Record failure counts by layer to tell a parsing regression from a context or grounding issue.

## 8.6.4.3 Try it when a safer answer costs more

The first generation was shaped correctly, but its only cited revision is no longer eligible. The team wants to keep retrying with the same input until a correct answer appears. What should Guide do?

**Worked answer.** Check whether the active revision was in the authorized evidence sent to the model. Re-fetch it if the serving path can confirm it within budget. Otherwise answer with the verified parts or say the current approver is unconfirmed. Repeating an attempt without the source cannot establish it. Once Guide has a verified answer, the next question is when it can safely reuse that work at scale.

## Sources

- Defines structural constraints for JSON data. [JSON Schema Validation, Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation)
- Documents parser hooks for property pairs and recommends limiting untrusted inputs. [Python 3.13, json](https://docs.python.org/3.13/library/json.html)
- Describes constrained output, refusals, incomplete responses, and remaining application validation. [OpenAI, Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

Verified on: 2026-12-28
