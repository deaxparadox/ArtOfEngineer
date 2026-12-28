<a id="topic-6-6-2"></a>
# 6.6.2 Retrieval metrics: context recall/precision and MRR

Guide's search returns the contractor badge rule first. The team sees that it found a useful passage, yet the model omits the weekend approver. The question required two facts, pulled from different manuals. What would the ranking have to contain before we could expect an answer to both parts?

## 6.6.2.1 Count the missing facts and the space spent finding them

Inspect the actual passages sent to the model. For Guide's two-part question, `C42` says a contractor badge expires seven days after issuance and `W9` names the shift supervisor as the weekend approver. `E42` describes the employee badge rule. `P42` points to the Site Operations manual but does not contain the approver. It can be useful at search time. Here the policy owner labels direct evidence for answering the question at the **final context** boundary.

As in [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2), **context recall** counts the fraction of required facts that the retained context supports. A context of only `C42` supports one of the two facts, so recall is `1 / 2`. Every supplied passage directly helps answer the question. With our **context precision** convention, the fraction of supplied passage slots judged relevant, precision is `1 / 1`. High precision here tells us the limited context is focused. It also leaves the approver question unanswered.

Expand the context to `E42, C42, W9, P42`. Recall is now `2 / 2`. Precision falls to `2 / 4` because two of four slots carry direct evidence. Guide can use that combination to investigate whether the cost of extra context brought needed coverage. If the passages vary greatly in length, a slot fraction estimates the count of relevant passages. Use a separate token or character count to study how much of the prompt budget they occupy.

Specify which precision variant you mean. The Ragas documentation also describes a rank-sensitive definition that averages the precision at the positions where relevant passages appear, dividing by the number of relevant retrieved items. In the four-passage result, ranks two and three contribute `1 / 2` and `2 / 3`. Their mean is `7 / 12`. Swapping both relevant passages to the front brings that rank-sensitive score to 1 while ordinary slot precision remains `2 / 4`. A trailing irrelevant passage still takes context space. The sample code uses slot precision so readers can see that cost directly.

## 6.6.2.2 Measure how early useful evidence arrives

**Reciprocal rank** is one divided by the one-based position of the first relevant result. If no relevant result appears by the specified cutoff, the score for that answerable question is zero. **Mean reciprocal rank**, or MRR, averages those scores across questions. An evaluation using up to four passages might yield:

| Question | Passages in order | Reciprocal rank |
| --- | --- | ---: |
| Badge duration only | `C42, E42, P42` | 1 |
| Duration and Saturday approver | `E42, C42, W9, P42` | 1/2 |
| Duration and Saturday approver, older retrieval | `E42, P42` | 0 |

The mean is `(1 + 1/2 + 0) / 3 = 1/2`. If the middle result loses `W9` while retaining `C42` in second place, its reciprocal rank stays the same and its context recall falls. MRR is especially useful when early access to one relevant item matters. For questions with multiple required facts, keep coverage visible too. Report the cutoff and whether ranking metrics describe search candidates or the final ordered context.

## 6.6.2.3 Reproduce the scores from labeled passages

The fixture maps each fact to IDs of retained passages that independently support it. `present` is a set so a repeated ID never supplies a second fact. The set intersection tests whether one of the reviewed witnesses is available. In this partial fragment, `enumerate` numbers the ranked passage slots starting at one. The generator yields a rank only when that passage is on the relevant list. `next` returns the first such rank or the `None` default when there is no match.

```python
first_rank = next(
    (rank for rank, passage in enumerate(ranked, start=1) if passage in relevant),
    None,
)
```

With `E42, C42, W9, P42`, the first check skips `E42`, the second yields 2, and the remaining slots have no effect on reciprocal rank. The coverage calculation still checks `W9` for the approver. Precision counts the supplied slots, so duplicate relevant slots can inflate it without adding coverage. Inspect duplicates explicitly if the retriever can emit the same content repeatedly.

Run `python code/6.6.2/retrieval_metrics.py` from `docs/sde` with Python 3.13 and its standard library. The example uses exact fractions for its assertions. Every answerable case is included in the MRR, including the miss. An empty context gives undefined slot precision because there are no slots. Cases with no authorized answerable facts are excluded from recall and rank aggregates under this convention. Evaluate their abstention behavior and permission checks separately. The script uses reviewed labels and does no text inference. To score facts that need several passages jointly, record the required set and require every passage in that set.

Runnable file [retrieval_metrics.py](code/6.6.2/retrieval_metrics.py).

```python file=retrieval_metrics.py
"""Measure retained, manually annotated passages for three Guide cases."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Scores:
    recall: Fraction | None
    precision: Fraction | None
    reciprocal_rank: Fraction | None


def score_context(ranked, evidence_by_fact):
    present = set(ranked)
    covered = sum(
        bool(present.intersection(witnesses))
        for witnesses in evidence_by_fact.values()
    )
    relevant = set().union(*evidence_by_fact.values())
    recall = Fraction(covered, len(evidence_by_fact)) if evidence_by_fact else None
    precision = (
        Fraction(sum(passage in relevant for passage in ranked), len(ranked))
        if ranked else None
    )
    first_rank = next(
        (rank for rank, passage in enumerate(ranked, start=1) if passage in relevant),
        None,
    )
    reciprocal_rank = None
    if evidence_by_fact:
        reciprocal_rank = Fraction(1, first_rank) if first_rank else Fraction(0)
    return Scores(recall, precision, reciprocal_rank)


def main():
    duration = {"duration": {"C42"}}
    both = {**duration, "approver": {"W9"}}
    lookups = (
        (("C42", "E42", "P42"), duration),
        (("E42", "C42", "W9", "P42"), both),
        (("E42", "P42"), both),
    )
    a, b, c = (score_context(ranked, facts) for ranked, facts in lookups)
    assert a == Scores(Fraction(1), Fraction(1, 3), Fraction(1))
    assert b == Scores(Fraction(1), Fraction(1, 2), Fraction(1, 2))
    assert c == Scores(Fraction(0), Fraction(0), Fraction(0))
    ranks = [a.reciprocal_rank, b.reciprocal_rank, c.reciprocal_rank]
    assert sum(ranks) / len(ranks) == Fraction(1, 2)

    repeated = score_context(("C42", "C42", "E42"), both)
    assert repeated == Scores(Fraction(1, 2), Fraction(2, 3), Fraction(1))
    assert score_context((), both) == Scores(Fraction(0), None, Fraction(0))
    assert score_context((), {}) == Scores(None, None, None)
    print("Three answerable lookups have MRR 1/2. Duplicate slots add no coverage.")


if __name__ == "__main__":
    main()
```

## 6.6.2.4 Try it when a duplicate improves the dashboard

The two-part question gets `C42, C42, E42`. Which metric reveals the missing approver, and what should the team check about its precision count?

**Worked answer.** Reciprocal rank is 1. Slot precision is `2 / 3` because both `C42` slots are relevant. Recall is `1 / 2` because the pair of copies still covers only duration. Measure repeated content and compare precision under a documented deduplication policy. Even after both facts arrive, Guide can omit or misstate them. [6.6.3](QA-6.6.3-generation-metrics.md#topic-6-6-3) measures that part of the path.

## Sources

- [NIST TREC-8 Question Answering Track Report](https://trec.nist.gov/pubs/trec8/papers/qa_report.pdf) defines the reciprocal-rank score and its average across questions.
- [Ragas Context Recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/) documents claim-based context coverage and other reference conventions.
- [Ragas Context Precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/) documents both the rank-sensitive score and the ID-based fraction.

Verified on: 2026-12-28
