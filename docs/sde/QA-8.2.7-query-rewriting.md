<a id="topic-8-2-7"></a>
# 8.2.7 Query rewriting

The contractor has just discussed a Site A badge from `C42`. They follow up with “Who clears it on Saturday?” Guide passes the follow-up to search by itself and gets a list of gate procedures from several sites. A reranker can compare those passages with the words it was given. It cannot infer the missing site from a conversation it never received.

## 8.2.7.1 Recover the missing reference without changing the task

**Query rewriting** creates a retrieval-oriented formulation of the user's request. In a conversation, it can turn a dependent follow-up into a standalone question. Here `it` refers to the access discussed earlier, the role is contractor, and `Saturday` resolves to a particular date in the conversation's site timezone. Guide wants a query like “Who approves access for a contractor at Site A on 2026-12-19?” The earlier exact identifier `C42` can be kept as a reference for retrieval without forcing every result to be that document. The approver evidence is in `W9`.

Resolve entities from reliable context. Prefer explicit user clarifications, verified app state, or structured source and conversation references. Keep the original wording available. A rewrite can drop a negation, change a role, replace a policy ID, or turn an as-of query into a current query. If two sites are plausible, ask which one applies or use a documented behavior that preserves the ambiguity without disclosing unverified facts. Agreement between a rewriter and retriever does not establish that Guide answered the question originally asked. The CANARD dataset is an example of supervised evaluation for rewriting contextual questions while preserving their meaning.

The retrieval query is also separate from the authorization filter. A model rewrite can propose words and references, but the application derives allowed tenants and sites from trusted context and caller permissions. Apply the same checks to original and rewritten queries. Feed retrieved results into the original task's answer contract. A rewrite that expands a search term is useful only within that boundary.

## 8.2.7.2 Choose the transformation the request needs

Resolve the antecedent first when the original request leaves one implied. An already standalone exact-ID request may need no rewrite. When Guide needs both the badge's lifetime and the weekend approver, **query decomposition** can create two narrower searches and then require evidence for both. A paraphrase is different. It restates the same information need, such as “approves access” for “clears me to come in.” Some applications search the original and rewritten query in parallel and combine candidates by stable ID or by a method such as [8.2.5](QA-8.2.5-hybrid-search.md#topic-8-2-5). This maintains a path for an exact reference even if the rewrite accidentally removes it. Extra branches consume retrieval and ranking budget and can introduce more distractors.

Measure the new query as an intermediate outcome. For each example, record the original, the proposed rewrite, the authoritative filter, and which eligible evidence survives search, reranking, and packing. Compare original-only and rewritten paths on the same case IDs. If more questions find the right rule but an important subset drifts to the wrong tenant or effective date, inspect that subset independently. A fluent rewrite is a candidate input, not the success metric. The Rewrite–Retrieve–Read study examines rewriting as an explicit stage and evaluates its effect on downstream retrieval-augmented question answering.

## 8.2.7.3 Resolve one known follow-up in code

The fixture handles one already-classified approval intent. Another step has interpreted the relative date and built structured `Subject` records. `approval_plan` counts distinct candidate subjects with a set. A duplicated Site A observation still represents one candidate. Site A and Site B together give two possible targets, so the function returns a clarification status and schedules no search.

```python
subjects = set(possible_subjects)
if len(subjects) != 1:
    return Plan("clarify", (), None)
subject, = subjects
```

The one-element unpacking binds the only resolved subject. The template assembles a standalone question using that subject's normalized date, site, role, and reference. `Plan` returns both the unchanged original query and the standalone one. The chosen site is carried as a separate filter input. A deployed search would also check the authenticated tenant, the user's access to that site, and the applicable revision. Run `python code/8.2.7/rewrite_query.py` with Python 3.13. The exercise does not use a model to infer state or perform retrieval. [rewrite_query.py](code/8.2.7/rewrite_query.py)

```python file=rewrite_query.py
"""Resolve a known Guide follow-up from trusted, structured conversation state."""

from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True)
class Subject:
    site: str
    role: str
    day: date
    reference: str


@dataclass(frozen=True)
class Plan:
    status: str
    queries: tuple[str, ...]
    site_filter: str | None


def approval_plan(question, possible_subjects):
    subjects = set(possible_subjects)
    if len(subjects) != 1:
        return Plan("clarify", (), None)

    subject, = subjects
    expanded = (
        f"Who approves access for a {subject.role} at {subject.site} "
        f"on {subject.day.isoformat()}? Earlier reference: {subject.reference}."
    )
    return Plan("search", (question, expanded), subject.site)


def main():
    saturday = date(2026, 12, 19)
    site_a = Subject("site-a", "contractor", saturday, "C42")
    site_b = replace(site_a, site="site-b")
    question = "Who clears it on Saturday?"
    plan = approval_plan(question, (site_a, site_a))
    assert plan.status == "search" and plan.site_filter == "site-a"
    assert plan.queries[0] == question
    assert plan.queries[1] == (
        "Who approves access for a contractor at site-a on 2026-12-19? Earlier reference: C42."
    )
    assert approval_plan(question, (site_a, site_b)) == Plan("clarify", (), None)
    assert approval_plan(question, ()) == Plan("clarify", (), None)
    print("Search using:", plan.queries)
    print("Trusted site filter:", plan.site_filter)
    print("With two plausible sites:", approval_plan(question, (site_a, site_b)).status)


if __name__ == "__main__":
    main()
```

The run produced the two Site A query variants and the Site A filter. In a second run with distinct Site A and Site B subjects it returned `clarify`. This tests a reliable behavior for missing context before using free-form model rewrites. In a model-assisted implementation, validate invariants such as exact IDs, dates, and explicit exclusions. Fall back to the original or ask for clarification when the proposed search leaves the authorized, intended scope.

## 8.2.7.4 Try it when the rewrite silently changes the date

The caller now asks “Who approved access last Saturday?” The rewriter changes this to “Who approves Saturday access?” Which issue is more serious than a lost keyword?

**Worked answer.** The rewrite has changed an as-of or event question into one about the current rule. Confirm whether the user wants the actual decision record or who had authority under the policy effective that day. Preserve the resolved date and use the corresponding authorized source. Then compare the original and revised query paths against a historical example. At scale, choosing which site and effective date to search also decides how much of the index Guide has to visit.

## Sources

- Elgohary, Peskov, and Boyd-Graber, 2019. Introduces CANARD and contextual-to-standalone rewriting. [Can You Unpack That? Learning to Rewrite Questions-in-Context](https://aclanthology.org/D19-1605/)
- Ma et al., 2023. Studies query rewriting as a separate stage in retrieval-augmented generation. [Query Rewriting for Retrieval-Augmented Large Language Models](https://arxiv.org/abs/2305.14283)

Verified on: 2026-12-28
