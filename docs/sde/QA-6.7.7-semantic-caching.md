<a id="topic-6-7-7"></a>
# 6.7.7 Semantic caching

One Acme contractor asks Guide, “Who approves my Saturday entry?” A second asks, “Who signs off weekend access for my shift?” An exact text cache treats them as different. A **semantic cache** searches for an earlier query close in meaning and may reuse its answer. That can avoid a new generation. The same search might also return a superficially similar question about an employee or a different site.

## 6.7.7.1 Limit where a similar answer can be reused

An **embedding** represents the text as a vector of numbers. Nearby vectors can identify paraphrases, even when the words differ. **Cosine similarity** measures how closely two vectors point in the same direction. A score near one means they are close under that measure. A similarity score cannot establish that a date, action intent, user role, or policy exception is identical. “Who approves Saturday entry?” and “Has my Saturday entry been approved?” require different evidence.

Guide limits this cache to read-only policy explanations that are suitable for reuse. It builds a scope from trusted tenant, site, role, request intent, and effective policy revision. Select the caller's current scope before searching. In a real system, response language, personalized fields, and prompt or schema versions can also affect equivalence. Retain the answer's complete source dependencies and verify present authorization and freshness before returning it. A previously authorized answer can become ineligible because source permissions changed while its time to live, the expiry interval, has yet to end.

Only compare eligible candidates. Once a candidate is eligible, check that the similarity threshold and any required structured fields are satisfied. The result can still be wrong if the query contains a qualifier the system ignored. Test paraphrases alongside near matches involving dates, negation, multiple parts, and recently revised rules. Cache approved and sufficiently grounded answers. Record unsuccessful or uncertain candidates as misses when the reuse rule cannot establish equivalence. A read-only cache has no role in proving that a ticket action succeeded.

## 6.7.7.2 Reproduce the boundary before tuning the score

The exercise uses hand-chosen vectors. Acme's stored answer has vector `(1.0, 0.1)`, and a paraphrase has `(1.0, 0.0)`. Their cosine similarity is about 0.995. A Beta entry is deliberately an exact vector match with 1.0. Returning the nearest vector across the entire store would choose Beta. Instead the loop skips ineligible entries before it scores a candidate. The partial fragment checks scope equality, expiry, and whether all of the entry's dependency identifiers occur in the current authorized source set.

```python
if (entry.scope != scope or entry.expires_at <= now
        or not entry.dependencies <= current_sources):
    continue
score = cosine(vector, entry.vector)
```

At time 99, the Acme answer is eligible until time 100 and beats the 0.98 similarity threshold. Removing Site Operations revision 9 from the authorized set makes the same vector miss. Changing the intent or policy revision also prevents reuse. A production service would get this evidence from trusted metadata and a current permission check before returning the answer. The expiry, revision, and permission fixtures here are inputs to the example rather than a distributed authorization implementation.

Run `python code/6.7.7/semantic_cache.py` from `docs/sde` with Python 3.13 and the standard library. It performs a linear scan over a small set of labeled records, using synthetic vectors and no model or database. Use provider-specific distance conventions when replacing the scan with an index. Some systems define lower distances as closer, while this example uses higher similarity as closer.

Runnable file [semantic_cache.py](code/6.7.7/semantic_cache.py).

```python file=semantic_cache.py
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
```

## 6.7.7.3 Price only the hits that are safe enough to serve

Suppose embedding and lookup cost $0.0004 per eligible request, and each verified hit avoids $0.004 of work. A 35% verified hit fraction saves `0.35 × $0.004 - $0.0004 = $0.001` per request before storage and maintenance. At 10% the measured savings and lookup costs tie. Record latency on both hits and misses, since misses pay for the lookup before the normal work. Review sampled hits for correctness and authorization. Lowering the similarity threshold can make the hit chart rise while the useful completion rate falls.

## 6.7.7.4 Try it after a policy revision

The incoming question is byte-for-byte the same as one answered yesterday. The cached entry cites revision 9 and is still within its expiry window. Revision 10 just became effective. What happens?

**Worked answer.** The revision-9 result cannot satisfy the current scope. Reuse a revision-10 answer only if all of its other conditions pass. Otherwise fetch currently authorized evidence and generate a new answer. Failed cache reuse can still leave much of the same work to do in the background. [6.7.8](QA-6.7.8-batch-apis.md#topic-6-7-8) explores when that work can wait for a different execution service.

## Sources

- [Redis, Cache LLM Responses](https://redis.io/docs/latest/develop/ai/redisvl/user_guide/how_to_guides/llmcache/) documents semantic reuse, metadata filters, similarity, and expiration.
- [Azure API Management, Semantic Cache Lookup](https://learn.microsoft.com/en-us/azure/api-management/llm-semantic-cache-lookup-policy) discusses lookup by vector proximity, partitioning, and incorrect or stale hits.
- [Sentence Transformers, Semantic Search](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html) explains embedding text and ranking nearby vectors.

Verified on: 2026-12-28
