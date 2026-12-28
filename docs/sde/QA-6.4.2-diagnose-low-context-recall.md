<a id="topic-6-4-2"></a>
# 6.4.2 Diagnose low context recall

Guide searched Acme's handbook and found the contractor badge rule, but selected the employee rule for the final prompt. It never looked up the separate weekend approval rule. In [6.4.1](QA-6.4.1-trace-retrieval-and-generation.md#topic-6-4-1), those missing pieces had different causes. Now give each stage a measurement that tells you which change actually recovered evidence.

## 6.4.2.1 Count facts the context can support

For this drill, **context recall** is the fraction of required, authorized facts supported by the passages at a specified boundary. The policy owner marks two facts for this question. The badge expires seven days after issuance, supported by `C42`. A shift supervisor approves weekend entry, supported by `W9`. If an equally authoritative passage from the same effective source supports the same fact, it is an alternative witness for that fact. Multiple copies still cover just one fact. A reference to the Site Operations manual, `P42`, helps locate evidence but does not contain the weekend approver.

| Evidence boundary | Passages | Required facts covered |
| --- | --- | --- |
| First eligible search results | `E42`, `C42`, `P42` | 1 of 2 |
| Initial final model context | `E42`, `P42` | 0 of 2 |
| Keep the contractor passage | `C42`, `P42` | 1 of 2 |
| Follow the manual reference | `C42`, `W9` | 2 of 2 |

Moving from the first to the second row loses one fact. The other fact was already absent. This is why increasing the final number of snippets could help with the badge duration and still leave Guide guessing about weekend entry. The table uses case-level coverage. An evaluation tool that labels support by comparing passages with statements derived from a reference may report a similar metric with a different denominator or support rule. State which facts you counted and measure the final text rather than relying on the name of a score.

If a question has no approved evidence for this caller, record that as a test of insufficient-evidence behavior. A ratio with zero required facts is undefined for this convention. Treating that case as perfect recall would mix a different capability into the retrieval results.

## 6.4.2.2 Change the stage that lost the fact

Start with `C42`, because you can see it pass search and disappear before generation. Confirm the **top-k**, the number of highest-ranked items retained at a stage. Teams often have one candidate limit at search, another after reranking, and a separate limit on context length. If you increase the reranker cutoff from two to three in this fixture, the contractor passage can survive. With no second search, the weekend rule is still absent. A more focused repair makes ranking account for the contractor role, keeps that rule, and leaves space for the approver fact. Compare the exact retained passages before and after.

If only the title of `C42` is visible, look inside the excerpt before crediting the evidence. The underlying document might contain the right rule while a **chunking** or truncation boundary separates the condition from its value. For tabular content, keep the row label with its cells. For a rule with a qualifier in the preceding paragraph, test retaining that qualifier with the rule. In this case a larger excerpt helps if it restores “contractor” or “after issuance.” Pulling in the entire handbook also adds the employee rule and consumes the budget needed for the weekend rule.

