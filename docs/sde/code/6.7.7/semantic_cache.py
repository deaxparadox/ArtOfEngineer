"""Check eligibility before similarity on a synthetic Guide answer cache."""
from dataclasses import dataclass, replace
from math import hypot


@dataclass(frozen=True)
class Scope:
    tenant: str
    site: str
    role: str
    intent: str
    effective_revision: str


@dataclass(frozen=True)
class Entry:
    scope: Scope
    vector: tuple[float, ...]
    dependencies: frozenset[str]
    expires_at: int
    answer: str


def cosine(left, right):
    product = sum(a * b for a, b in zip(left, right, strict=True))
    scale = hypot(*left) * hypot(*right)
    if scale == 0:
        raise ValueError("similarity requires nonzero vectors")
    return product / scale


def lookup(entries, scope, vector, current_sources, now, threshold=0.98):
    best = None
    best_score = threshold
    for entry in entries:
        if (entry.scope != scope or entry.expires_at <= now
                or not entry.dependencies <= current_sources):
            continue
        score = cosine(vector, entry.vector)
        if score >= threshold and (best is None or score > best_score):
            best = entry
            best_score = score
    return best


def main():
    scope = Scope("acme", "north", "contractor", "lookup-approver", "W9")
    answer = Entry(scope, (1.0, 0.1), frozenset({"site-ops/W9"}), 100,
                   "The shift supervisor approves weekend access.")
    other_tenant = replace(answer, scope=replace(scope, tenant="beta"), vector=(1.0, 0.0))
    other_role = replace(answer, scope=replace(scope, role="employee"), vector=(1.0, 0.0))
    old_policy = replace(answer, scope=replace(scope, effective_revision="W8"),
                         vector=(1.0, 0.0))
    entries = (other_tenant, other_role, old_policy, answer)
    sources = {"site-ops/W9"}
    paraphrase = (1.0, 0.0)

    assert cosine(paraphrase, other_tenant.vector) > cosine(paraphrase, answer.vector)
    assert lookup(entries, scope, paraphrase, sources, now=99) == answer
    assert lookup(entries[:3], scope, paraphrase, sources, now=99) is None
    assert lookup(entries, scope, paraphrase, set(), now=99) is None
    assert lookup(entries, scope, paraphrase, sources, now=100) is None
    status_scope = replace(scope, intent="check-existing-approval")
    assert lookup(entries, status_scope, paraphrase, sources, now=99) is None
    assert lookup(entries, scope, (0.0, 1.0), sources, now=99) is None
    print("Eligible paraphrase hits. Scope, revision, revocation, and expiry checked.")


if __name__ == "__main__":
    main()
