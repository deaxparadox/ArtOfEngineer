<a id="topic-8-10-14"></a>
# 8.10.14 Evaluate by query category and test per-tenant permissions

Guide’s quality report says it finds the evidence for two of three queries. One miss is a paraphrase of the Saturday approver question. Separately, another tenant has its own W10 and uses the same display username as the Acme tester. Their notice is a great lexical match for the query. If it reaches Acme’s context, even a rise in evidence hits should leave the release blocked.

## 8.10.14.1 Measure usefulness under the caller’s scope

A **tenant** is a customer or organization with its own logical data boundary. For a query with a known authenticated identity, label relevant evidence among the rows the identity can use. Test categories that exercise different mechanisms. Explicit codes such as C42 exercise exact identifier handling. “Weekend signoff” exercises paraphrase retrieval. Ambiguous questions exercise clarification, and requests about a superseded or forbidden policy exercise correct abstention. Keep both the category count and the metric. A change that helps 100 easy code lookups can swamp a regression on five policy paraphrases in the combined average.

For the fixture, a **hit** means the allowed, relevant passage survived to the evidence input. This is a binary query-level measure. Two relevant spans for one question would need an additional coverage check. A permission failure has a different meaning. Assert zero forbidden results in every tested observation point and score negative requests by whether they correctly withhold evidence.

## 8.10.14.2 Test isolation where data leaves the ranking path

The test makes Acme’s and the other tenant’s W10 distinct rows by including tenant ID in the key. Both callers are named `sam`. Some seeded candidate lists put the other tenant’s W10 first. The production request would send a tenant filter to the backend. The fixture injects ranked IDs directly so that the final gate can be exercised even when the candidate path is stale or misconfigured.

```python
tenant, _ = identity
if tenant == principal.tenant and identity in grants.get(principal, set()):
    yield identity
```

The caller object represents authenticated context in the lab. The service checks both tenant equality and the per-caller grant. It resolves text only for allowed IDs. The cache key includes tenant, user, and query. The cache retains IDs, and a hit still passes through the current grant check. Otherwise the answer could expose an old candidate after access is revoked, even with a correctly segregated cache.

Run [check_scoped_evidence.py](code/8.10.14/check_scoped_evidence.py) with Python 3.13. Acme’s first paraphrase request sees the other tenant’s W10 discarded and its own W10 accepted. The other tenant asks the identical query under the same username and receives only its own row. After revocation, Acme repeats the query, the stored candidate IDs are still present, and neither survives the gate.

```python file=check_scoped_evidence.py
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
```

The run returned one hit in one identifier query and one hit in two paraphrases. All cross-tenant and cached-revocation assertions passed. The missed paraphrase had C42 as the only allowed candidate. Authorization kept the wrong tenant’s approval away, and retrieval still has a coverage problem to investigate.

## 8.10.14.3 Extend the check across actual serving boundaries

A deployed test should exercise normal authentication and data reads under real tenant roles. If PostgreSQL row-level security also constrains the search tables, check with the app role. Superusers, roles with `BYPASSRLS`, and ordinarily the table owner can bypass those policies. Verify the database and application protections each enforce the responsibility assigned to them. Exercise lexical and dense branches, empty-result fallbacks, cached replays, fetched chunks, the model context, citation resolution, and response output. If traces can reveal evidence, test the trace sink separately under its access rules. Fixtures should cover colliding local IDs, revoked group access, and an authorized counterpart for each denied case so an implementation that silently drops everything cannot pass.

## 8.10.14.4 Try one more counterexample

Guide passes the final-text assertion, but logs the full unfiltered candidate payload before the permission check. Does the evaluation establish tenant isolation?

**Worked answer.** No. The log is an additional release boundary. Move raw evidence access behind the gate and verify the log content that actual operators can read. Test both a forbidden W10 and one that should be visible so the test also detects a path that discards evidence indiscriminately.

The best index settings help Guide find the right passage within the right corpus. The retrieval contract is complete only when the same scope survives the journey from a query vector to the citation the reader opens.

## Sources

- Thakur et al., 2021, motivate evaluating varied retrieval tasks rather than treating one setting as representative. [BEIR](https://arxiv.org/abs/2104.08663)
- PostgreSQL 16 documents row security, role exceptions, and default-deny behavior when enabled with no applicable policy. [Row Security Policies](https://www.postgresql.org/docs/16/ddl-rowsecurity.html)
- OWASP describes per-request authorization, deny-by-default, and testing access-control logic. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

Verified on: 2026-12-29
