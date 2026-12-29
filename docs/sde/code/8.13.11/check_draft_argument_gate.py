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
