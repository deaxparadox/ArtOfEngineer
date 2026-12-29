<a id="topic-8-13-4"></a>
# 8.13.4 Cache keys include relevant authorization and version scope

Guide caches the answer “Site access manager” for Sam’s W10 question. At noon Sam changes roles. The question, tenant, and username are identical on the next request. If a cache hit can release protected content under yesterday’s decision, the cache has become its own authorization service.

## 8.13.4.1 First make protected cache reads conditional

Have the normal request path establish the current principal and permission context before the cache lookup. For a user-specific answer, the key can include tenant, principal, authorization revision, and the versions of the data and answer contract used to create it. In the lab a **permission epoch** is a counter that increments for changes affecting the caller’s effective grants. It helps Guide find entries computed under the current permission state. It must come from an authoritative source. Using an old epoch because a cache happens to contain it would defeat the check.

The answer can also depend on the active evidence scope, query parameters, locale, user memory, prompt or model policy, and output schema. Include the dimensions that can change the result or permission for this specific cache. A retrieval cache that stores only candidate IDs might need a different key from an answer cache containing excerpts. In either case resolve current evidence access before passing the cached material onward. See [8.6.5](QA-8.6.5-consistent-answers-caching-and-determinism.md#topic-8-6-5) for the earlier discussion of answer consistency.

## 8.13.4.2 Track the versions that can change independently

```python
answer = cache.get((scope, query))
if answer is None or not answer.evidence <= current_evidence:
    return None
```

The excerpt runs only after a request permission check. A set comparison requires every saved evidence reference and revision to remain eligible. An epoch change forces a miss even when the answer bytes would remain correct. If an index alias changes, its version component can force reevaluation. If W10 becomes unavailable while the saved scope is unchanged, the evidence check still refuses reuse in this fixture.

Run [scope_answer_cache.py](code/8.13.4/scope_answer_cache.py) with Python 3.13. The frozen scope object represents a cache key segment. The test verifies an actual hit, then misses for tenant, principal, permissions, source generation, memory, and answer contract changes. It also checks that a revoked dependency or a denied request returns no old answer.

```python file=scope_answer_cache.py
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Scope:
    tenant: str
    principal: str
    permission_epoch: int
    source_generation: str
    memory_version: int
    answer_contract: str


@dataclass(frozen=True)
class CachedAnswer:
    answer: str
    evidence: frozenset[tuple[str, str]]


def eligible_answer(cache, scope, query, current_evidence, *, may_read):
    if not may_read:
        return None
    answer = cache.get((scope, query))
    if answer is None or not answer.evidence <= current_evidence:
        return None
    return answer.answer


def main():
    acme = Scope("acme", "sam", 4, "index-8", 2, "answer-v1")
    query = "Who approves Saturday entry?"
    w10 = frozenset({("weekend-entry-policy", "W10")})
    cache = {(acme, query): CachedAnswer("Site access manager.", w10)}

    assert eligible_answer(cache, acme, query, w10, may_read=True) == "Site access manager."
    for changed in (
        replace(acme, tenant="other"), replace(acme, principal="lee"),
        replace(acme, permission_epoch=5), replace(acme, source_generation="index-9"),
        replace(acme, memory_version=3), replace(acme, answer_contract="answer-v2"),
    ):
        assert eligible_answer(cache, changed, query, w10, may_read=True) is None
    assert eligible_answer(cache, acme, query, set(), may_read=True) is None
    assert eligible_answer(cache, acme, query, w10, may_read=False) is None
    print("eligible cache hit; changed scope and retired evidence miss")


if __name__ == "__main__":
    main()
```

A time-to-live, or **TTL**, is a maximum period an entry may remain usable. It supports bounded freshness but cannot instantly reflect a changed permission. Purge invalidated entries to meet retention requirements, and key or revalidate in order to deny reuse while cleanup is pending. For a strong revocation guarantee, establish how the grant view and evidence versions are checked at the actual release boundary, including requests already in flight. At an HTTP layer, shared-cache controls are a separate configuration from the application’s internal keys. Test both paths when a response carries protected content.

## 8.13.4.3 Try a shared embedding

Two tenants upload byte-for-byte identical documents. Can Guide use one cached protected answer across both?

**Worked answer.** Equality of text leaves authority, revisions, and personalization potentially different. Guide can choose to share computations that are permitted and independent of that context, such as a public tokenizer result. An answer containing tenant-derived evidence needs its own scoped key and current checks. Memory affects that dependency when Guide adapts a response to a learned preference.

## Sources

- OWASP describes tenant and permission versions in scoped cache keys and authorization before reads. [Multi Tenant Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html)
- RFC 9111 specifies HTTP cache rules and directives for authenticated requests and private responses. [HTTP Caching](https://datatracker.ietf.org/doc/html/rfc9111)

Verified on: 2026-12-29
