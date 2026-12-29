<a id="topic-8-11-6"></a>
# 8.11.6 Tool contracts and argument validation

Guide offers a tool that prepares a draft for a visit. One response sends W10 as the number 10. Another sends February 30. A third includes two fields named `visit`. Repairing these inputs on the fly could change which draft a reviewer eventually sees. Guide needs to finish interpreting the input before constructing a command.

## 8.11.6.1 Make the operation small enough to describe precisely

A **tool contract** tells callers what operation they can request, the argument shapes and meaning, and the success and error results. Start from the narrow operation in [8.3.7 Tool design](QA-8.3.7-tool-design.md#topic-8-3-7). The draft tool here accepts the visit reference, the observed policy revision, and a calendar day in the site’s time zone. The authenticated tenant and the target site come from the server’s context and visit lookup. Write access and the review decision also come from application-owned records.

A schema can require all three fields, reject unknown fields, and demand strings. Some ambiguity occurs earlier. A JSON parser may accept two properties named `visit` and keep the last one. Guide rejects duplicate names during parsing, before the record becomes a dictionary. It also bounds the payload and checks the date format and actual calendar validity. An HTTP or RPC receiver should impose its byte limit before decoding the body. The lab checks the size of an already-decoded Python string.

## 8.11.6.2 Construct a typed request only after checks pass

The executable [validate_draft_arguments.py](code/8.11.6/validate_draft_arguments.py) runs on Python 3.13. The `object_pairs_hook` option to `json.loads` supplies decoded name-value pairs to `unique_object` before collapsing them. Once the set of keys and value types are known, the next excerpt constrains the date representation, then constructs a real date object. `fullmatch` requires the pattern to cover the entire string.

```python
if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
    raise ValueError("expected YYYY-MM-DD")
return DraftArgs(visit, revision, date.fromisoformat(day))
```

`2027-01-02` passes both checks. `2027-02-30` passes the pattern and fails the calendar check. The fixture rejected seven invalid payloads and returned a typed request for `visit-17 W10 2027-01-02`.

```python file=validate_draft_arguments.py
from dataclasses import dataclass
from datetime import date
import json
import re


@dataclass(frozen=True)
class DraftArgs:
    visit: str
    observed_revision: str
    review_day: date


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate field: {name}")
        result[name] = value
    return result


def parse_draft_args(raw):
    if len(raw) > 1_024:
        raise ValueError("argument payload too large")

    fields = json.loads(raw, object_pairs_hook=unique_object)
    required = {"visit", "observed_revision", "review_day"}
    if not isinstance(fields, dict) or set(fields) != required:
        raise ValueError("expected exactly the draft fields")
    if any(not isinstance(value, str) for value in fields.values()):
        raise ValueError("draft fields must be strings")

    visit = fields["visit"]
    revision = fields["observed_revision"]
    day = fields["review_day"]
    if not re.fullmatch(r"visit-[0-9]{1,8}", visit):
        raise ValueError("invalid visit identifier")
    if not re.fullmatch(r"W[0-9]{1,8}", revision):
        raise ValueError("invalid policy revision")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("expected YYYY-MM-DD")
    return DraftArgs(visit, revision, date.fromisoformat(day))


def main():
    good = '{"visit":"visit-17","observed_revision":"W10","review_day":"2027-01-02"}'
    draft = parse_draft_args(good)
    assert draft.review_day == date(2027, 1, 2)

    bad_payloads = [
        good.replace("visit-17", "site-a"),
        good.replace('"W10"', "10"),
        good.replace("2027-01-02", "2027-02-30"),
        good.replace('"visit":"visit-17"', '"visit":"visit-17","visit":"visit-18"'),
        good.replace('"visit":"visit-17"', '"visit":"visit-17","tenant":"acme"'),
        good.replace(',"review_day":"2027-01-02"', ""),
        " " * 1_025,
    ]
    for raw in bad_payloads:
        try:
            parse_draft_args(raw)
        except ValueError:
            continue
        raise AssertionError("invalid arguments were accepted")
    print(draft.visit, draft.observed_revision, draft.review_day.isoformat())
    print("rejected invalid payloads:", len(bad_payloads))


if __name__ == "__main__":
    main()
```

Give callers stable error categories such as `invalid_arguments`, `stale_revision`, and `temporarily_unavailable`. An invalid argument can prompt a corrected proposal or a question. A stale revision calls for a fresh authoritative read. A transient service failure may be retryable under the operation’s idempotency contract. On success, validate the receipt and confirm it belongs to the submitted intent before recording completion.

## 8.11.6.3 Try a valid request from the wrong organization

Someone submits all three fields correctly for `visit-17`. The request comes from a different tenant. Which stage decides whether the call may proceed?

**Worked answer.** The parser produces a valid `DraftArgs`. The application checks caller identity, current resource scope, and permission before any write. Validity lets Guide interpret the request. The next lesson puts the authority check at the point where the request could have an effect.

## Sources

- Python 3.13 documents custom object decoding, repeated names, and JSON parser behavior. [json](https://docs.python.org/3.13/library/json.html)
- Python 3.13 documents date parsing and valid calendar values. [datetime.date](https://docs.python.org/3.13/library/datetime.html#datetime.date.fromisoformat)
- JSON Schema describes required properties and unknown-property handling. [Object](https://json-schema.org/understanding-json-schema/reference/object)
- MCP revision 2025-11-25 documents tool schemas and validation requirements for clients and servers. [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

Verified on: 2026-12-29
