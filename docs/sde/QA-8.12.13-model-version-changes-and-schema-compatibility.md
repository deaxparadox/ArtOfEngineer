<a id="topic-8-12-13"></a>
# 8.12.13 Model/version changes and schema compatibility

Guide switches its model endpoint. The new route result says `POLICY_READ`, where the previous service used `lookup`. The team can translate that spelling in an adapter. A harder problem arrives when a completed response is well formed and nonetheless sends half the badge questions down the draft path. Both changes affect compatibility, and they need different tests.

## 8.12.13.1 Pin the application contract and version the boundary

A **wire schema** defines the representation crossing the provider boundary. Give Guide a separate stable application vocabulary for operations that can influence a workflow. Route normalization translates known provider codes to the same internal actions. Unknown codes should produce a controlled failure before any dispatch. An underlying model revision, chat template, tokenizer, output schema, prompt, adapter build, and settings can each affect behavior. Record the exact combinations used for each deployment and test candidate combinations before an alias or package update takes effect.

Keep refusal, incomplete, and successful outcomes distinct. A provider that constrains a completed output to JSON Schema can still report a refusal or an interrupted generation outside that success shape. The application also checks business meaning, permission, and scope after shape validation. For Guide, the difference between looking up a policy and approving entry cannot be decided by accepting an unrecognized label.

## 8.12.13.2 Normalize each response to a closed set

The lab uses two synthetic wire versions. Both can return a completed lookup, a refusal, or an incomplete state. An explicit map handles legitimate spelling changes. The excerpt runs after checking that the successful payload has exactly the accepted fields.

```python
label = event["label"]
if not isinstance(label, str) or label not in routes:
    raise ValueError("unknown provider route label")
return "complete", routes[label]
```

Run [normalize_model_response.py](code/8.12.13/normalize_model_response.py) with Python 3.13. Both lookup responses recover `lookup_policy`. An unexpected `APPROVE_ENTRY` label fails. A refusal and an incomplete response yield separate results without a route. The labels model an application migration and are not any provider’s API names.

```python file=normalize_model_response.py
from enum import StrEnum


class Route(StrEnum):
    LOOKUP = "lookup_policy"
    DRAFT = "prepare_review"
    CLARIFY = "clarify"


WIRE_ROUTES = {
    "provider-v1": {"lookup": Route.LOOKUP, "draft": Route.DRAFT, "clarify": Route.CLARIFY},
    "provider-v2": {"POLICY_READ": Route.LOOKUP, "PROPOSE_DRAFT": Route.DRAFT,
                    "NEED_INPUT": Route.CLARIFY},
}


def normalize(version, event):
    routes = WIRE_ROUTES[version]
    kind = event.get("kind")
    if kind in ("refusal", "incomplete"):
        return kind, None
    if kind != "complete" or set(event) != {"kind", "label"}:
        raise ValueError("invalid completed response shape")
    label = event["label"]
    if not isinstance(label, str) or label not in routes:
        raise ValueError("unknown provider route label")
    return "complete", routes[label]


def main():
    first = normalize("provider-v1", {"kind": "complete", "label": "lookup"})
    second = normalize("provider-v2", {"kind": "complete", "label": "POLICY_READ"})
    assert first == second == ("complete", Route.LOOKUP)
    assert normalize("provider-v2", {"kind": "incomplete"}) == ("incomplete", None)
    assert normalize("provider-v2", {"kind": "refusal"}) == ("refusal", None)
    try:
        normalize("provider-v2", {"kind": "complete", "label": "APPROVE_ENTRY"})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown route passed the compatibility adapter")
    print("both versions normalize to:", first[1])
    print("unsupported label rejected; refusal and incomplete kept distinct")


if __name__ == "__main__":
    main()
```

Maintain separate contract fixtures and a behavioral regression set. Contract tests cover success envelopes, malformed responses, refusals, output-limit truncation, and tool argument types. Behavioral evaluations measure decisions on held-out cases and can run during shadow or limited production rollout. Track versions by request so regressions can be attributed to the changed contract. A run that has already persisted approval resumes against its stored proposal and command version. If a new version cannot honor those values, route through an explicit compatibility path or require new review. See [8.11.11](QA-8.11.11-resume-with-approved-arguments.md#topic-8-11-11).

## 8.12.13.3 Try a stricter schema after an upgrade

The new provider requires a reason field for successful routes. Can an old stored approval transitively authorize a new command whose meaning uses that new field?

**Worked answer.** Compatibility depends on the field’s business meaning. It can be added as nonauthoritative trace metadata if the old accepted command stays identical. If it changes what Guide will do, present a new command for review. When the primary version or service fails, check whether a qualified fallback still meets the contract for that particular request.

## Sources

- OpenAI documents schema-constrained successful responses, refusals, and incomplete outcomes. [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- JSON Schema describes required fields and additional-property behavior. [Object reference](https://json-schema.org/understanding-json-schema/reference/object)
- OpenAI documents provider lifecycle notices and model retirement. [Deprecations](https://developers.openai.com/api/docs/deprecations)

Verified on: 2026-12-29
