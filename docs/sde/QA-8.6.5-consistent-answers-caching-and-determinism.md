<a id="topic-8-6-5"></a>
# 8.6.5 Consistent answers at scale: caching and determinism

On Friday, dozens of Acme coordinators ask Guide who approves Saturday access at Site A. The first answers correctly say “shift supervisor” under `W9`. A new approved revision, `W10`, changes the approver to the site access manager. Which answer should be consistent? Two requests about the same effective policy ought to return the same verified fact. A request covered by the new policy ought to change, even when the wording is identical.

## 8.6.5.1 Define what consistency the product promises

Distinguish reproducible facts from identical prose. For a current policy question, Guide can resolve the right signed-off revision, read the approver field, and render it with a fixed template. This path is **deterministic** for the same authoritative input, versioned configuration, and formatting rules. It gives every caller who is eligible for those facts an answer with the same meaning. More complex questions can still require generation. Pin the model release and prompt and tool schema versions where possible, record their versions, and control retrieval ordering. Reducing temperature can make output less variable, as discussed in [8.1.3](QA-8.1.3-temperature-and-top-p.md#topic-8-1-3). Test application invariants such as verified facts and citations rather than assuming a model with fixed parameters always emits the same bytes. Identical prose also tells you nothing about whether the source is still current.

Version the dependencies that decide the fact. If an as-of question intentionally refers to an earlier date, an authorized answer under `W9` is correct for that date. If two evidence candidates tie, specify the stable source identity that breaks the tie. If the source is unknown or the grant is revoked, a cached sentence cannot provide the missing authority. That distinction sets the boundary for reuse.

## 8.6.5.2 Choose which work can be cached

| Reuse layer | What it saves | What the serving path still decides |
| --- | --- | --- |
| Prompt-prefix cache | Reprocessing the same model-input prefix | Generation, current scope, evidence, and output validation |
| Retrieval or evidence cache | Repeated source search or assembly | Eligibility, current versions, and whether that evidence supports this request |
| Exact answer cache | Recomputing a validated answer with the same dependencies | Whether the request shares the cache key and is authorized now |
| Semantic answer cache | Recomputing a validated answer for a sufficiently similar request | Whether meaning, evidence, and scope have also been preserved |

Separate provider-side prompt-prefix reuse, discussed in [6.7.4](QA-6.7.4-prompt-caching.md#topic-6-7-4), from serving a saved response. Prompt caching can cut input processing for a stable prefix while the model still generates a response to the present request. An answer cache reuses that response. With semantic caching, a similar question can differ by site, date, or negation. [6.7.7](QA-6.7.7-semantic-caching.md#topic-6-7-7) exercises those boundaries. For the known Site A approval lookup, an exact cache over a typed intent and its dependencies is easier to reason about.

Use the version and current access scope from trusted sources. An **access epoch** here is a version marker for applicable grants or policy. Guide can advance it when those conditions change so a request under new access rules uses a different key. Always check current access and applicable revision before reusing the result. A **time to live**, or TTL, gives a cache entry a limited lifetime and bounds how long invisible copies may stick around under its expiry policy. It cannot detect a policy change before expiry. Use versioned keys, invalidate or retire stale entries, and check how in-flight reads behave during updates.

## 8.6.5.3 Verify a hit and a forced miss

The fixture is one fixed English template for one intent. `Scope` contains the tenant, site, applicable date, audience, and access epoch. Its `Policy` record has already been selected by the trusted current or historical source. Before accessing the dictionary, reject absent grants and unavailable evidence.

```python
key = ("weekend_approver", scope, policy.revision, "render-v1")
if key in cache:
    return "hit", cache[key]
```

With the original scope and `W9`, the second request hits. When revision `W10` applies, the key changes and a miss renders the site access manager. When the grant context advances, a different access epoch likewise creates a miss. Revocation rejects the request even while the old entry still exists. Run `python code/8.6.5/versioned_policy_cache.py` with Python 3.13. This dictionary fixture exercises correctness at these boundaries. It makes no cost, concurrency, or latency claim. [versioned_policy_cache.py](code/8.6.5/versioned_policy_cache.py)

```python file=versioned_policy_cache.py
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
```

The run verified all six outcomes. In a shared system, include locale and time-zone rules where they affect output, and include prompt, model, and validation policy versions when serving saved generated answers. Check current authorization right before returning sensitive data and model the consistency boundary for policy publication. Coalescing identical in-flight cache misses can reduce traffic, but should share only work with the same scope and dependencies. [5.5.16](QA-5.5.16-high-volume-chatbot.md#topic-5-5-16) walks through those races.

## 8.6.5.4 Try it when the hit rate looks excellent

A release improves the answer cache hit rate by combining “who approves for Site A?” with “who used to approve for Site A?” Both test answers have valid citations. How do you judge the release?

**Worked answer.** Distinguish current and historical intent and inspect whether each citation is valid for that date. Run a paired evaluation with revision transitions and permission changes, and record correct reuse, stale hits, and cross-scope failures separately. Compare [cost per successful task and tail latency](QA-6.11.2-cost-per-successful-task.md#topic-6-11-2) once those outcomes are known. A regulated workflow may require a stronger record of what information was used and why it was disclosed, even when the answer is cheap to reuse.

## Sources

- Describes reuse of work for shared input prefixes. [OpenAI, Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)
- Explains variability in model outputs and evaluation across prompt or model changes. [OpenAI, Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- Describes cache keys, freshness, and restrictions on shared reuse in HTTP caches. [RFC 9111, HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)

Verified on: 2026-12-28
