<a id="topic-8-11-7"></a>
# 8.11.7 Authorization in application code

Both Acme and another tenant have a coordinator account and a `visit-17`. The model emits a valid draft request for Acme. The caller turns out to be the other coordinator. A schema sees a well-formed visit reference. Only the application knows which account is calling and which visit it is allowed to change.

## 8.11.7.1 Load authority from systems that own it

**Authentication** establishes the caller’s identity. **Authorization** decides whether that identity may perform an operation on a particular resource. Guide derives the tenant and user from a trusted request or execution context. It reads the visit through that tenant’s scope and obtains the current site and policy revision from authoritative state. A grant to read policy gives the caller a useful capability. Creating a review draft requires its own grant.

Within the service, keep successful authorization distinct from a reviewer’s affirmative decision. A coordinator may have the power to submit a draft after review. An authorized reviewer must still approve the action under the applicable rules. A tool description or an earlier model message cannot issue either grant. See the split between untrusted evidence reads and the privileged writer in [8.4.6](QA-8.4.6-isolate-privileged-tools.md#topic-8-4-6).

## 8.11.7.2 Repeat the check at the execution boundary

The case starts at Site A under W10. The code compares the proposal’s site and revision against the visit’s current values, then checks the operation and site in the principal’s grants.

```python
current = visits.get((principal.tenant, intent.visit))
if current != (intent.site, intent.revision):
    return False

permission = ("create_review_draft", intent.site)
return permission in permissions.get(principal, set())
```

The earlier tenant equality check provides a fast deny. A missing record leaves `current` as `None` and fails the scope comparison. A missing grant behaves like an empty set. Acme’s valid case passes the whole gate. Removing its write permission or updating the visit to W11 makes the old command ineligible. Run [authorize_review_write.py](code/8.11.7/authorize_review_write.py) with Python 3.13. The dictionaries are fixtures for current authorization and visit lookup.

```python file=authorize_review_write.py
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
```

Put the last check close enough to the write to protect against concurrent change. If visit scope and the draft are in one store, use an appropriate transaction and conditional write. If the command crosses services, the receiver must enforce the supported version and scope conditions before committing. Make the guarantee explicit for grants changed during a call. For PostgreSQL, row-level security can help enforce tenant rows under an application role configured to be subject to it. Application checks still express the operation, approval, and freshness conditions.

## 8.11.7.3 Try a permission revoked during an approval pause

An authorized coordinator started the run on Friday. The reviewer approved on Saturday. By the time Guide resumes, the coordinator’s write grant is gone. Can the worker dispatch using the Friday grant?

**Worked answer.** The write boundary checks current grants, so it withholds the draft. The stored approval remains a historical fact under the review policy. A restored or reassigned authority would need to satisfy the current execution rules. Once a write is both approved and authorized, Guide must make sure a delivery retry does not create a second effect.

## Sources

- OWASP documents deny-by-default, per-request validation, and checking access to individual resources. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- PostgreSQL 16 documents row policy behavior and which roles can bypass it. [Row Security Policies](https://www.postgresql.org/docs/16/ddl-rowsecurity.html)
- MCP revision 2025-11-25 identifies input validation and access controls as separate tool-server responsibilities. [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools#security-considerations)

Verified on: 2026-12-29
