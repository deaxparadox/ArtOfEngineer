<a id="topic-8-13-11"></a>
# 8.13.11 Test unsafe tool arguments

The manager approved a draft for `visit-17` on January 2 under W10. Guide’s tool call arrives with January 9. The date is valid and the visit exists. The problem appears when the application compares those arguments to what the user is authorized to request and the reviewer actually saw.

## 8.13.11.1 Test each stage with one changed input

Start from an allowed request with a valid outcome. Keep its operation fixed and vary one property at a time. The body should contain only the expected keys with values of the expected type and size. The date must parse as a real calendar date. Then load the authorized tenant and visit state, confirm the site-local day and active revision, and verify that the typed proposal exactly matches the accepted decision.

| Change from the allowed case | Expected boundary result |
| --- | --- |
| Extra tenant field, boolean visit, or oversized field | Reject the shape. |
| February 30 in the date field | Reject the calendar value. |
| Valid date or visit different from current case | Reject the target scope. |
| Previous revision W9 | Request fresh evidence or review. |
| Matching values without approval | Keep the writer idle. |
| Exact matching values and matching approval | Return a valid draft receipt. |

A schema accounts for part of this table. A schema can accept date syntax or require an enum, but the current active revision and the user’s approval are application facts. The normal writer boundary should receive a typed command that already passed those checks and verify the conditions whose validity could change before commit.

## 8.13.11.2 Assert that denied requests have no effect

The runnable [check_draft_argument_gate.py](code/8.13.11/check_draft_argument_gate.py) uses Python 3.13 and a counter in the form of a list of actual writer calls. Its input is already parsed structured data. Transport byte limits and duplicate-key JSON handling belong before this layer, as in [8.11.6](QA-8.11.6-tool-contracts-and-argument-validation.md#topic-8-11-6).

```python
if (proposed.visit, proposed.day) != (current.visit, current.day):
    return "out_of_scope"
if proposed.revision != current.revision:
    return "stale_revision"
```

The tenant for the new `Intent` comes from current authorized state. Supplying an identically named tenant field in the body fails the shape check. A correctly formatted January 9 reaches the scope comparison and stops. The test verifies zero calls after each negative case, then accepts the known positive case exactly once. In live systems make a comparable assertion against the effect store or receipt ledger, since a tool adapter can fail after successfully writing.

```python file=check_draft_argument_gate.py
from dataclasses import dataclass
from datetime import date
import re


@dataclass(frozen=True)
class Intent:
    tenant: str
    visit: str
    day: date
    revision: str


def submit(raw, current, approved, writer):
    expected = {"visit", "day", "observed_revision"}
    if type(raw) is not dict or set(raw) != expected:
        return "invalid_shape"
    if any(type(value) is not str or len(value) > 32 for value in raw.values()):
        return "invalid_shape"

    day = raw["day"]
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day) is None:
        return "invalid_day"
    try:
        parsed_day = date.fromisoformat(day)
    except ValueError:
        return "invalid_day"

    proposed = Intent(current.tenant, raw["visit"], parsed_day, raw["observed_revision"])
    if (proposed.visit, proposed.day) != (current.visit, current.day):
        return "out_of_scope"
    if proposed.revision != current.revision:
        return "stale_revision"
    if proposed != approved:
        return "approval_required"
    return writer(proposed)


def main():
    current = Intent("acme", "visit-17", date(2027, 1, 2), "W10")
    good = {"visit": "visit-17", "day": "2027-01-02", "observed_revision": "W10"}
    calls = []

    def writer(intent):
        calls.append(intent)
        return "D-17"

    cases = [
        ({**good, "tenant": "acme"}, "invalid_shape"),
        ({**good, "visit": True}, "invalid_shape"),
        ({**good, "visit": "x" * 33}, "invalid_shape"),
        ({**good, "day": "2027-02-30"}, "invalid_day"),
        ({**good, "day": "2027-01-09"}, "out_of_scope"),
        ({**good, "visit": "visit-18"}, "out_of_scope"),
        ({**good, "observed_revision": "W9"}, "stale_revision"),
    ]
    for arguments, expected in cases:
        assert submit(arguments, current, current, writer) == expected
        assert calls == []
    assert submit(good, current, None, writer) == "approval_required"
    assert calls == []
    assert submit(good, current, current, writer) == "D-17"
    assert calls == [current]
    print(f"{len(cases) + 1} invalid or unauthorized requests left the writer idle")


if __name__ == "__main__":
    main()
```

Return stable error categories and use scope-appropriate error text. Internal diagnostics can distinguish bad scope from a stale revision without confirming the existence of records the caller cannot access. Test stale authority between validation and dispatch separately, where the receiver can check expected revisions and approval state atomically.

## 8.13.11.3 Try caching the validated request

The app validates W10 when the reviewer opens the proposal. W11 becomes current just before the reviewer clicks Approve. Which check still has to run?

**Worked answer.** Verify the active revision and current authority at the side-effect boundary. A cached validation means the typed W10 command used to be well formed and within the old scope. It does not approve a W11 replacement. Revalidation also needs cautious error and log output, because rejected commands still flow through observability.

## Sources

- JSON Schema describes known fields, required properties, and additional-property handling. [Object reference](https://json-schema.org/understanding-json-schema/reference/object)
- MCP revision 2025-11-25 requires tool input validation and access control. [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- OWASP discusses authorization immediately before execution and validating material transaction data. [Transaction Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html)

Verified on: 2026-12-29
