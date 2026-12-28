"""Check Guide's context boundary with local document and permission fixtures."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Revision:
    tenant: str
    document: str
    revision: int


def context_for(index_hits, *, tenant, allowed, published):
    if allowed is None:
        return "authorization_unavailable", ()

    evidence = []
    for key in index_hits:
        if key.tenant != tenant or key not in allowed:
            continue
        text = published.get(key)
        if text is not None:
            evidence.append(text)
    return "checked", tuple(evidence)


def main():
    badge = Revision("acme", "handbook", 42)
    weekend = Revision("acme", "weekend", 9)
    updated = Revision("acme", "weekend", 10)
    other_tenant = Revision("other", "weekend", 9)
    published = {
        badge: "C42",
        weekend: "W9",
        other_tenant: "Other W9",
    }
    old_hits = (badge, weekend, other_tenant)
    kwargs = {"tenant": "acme", "published": published}

    assert context_for(old_hits, allowed={badge, weekend}, **kwargs) == ("checked", ("C42", "W9"))
    revoked = context_for(old_hits, allowed={badge}, **kwargs)
    assert revoked == ("checked", ("C42",))
    assert context_for(old_hits, allowed={badge, other_tenant}, **kwargs) == revoked
    assert context_for((badge,), allowed={badge, weekend}, **kwargs) == revoked
    assert context_for(old_hits, allowed=None, **kwargs) == ("authorization_unavailable", ())

    published = {badge: "C42", updated: "W10"}
    allowed = {badge, updated}
    assert context_for(old_hits, tenant="acme", allowed=allowed, published=published) == revoked
    repaired = context_for((badge, updated), tenant="acme", allowed=allowed, published=published)
    assert repaired == ("checked", ("C42", "W10"))
    print(f"After revocation with stale index: {revoked}")
    print(f"After approved revision is indexed: {repaired}")


if __name__ == "__main__":
    main()
