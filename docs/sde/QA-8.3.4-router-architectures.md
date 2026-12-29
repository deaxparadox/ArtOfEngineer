<a id="topic-8-3-4"></a>
# 8.3.4 Router architectures

Three requests arrive in the same Guide session. “When does this badge expire?” needs the selected visit record. “Who signs off on Saturdays?” needs dated policy evidence. “Can you check both before preparing a draft?” needs both and may lead to a write. Sending every request through the weekend review workflow would spend extra time, and a policy answer could be mistaken for a decision about this person's actual visit.

## 8.3.4.1 Route by evidence and intent

A **router** maps a request to one or more handlers. A handler is an application component that takes responsibility for a defined part of the task. The selected-visit UI already provides an exact reference. If it submits a badge-expiry action, code can route it by that field. For free text, rules or a classification model can propose which facts the user needs. The router receives that proposal and trusted application context separately. A model can predict that a visit is relevant. Resolving a real visit for this caller belongs to the application.

```text
Trusted case + classified intent -> check prerequisites
   missing target -> clarification
   one fact       -> scoped handler
   two facts      -> both handlers -> combine results
   draft request  -> review workflow
```

A one-route classifier is appropriate when categories are mutually exclusive. Mixed questions call for **fan-out**, sending the needed parts to several handlers. Two independent reads may run concurrently, with an explicit join that records a policy answer, badge status, or a supported partial result. Broadly querying both handlers on every turn adds work and may expose context to a path that had no business reading it. Each handler still checks the scope of its own request.

A hierarchy can keep the first choice cheap. For example, dashboard actions go directly to their workflow, and the chat path runs intent classification only where it adds information. A persistent **handoff** is a different choice. The newly selected specialist becomes responsible for subsequent turns until control changes again. If the policy specialist remains active and the next user question is “What about my badge?”, it still needs a return path or a handoff that carries the relevant visit reference. [8.2.10](QA-8.2.10-when-not-to-use-rag.md#topic-8-2-10) explains how the underlying evidence sources differ.

## 8.3.4.2 Check a route before acquiring evidence

In the fixture, `evidence_needed` is a normalized classification, and `has_visit` and `has_site_and_date` come from a trusted case resolution. The request can require two kinds of evidence. A draft needs an exact visit and a known site and date regardless of which facts a classifier mentioned. A missing visit stops the combined fixture route before running either read. That is an explicit product choice for this UI. For a compound read-only question, another reasonable contract could return current policy and ask for the missing visit.

```python
if ("badge" in needed or request.wants_draft) and not request.has_visit:
    return ("clarify_visit",)
if ("policy" in needed or request.wants_draft) and not request.has_site_and_date:
    return ("clarify_site_date",)
if request.wants_draft:
    return ("review_workflow",)
```

When both facts are requested and both prerequisites are present, the router returns a pair of read handler names. The tuple describes the planned route. It does not execute the handlers. Run `python code/8.3.4/route_access.py` with Python 3.13. The fixture supplies prepared labels and boolean readiness checks. A real caller gate would resolve specific tenant, visit, site, and date values and pass them as checked inputs. [route_access.py](code/8.3.4/route_access.py)

```python file=route_access.py
"""Route normalized requests before any evidence is fetched."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    evidence_needed: tuple[str, ...]
    has_visit: bool
    has_site_and_date: bool
    wants_draft: bool = False


def route(request):
    allowed = {"badge", "policy"}
    needed = set(request.evidence_needed)
    if not needed or not needed <= allowed:
        return ("clarify",)
    if ("badge" in needed or request.wants_draft) and not request.has_visit:
        return ("clarify_visit",)
    if ("policy" in needed or request.wants_draft) and not request.has_site_and_date:
        return ("clarify_site_date",)
    if request.wants_draft:
        return ("review_workflow",)
    return tuple(name for name in ("badge", "policy") if name in needed)


def main():
    requests = (
        Request(("badge",), True, True),
        Request(("policy",), False, True),
        Request(("badge", "policy"), True, True),
        Request(("badge", "policy"), False, True),
        Request(("badge", "policy"), True, True, wants_draft=True),
    )
    results = tuple(route(request) for request in requests)
    assert results == (
        ("badge",), ("policy",), ("badge", "policy"),
        ("clarify_visit",), ("review_workflow",),
    )
    assert route(Request(("open_gate",), True, True)) == ("clarify",)
    for result in results:
        print(result)


if __name__ == "__main__":
    main()
```

The run selected a badge handler, a policy handler, both handlers, a clarification, and a review workflow. It also rejected an unsupported label. Evaluate a real classifier with pairs that differ by one consequential detail, such as “Do contractors generally need a Saturday approver?” and “Can you draft this visit for approval?” Record misroutes by class and measure the resulting task outcome. Confusing two read handlers wastes work. Confusing a read with a write proposal needs a separate authorization boundary even if classification accuracy is high.

## 8.3.4.3 Try it when the specialist lacks a required value

A follow-up says “What about this Saturday?” The user has two sites in context. A model assigns the policy route with high confidence. Should Guide run it?

**Worked answer.** The route label can be correct while its required site is missing. Ask which site to use, or explicitly evaluate both if the caller requests that comparison and can access both. Log the high-confidence intent separately from target resolution. Once the request is routed and its steps are known, the next problem is retaining those steps through an interruption.

## Sources

- Explains code- or model-based routing and the role of distinct task categories. [Anthropic, Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Describes classification, parallel dispatch, and synthesis in the router pattern. [LangChain, Router](https://docs.langchain.com/oss/python/langchain/multi-agent/router)
- Describes retaining an active specialist across turns and passing control explicitly. [LangChain, Handoffs](https://docs.langchain.com/oss/python/langchain/multi-agent/handoffs)

Verified on: 2026-12-28
