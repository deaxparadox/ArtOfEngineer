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
