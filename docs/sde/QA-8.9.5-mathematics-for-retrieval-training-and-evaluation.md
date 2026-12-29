<a id="topic-8-9-5"></a>
# 8.9.5 Connect the mathematics to retrieval, model training, and evaluation

Guide answers “Who approves Saturday access, and how long does a contractor badge last?” The baseline ranker finds the approver and misses the badge rule. A candidate ranker finds both, but Guide still names the shift supervisor under citation `W10`. Reporting that both systems failed the task is accurate. The team still needs to know which part to change.

## 8.9.5.1 Give each stage its own mathematical question

The retriever scores query and passage representations with operations such as the dot products in [8.9.1](QA-8.9.1-vectors-tensors-dot-products-and-norms.md#topic-8-9-1). A score produces an order. Eligibility still comes from tenant, access, date, and revision. A high dot product on `W9` can mean it is about Saturday access. The current request calls for `W10`, and authority comes from the dated record. If a trainable ranker uses labeled relevant and irrelevant passages, a loss can reward placing the relevant passage higher. The production decision still needs a scoped shortlist at usable latency.

The router has a different task. It predicts whether a request requires a live read or a handbook answer. The binary cross-entropy in [8.9.3](QA-8.9.3-entropy-and-cross-entropy.md#topic-8-9-3) can train that prediction, and [8.9.2](QA-8.9.2-probability-and-conditional-probability.md#topic-8-9-2) helps explain why the meaning of a phrase changes with the user cohort. The application needs a threshold or a clarification rule. Optimizing a loss or selecting a threshold uses different inputs and must be tested on data with independent cases.

```text
Request -> scoped ranking -> evidence packed for answer
            compare IDs       compare required coverage
          -> generated claims -> verified task outcome
```

A generator can be trained on how to write the answer. It can still produce an incorrect claim with a correct-looking citation. Evaluate whether the evidence was present, whether it actually supports the output, and whether the caller's task was satisfied. Work on the earliest boundary that failed and repeat the comparison with the other inputs fixed.

## 8.9.5.2 Score the same case at two boundaries

For this fixture the required facts are one per source: `W10` identifies the site access manager and `C42` says seven days. **Coverage** is the fraction of those required source IDs in the available context. Real passages can support multiple facts or be interchangeable, so record fact-level evidence sets when needed, as in [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2).

Guide filters out `W9`, then keeps its first two eligible hits. In the baseline, the second slot is a map. The coverage is `1/2`. The candidate context contains both required sources, so the coverage is `2/2`. If the candidate emits “shift supervisor” with `W10`, it still fails the exact claim comparison. That distinction directs the first system toward retrieval or packing and the second toward use of evidence or output validation.

```python
context = tuple(source for source in trace.ranked if source in eligible)[:limit]
required = {source for source, _ in expected}
coverage = len(required.intersection(context)) / len(required)
```

Run `python code/8.9.5/diagnose_quality.py` with Python 3.13. The inputs are prepared traces and labels. The check scores exact claims in a fixture with no live index or model. [diagnose_quality.py](code/8.9.5/diagnose_quality.py)

```python file=diagnose_quality.py
"""Score ranking coverage and emitted claims as separate outcomes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Trace:
    name: str
    ranked: tuple[str, ...]
    output: tuple[tuple[str, str], ...]


def evaluate(trace, eligible, expected, limit):
    context = tuple(source for source in trace.ranked if source in eligible)[:limit]
    required = {source for source, _ in expected}
    coverage = len(required.intersection(context)) / len(required)
    claims_match = set(trace.output) == set(expected)
    supported = claims_match and all(source in context for source, _ in trace.output)
    return context, coverage, supported


def main():
    expected = (("W10", "site access manager"), ("C42", "seven days"))
    eligible = {"W10", "C42", "map"}
    traces = (
        (Trace("lost evidence", ("W9", "W10", "map", "C42"), expected[:1]), 0.5, False),
        (Trace("wrong claim", ("W10", "C42"), (("W10", "shift supervisor"), expected[1])), 1.0, False),
        (Trace("complete", ("W10", "C42"), expected), 1.0, True),
    )
    for trace, expected_coverage, expected_success in traces:
        context, coverage, success = evaluate(trace, eligible, expected, limit=2)
        assert (coverage, success) == (expected_coverage, expected_success)
        print(trace.name, context, coverage, success)


if __name__ == "__main__":
    main()
```

Coverage improved from 0.5 to 1.0 while task success stayed false for the wrong claim. The complete trace passed both tests. For a real comparison, fix the case and approved source snapshots, trace the ranked and packed evidence, and report paired case outcomes and latency by request slice. The [cost-per-success lesson](QA-6.11.2-cost-per-successful-task.md#topic-6-11-2) shows why doubling context cost to gain occasional useful answers should be judged on successful tasks and their delays.

## 8.9.5.3 Try it when a new model looks better on its training data

The retriever and generator improve on the examples used to tune them. What would make that claim useful for deciding a release?

**Worked answer.** Evaluate separate, genuinely new case families under the same authorization and source-revision contract, and report which failures changed at each stage. A model can improve its training loss by fitting familiar examples. The next lesson examines how overlapping records make a held-out score look like evidence when it is not independent.

## Sources

- Introduces retrieval-conditioned generation with external document evidence. [Lewis et al., Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- Separates retrieval and generation dimensions in evaluation. [Es et al., Ragas: Automated Evaluation of Retrieval Augmented Generation](https://arxiv.org/abs/2309.15217)

Verified on: 2026-12-29
