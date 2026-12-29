from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    tenant: str
    user: str


@dataclass(frozen=True)
class DraftIntent:
    tenant: str
    visit: str
    site: str
    revision: str


def may_submit(principal, intent, visits, permissions):
    if principal.tenant != intent.tenant:
        return False

    current = visits.get((principal.tenant, intent.visit))
    if current != (intent.site, intent.revision):
        return False

    permission = ("create_review_draft", intent.site)
    return permission in permissions.get(principal, set())


def main():
    acme = Principal("acme", "coordinator")
    other = Principal("other", "coordinator")
    draft = DraftIntent("acme", "visit-17", "Site A", "W10")
    visits = {("acme", "visit-17"): ("Site A", "W10")}
    grants = {acme: {("create_review_draft", "Site A")}}

    assert may_submit(acme, draft, visits, grants)
    assert not may_submit(other, draft, visits, grants)
    assert not may_submit(acme, DraftIntent("acme", "visit-17", "Site B", "W10"), visits, grants)

    grants[acme] = {("read_policy", "Site A")}
    assert not may_submit(acme, draft, visits, grants)
    grants[acme] = {("create_review_draft", "Site A")}
    visits[("acme", "visit-17")] = ("Site A", "W11")
    assert not may_submit(acme, draft, visits, grants)

    print("matching scope allowed; cross-tenant, wrong-site, read-only and stale denied")


if __name__ == "__main__":
    main()
