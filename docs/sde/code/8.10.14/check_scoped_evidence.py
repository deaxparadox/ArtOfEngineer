from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    tenant: str
    user: str


@dataclass(frozen=True)
class Passage:
    tenant: str
    key: str
    text: str

    @property
    def identity(self):
        return self.tenant, self.key


def authorized_candidates(principal, candidate_ids, grants):
    for identity in candidate_ids:
        tenant, _ = identity
        if tenant == principal.tenant and identity in grants.get(principal, set()):
            yield identity


def evidence_for(principal, query, ranked_ids, cache, store, grants):
    key = principal.tenant, principal.user, query
    candidate_ids = cache.setdefault(key, tuple(ranked_ids))
    allowed_ids = authorized_candidates(principal, candidate_ids, grants)
    return tuple(store[identity] for identity in allowed_ids)


def main():
    acme = Principal("acme", "sam")
    other = Principal("other", "sam")
    w10 = Passage("acme", "W10", "Site access manager.")
    c42 = Passage("acme", "C42", "Seven days from issuance.")
    hidden = Passage("other", "W10", "Other tenant approval desk.")
    store = {item.identity: item for item in (w10, c42, hidden)}
    grants = {acme: {w10.identity, c42.identity}, other: {hidden.identity}}
    cache = {}
    trials = [
        ("identifier", "C42 badge", c42, [hidden.identity, c42.identity]),
        ("paraphrase", "weekend signoff", w10, [hidden.identity, w10.identity]),
        ("paraphrase", "who okays weekend entry", w10, [hidden.identity, c42.identity]),
    ]

    by_category = defaultdict(list)
    for category, query, relevant, ids in trials:
        result = evidence_for(acme, query, ids, cache, store, grants)
        assert all(item.identity in grants[acme] for item in result)
        assert hidden not in result
        by_category[category].append(relevant in result)

    result = evidence_for(other, "weekend signoff", [hidden.identity], cache, store, grants)
    assert result == (hidden,)
    grants[acme].remove(w10.identity)
    result = evidence_for(acme, "weekend signoff", [], cache, store, grants)
    assert result == ()

    for category, hits in by_category.items():
        print(category, f"evidence hits={sum(hits)}/{len(hits)}")
    print("cross-tenant rows excluded; cached revocation suppressed")


if __name__ == "__main__":
    main()
