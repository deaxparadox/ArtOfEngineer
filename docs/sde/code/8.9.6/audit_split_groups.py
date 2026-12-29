"""Audit row and family boundaries in a prepared Guide evaluation split."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    case_id: str
    family: str


def audit(splits):
    owners = {}
    seen_ids = set()
    problems = []
    for partition, records in splits.items():
        for item in records:
            if item.case_id in seen_ids:
                problems.append(f"duplicate case: {item.case_id}")
            seen_ids.add(item.case_id)
            previous = owners.setdefault(item.family, partition)
            if previous != partition:
                problems.append(f"{item.family}: {previous} and {partition}")
    return problems


def main():
    badge = Example("B-1", "badge-expiry-case")
    paraphrase = Example("B-2", "badge-expiry-case")
    policy = Example("P-1", "policy-effective-date")
    review = Example("R-1", "draft-status-case")

    by_row = {"train": [badge], "validation": [policy], "test": [paraphrase, review]}
    by_family = {"train": [badge, paraphrase], "validation": [policy], "test": [review]}
    assert audit(by_row) == ["badge-expiry-case: train and test"]
    assert audit(by_family) == []
    assert "duplicate case: B-1" in audit({"train": [badge], "test": [badge]})
    print("Row split:", audit(by_row))
    print("Family split:", audit(by_family))


if __name__ == "__main__":
    main()