Now inspect `W9`, the missing weekend rule. The first search is scoped to the Access Handbook. In a protected diagnostic, find the expected revision by its authoritative identity and check that its text or indexed passage exists for the caller. If the authorized revision has been published and its index update is missing, inspect the indexing obligation and actual index generation. If revision 8 appears after renewal to revision 9, test publication and index freshness with the rule in [6.3.28](QA-6.3.28-stale-vector-index.md#topic-6-3-28). If it was filtered out because this user lacks access, retain the restriction and correct the test expectations. If a permitted passage disappears because it has an incorrect site or revision tag, fix the metadata and add an access-aware retrieval regression. Making the filter looser can expose content to the wrong user.

There is a separate search failure even when the metadata is right. Some approximate vector indexes first visit a limited pool of candidates, then apply the query's filters. pgvector 0.8.1 documents that behavior for its approximate indexes and supports iterative scans to visit more candidates within configured bounds. A selective filter can leave few matches even when more matching passages exist. Compare with an exact authorized query on a bounded sample and inspect the plan. If the expected passage is eligible and an exact search finds it while the approximate path does not, tune search effort or indexing for that filtered workload. That diagnosis depends on the actual database and execution plan.

For Guide's worked trace, the current `W9` is present in the authorized index. The first search never crosses from the Access Handbook to Site Operations. Add a bounded **multi-hop** lookup, a second retrieval whose target comes from the first result. Use the reference in `P42` to resolve the current Site Operations manual within the same tenant and site. Then look up its weekend approval rule and keep it with `C42`. The pointer is a search lead. Guide still applies current authorization and publication checks to the second lookup. Verify that missing references or restricted manuals do not trigger unbounded search or invent an approval rule.

## 6.4.2.3 Reproduce the coverage gaps from recorded passages

The Python example uses `evidence_by_fact` to map each expected fact to the passage IDs that independently support it. The exercise marks a second, approved witness for the same approver fact as `W9-copy`. IDs in this fixture label verified text spans. A whole-document identifier cannot prove coverage if the relevant line was truncated from the final input.

This partial fragment converts the stage's IDs to a set so repeated hits count once. For each fact, Python's `isdisjoint` reports whether that set and its alternative witness IDs have no element in common. Any fact with no witness goes into `missing`.

```python
present = set(stage_ids)
missing = tuple(
    fact for fact, alternatives in evidence_by_fact.items()
    if present.isdisjoint(alternatives)
)
```

At the initial search, `present` contains `C42`, so the missing tuple contains only “weekend approver.” For the initial final context, both facts are missing. When the repaired context contains `C42` and `W9`, the tuple is empty and both facts count as covered. The returned `Coverage` record exposes `recall` as a computed attribute using `@property`. Its denominator is the count covered plus the count missing. With no expected facts it returns `None` to keep that case out of the recall measurement.

From `docs/sde`, run `python code/6.4.2/context_recall.py` using Python 3.13 and the standard library. The four stage scores are 50%, 0%, 50%, and 100%. Assertions check alternative witnesses, a heading-only excerpt, an outdated revision, and the empty reference. The script evaluates manually labeled fixture IDs. It runs no retrieval service and does not decide whether arbitrary text supports a fact. [context_recall.py](code/6.4.2/context_recall.py)

```python file=context_recall.py
"""Locate missing, human-labeled evidence in Guide's synthetic trace."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Coverage:
    covered: int
    missing: tuple[str, ...]

    @property
    def recall(self) -> float | None:
        total = self.covered + len(self.missing)
        return self.covered / total if total else None


def measure(
    stage_ids: tuple[str, ...], evidence_by_fact: dict[str, frozenset[str]]
) -> Coverage:
    present = set(stage_ids)
    missing = tuple(
        fact for fact, alternatives in evidence_by_fact.items()
        if present.isdisjoint(alternatives)
    )
    return Coverage(len(evidence_by_fact) - len(missing), missing)


def main() -> None:
    expected = {
        "contractor validity": frozenset({"C42"}),
        "weekend approver": frozenset({"W9", "W9-copy"}),
    }
    stages = (
        ("First search", ("E42", "C42", "P42"), (1, ("weekend approver",))),
        ("Initial context", ("E42", "P42"), (0, ("contractor validity", "weekend approver"))),
        ("Keep contractor passage", ("C42", "P42"), (1, ("weekend approver",))),
        ("Follow manual reference", ("C42", "W9"), (2, ())),
    )
    for name, passages, (covered, missing) in stages:
        result = measure(passages, expected)
        assert result == Coverage(covered, missing)
        print(f"{name}: recall={result.recall:.0%}, missing={result.missing}")

    assert measure(("C42", "W9-copy", "W9-copy"), expected).recall == 1.0
    assert measure(("C42-heading", "W9"), expected).missing == ("contractor validity",)
    assert measure(("C42", "W8"), expected).recall == 0.5
    assert measure((), {}).recall is None


if __name__ == "__main__":
    main()
```

## 6.4.2.4 Try it when all facts are in the search results

Both `C42` and `W9` survive search and reranking, but the final prompt excerpts end before the issuance condition and the name of the approver. The candidate dashboard reports full recall. Which change would you try first, and what should you score on the next run?

**Worked answer.** Repair the text excerpt and context budget so the applicable wording survives into the actual model input. Then label or check the emitted excerpts and compute final-context recall again. The candidate measurement is still useful because it shows the evidence reached ranking. The emitted-context measurement tells you what information the generator can use. Once both facts reach it, compare what the model says with what those facts actually support.

## Sources

- OpenAI. Context recall as an evaluation signal for question answering over documents. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- pgvector 0.8.1. Selective filters with approximate indexes and iterative scans. [Filtering](https://github.com/pgvector/pgvector/blob/v0.8.1/README.md#filtering)
- OpenAI. Asynchronous index operations and eventual consistency of managed vector store file removal. [Retrieval](https://developers.openai.com/api/docs/guides/retrieval)
- Yang et al., EMNLP (2018). Multi-document reasoning with sentence-level evidence supervision. [HotpotQA](https://aclanthology.org/D18-1259/)

Verified on: 2026-12-28
