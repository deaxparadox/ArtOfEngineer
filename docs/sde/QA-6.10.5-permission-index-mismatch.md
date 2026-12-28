<a id="topic-6-10-5"></a>
# 6.10.5 Permission/index mismatch

Acme changes who may read its Site Operations manual. A contractor still sees the handbook's seven-day badge rule, but the search index continues to nominate `W9`, the manual excerpt that names the shift supervisor. Policy lookup has a normal latency and the excerpt is textually relevant. This is a permissions incident because eligibility changed while a copy used for retrieval lagged behind it.

## 6.10.5.1 Find which copy of the permission the request used

An **access control list** (ACL) specifies which identities have which permissions on a resource. An index can store a copy of document permissions to narrow search results. The source system or designated authorization service remains authoritative for the access decision defined by Guide's contract. Test with two fixture callers in the same tenant and the same question. The eligible caller should get `C42` and `W9`. After the other caller's access to `W9` is revoked, they should get `C42` and a statement that the approver cannot be verified from permitted evidence. For that caller, the restricted excerpt must stay out of the model request and other reader-visible channels, even if the answer would happen to omit it.

Trace the tenant and authenticated subject used at the query, the permission change time or version, the indexed snapshot, and the identities and versions recorded for candidate excerpts and final context. Examine cache hits and the credential under which retrieval ran. An indexing identity that can sync documents across departments has a different job from the user identity whose access Guide must enforce. Preserve diagnostic metadata under incident access controls and avoid putting private source contents into the general log stream. If a denied excerpt reached the model or another unauthorized boundary, contain delivery, preserve the facts needed to determine scope, and follow the incident workflow.

| Observation on the same caller and request | Check next |
| --- | --- |
| Authority denies `W9`, index still selects it | ACL synchronization and whether the final authorization check blocked it. |
| Authority allows `W9`, index omits it after a grant | Source-to-index permission and content propagation, then ordinary retrieval quality. |
| Search omits `W9` but the reply includes the old approver | Cached answer, prior conversation context, or unsupported generation. |
| Search and content store disagree on revision | Exact source identity for each chunk, when the newer version became applicable, and whether the revision can be read. |

An old grant can expose content. An old denial can make the usable answer unnecessarily incomplete. Both can occur without an HTTP error. An index rebuild or safe cache invalidation can restore search coverage, but it cannot replace a request's access decision. While the issue is open, use a route that can independently establish current permission or disable the affected data path. If permission cannot be established, fail closed, meaning the request cannot release the protected material. A separately verified authorized handbook excerpt may still support a partial result.

## 6.10.5.2 Check permission before materializing the model's input

In the test design the index nominates keys, and the content store supplies text. A key includes the tenant, document, and revision. The application receives a trusted set of allowed keys for one authenticated caller under today's policy. That set is independent of the candidate IDs. Here is the part of the loop that couples each permission decision to the content that might be copied into the prompt.

```python
for key in index_hits:
    if key.tenant != tenant or key not in allowed:
        continue
    text = published.get(key)
    if text is not None:
        evidence.append(text)
```

Once `W9` is revoked, the index can still nominate it. The current `allowed` set contains `C42` alone, so `continue` moves to the next candidate before reading `W9` text. The tenant comparison also rejects a same-named record from another tenant. If the authority cannot return a decision, the function returns a distinct unavailable outcome before examining the candidates. This lets Guide distinguish unavailable verification from a checked request with little relevant evidence.

The fixture uses one coherent permission and content snapshot per request. Real requests can overlap a change. Define which authorization version is sufficient for a read, bind it to the exact resource and revision, and keep it valid through sensitive use according to the service's revocation contract. With prompt or answer caching, revalidate derived content before reuse under changed permissions or use a design that prevents outdated grants from reaching the read path. Refiltering only the visible citations cannot fix a model input or cached answer that already contains the content.

## 6.10.5.3 Rehearse revoke, grant, and index repair

Run `python code/6.10.5/permission_index.py` with Python 3.13. `Revision` is frozen so the complete identity can serve as a dictionary key and set member. `published.get(key)` returns the excerpt held under that exact key or `None` if it is absent. The synthetic content uses excerpt identifiers in place of policy text so the console shows only approved fixture values. There is no actual vector index, live authorization service, cache, or model. [permission_index.py](code/6.10.5/permission_index.py)

```python file=permission_index.py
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
```

The run returns `('checked', ('C42',))` after simulated revocation. If an eligible caller should see `W9` but the index returns only `C42`, the same context results for a different reason. The trace lets you tell the denial from the missed candidate. The fixture also simulates a subsequent policy change to `W10`, verifies that an obsolete revision stays out, then returns `('checked', ('C42', 'W10'))` once the eligible revision is in the index. During incident recovery, verify an allowed caller and a revoked caller along the repaired path, including cache-hit behavior and the actual context a provider receives. Record both assertions as reviewed regressions under [6.9.5](QA-6.9.5-stage-evaluation-and-production-regressions.md#topic-6-9-5).

## 6.10.5.4 Try it after the permission sync catches up

Fresh lookups pass both caller tests after the sync, but a repeated question is answered from a shared cache populated earlier by an eligible caller. Does the sync complete the incident response?

**Worked answer.** The cache path needs its own containment and verification. Disable or invalidate the affected cached results under the incident controls, then test cache population by an allowed caller and reuse after revocation. The returned answer, citations, and model inputs must all respect current permissions. Check separately that the allowed caller still gets a useful answer. Once Guide knows who can see the source, it still needs to know whether that source is fit to guide the task.

## Sources

- [Document-level access control and permission freshness](https://learn.microsoft.com/en-us/azure/search/search-document-level-access-overview#permission-freshness). Microsoft documents query filtering over synchronized permission metadata and the limits of indexed permission freshness.
- [Zanzibar: Google's Consistent, Global Authorization System](https://www.usenix.org/conference/atc19/presentation/pang). Pang et al., 2019. Describes the need to order content and access-control changes consistently and a production design that does so.
- [Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final). NIST SP 800-207, 2020. Supports authorization at the protected resource boundary and explicit authorization independent of implicit network trust.

Verified on: 2026-12-28
