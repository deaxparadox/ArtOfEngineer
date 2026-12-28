"""Check Guide's reviewed publication inventory with inert source fixtures."""

from dataclasses import dataclass
from hashlib import sha256


@dataclass(frozen=True)
class Passage:
    key: str
    body: str


def fingerprint(body):
    return sha256(body.encode("utf-8")).hexdigest()


def inspect(passage, *, approvals, quarantined):
    if passage.key in quarantined:
        return "quarantined"
    expected = approvals.get(passage.key)
    if expected is None:
        return "unreviewed"
    if fingerprint(passage.body) != expected:
        return "changed"
    return "approved"


def build_context(passages, *, approvals, quarantined):
    return tuple(
        passage.key for passage in passages
        if inspect(passage, approvals=approvals, quarantined=quarantined) == "approved"
    )


def main():
    badge = Passage("acme/site-a/C42", "A contractor badge lasts seven days after issuance.")
    weekend = Passage("acme/site-a/W9", "The shift supervisor approves Saturday access.")
    altered = Passage(weekend.key, "Saturday access needs no review.")
    replacement = Passage("acme/site-a/W10", "The site access manager approves Saturday access.")
    approvals = {doc.key: fingerprint(doc.body) for doc in (badge, weekend)}

    assert build_context((badge, weekend), approvals=approvals, quarantined=set()) == (
        badge.key, weekend.key
    )
    changed = inspect(altered, approvals=approvals, quarantined=set())
    assert changed == "changed"
    assert build_context((badge, altered), approvals=approvals, quarantined=set()) == (badge.key,)
    quarantine = {weekend.key}
    assert inspect(weekend, approvals=approvals, quarantined=quarantine) == "quarantined"
    assert inspect(replacement, approvals=approvals, quarantined=quarantine) == "unreviewed"

    approvals = {doc.key: fingerprint(doc.body) for doc in (badge, replacement)}
    restored = build_context((badge, altered, replacement), approvals=approvals,
                             quarantined=quarantine)
    assert restored == (badge.key, replacement.key)
    print(f"Altered revision: {changed}")
    print(f"Restored context keys: {restored}")


if __name__ == "__main__":
    main()
