"""Reuse a rendered policy only within the verified answer scope."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Scope:
    tenant: str
    site: str
    as_of: str
    audience: str
    access_epoch: int


@dataclass(frozen=True)
class Policy:
    revision: str
    approver: str


def answer(cache, scope, current_grant, policy):
    if not current_grant:
        return "denied", None
    if policy is None:
        return "unavailable", None

    key = ("weekend_approver", scope, policy.revision, "render-v1")
    if key in cache:
        return "hit", cache[key]

    text = f"{scope.site} Saturday approver: {policy.approver} ({policy.revision})."
    cache[key] = text
    return "miss", text


def main():
    cache = {}
    scope = Scope("acme", "site-a", "2026-12-19", "coordinator", 7)
    w9 = Policy("W9", "shift supervisor")
    w10 = Policy("W10", "site access manager")

    for label, request_scope, grant, policy, expected in (
        ("initial", scope, True, w9, "miss"),
        ("repeat", scope, True, w9, "hit"),
        ("revision changed", scope, True, w10, "miss"),
        ("scope renewed", replace(scope, access_epoch=8), True, w10, "miss"),
        ("grant revoked", scope, False, w10, "denied"),
        ("policy lookup failed", scope, True, None, "unavailable"),
    ):
        result, text = answer(cache, request_scope, grant, policy)
        assert result == expected
        if result in {"hit", "miss"}:
            assert policy.approver in text and f"({policy.revision})" in text
        else:
            assert text is None
        print(label, result, text)


if __name__ == "__main__":
    main()
