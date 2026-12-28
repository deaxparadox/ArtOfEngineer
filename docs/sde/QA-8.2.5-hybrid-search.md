<a id="topic-8-2-5"></a>
# 8.2.5 Hybrid search

The contractor asks, “How long is the badge in `C42` good for, and who clears me to come in Saturday?” The familiar ID gives Guide a strong lexical clue about the badge rule. For the approver, “clears me to come in” is a paraphrase of “requires approval.” The two parts of one request favor different ways of finding evidence.

## 8.2.5.1 Get two ranked lists on the same eligible collection

**Lexical retrieval** ranks records with evidence from query words, identifiers, or phrases. An **inverted index** links a term to the documents or chunks that contain it. A common ranker is **BM25**, which accounts for how often terms match, how rare they are in the indexed collection, and how long the matching text is. Repeating one word adds diminishing benefit. For a reference such as `C42`, inspect tokenization and keep a dedicated exact-ID lookup or exact field as well. A search analyzer, the component that turns text into searchable terms, may split or normalize identifiers. An unambiguous authorized ID can be looked up directly when the task requires that exact document.

**Dense retrieval** ranks learned text vectors, as in [8.2.3](QA-8.2.3-embeddings-and-cosine-similarity.md#topic-8-2-3). It can retrieve `W9` for a paraphrase with little literal overlap, and it may treat `C42` and a visually similar identifier as close. **Hybrid search** combines evidence from more than one search method. In this exercise Guide searches both branches, with the same trusted tenant, permission, and revision constraints. Each branch returns ranked canonical chunk IDs. Using the same identity on both paths lets Guide recognize that two results refer to one piece of evidence.

| Rank | Lexical branch | Dense branch |
| ---: | --- | --- |
| 1 | `C42` | `W9` |
| 2 | Badge renewal form | `C42` |
| 3 | `W9` | Gate map |

With two context slots, the lexical top two would omit the approver passage. The dense top two happen to cover both facts in this case. Combining the lists gives Guide a way to preserve evidence from both search signals without asserting that either will always get the top two right. The structured filters still apply when results from separate indexes arrive on different schedules.

## 8.2.5.2 Combine ranks without adding incompatible scores

Suppose BM25 puts `C42` at 14.3 and cosine gives it `0.62`. Adding the raw numbers would mostly reflect choice of units. A learned or tuned score combination can use more information, but it needs calibration on representative queries. **Reciprocal rank fusion** (RRF) uses the positions instead. For every list in which a chunk appears, add `1 / (k + rank)` to its score. `rank` starts at one. `k` is a smoothing constant that controls how much the top spots dominate. RRF calls a smaller rank a stronger contribution. A missing result contributes nothing for that branch.

With illustrative `k=60`, `C42` earns `1/61 + 1/62`, and `W9` earns `1/63 + 1/61`. Both end above the renewal form, which gets `1/62` only. Agreement across two lists can lift a result above one that appears in only one list. This helps when two methods find the same valuable passage. If they share a systematic bias, agreement can lift the wrong passage. Tune candidate sizes and any weighting using reviewed cases rather than interpreting the fusion score as confidence in the policy.

## 8.2.5.3 Trace the two branches into a single ordering

The example receives two already-ranked lists. `enumerate(ranking, start=1)` attaches the one-based position. `defaultdict(float)` starts a new ID at zero. `seen` resets per branch, so `C42` can contribute once on each branch. An accidental duplicate within a branch fails before it can contribute twice. After both lists run the sort uses descending score and ascending ID for ties.

```python
for position, chunk_id in enumerate(ranking, start=1):
    if chunk_id in seen:
        raise ValueError(f"duplicate result in one branch: {chunk_id}")
    seen.add(chunk_id)
    scores[chunk_id] += 1 / (smoothing + position)
```

Run `python code/8.2.5/fuse_search.py` with Python 3.13. The fixture demonstrates fusion over prepared rankings and a single-branch comparison. It neither calls BM25 nor computes embeddings. [fuse_search.py](code/8.2.5/fuse_search.py)

```python file=fuse_search.py
"""Fuse prepared, eligible search results using reciprocal rank fusion."""

from collections import defaultdict
from math import isclose


def fuse(rankings, smoothing=60):
    if smoothing < 0:
        raise ValueError("smoothing must be nonnegative")

    scores = defaultdict(float)
    for ranking in rankings:
        seen = set()
        for position, chunk_id in enumerate(ranking, start=1):
            if chunk_id in seen:
                raise ValueError(f"duplicate result in one branch: {chunk_id}")
            seen.add(chunk_id)
            scores[chunk_id] += 1 / (smoothing + position)
    return sorted(scores.items(), key=lambda row: (-row[1], row[0]))


def main():
    lexical = ("C42", "badge-form", "W9")
    dense = ("W9", "C42", "gate-map")
    combined = fuse((lexical, dense))
    assert [source for source, _ in combined] == ["C42", "W9", "badge-form", "gate-map"]
    assert isclose(combined[0][1], 1 / 61 + 1 / 62)
    assert isclose(combined[1][1], 1 / 63 + 1 / 61)
    assert [source for source, _ in fuse((lexical,))][:2] == ["C42", "badge-form"]
    for source, score in combined:
        print(f"{source}: {score:.6f}")


if __name__ == "__main__":
    main()
```

The run returned `C42`, `W9`, the badge form, and the gate map in that order. Inspect each branch's candidate IDs and the union separately from what survives fusion and packing. Test phrases, exact IDs, restrictions, and kinds of paraphrases where each system has different misses. Track latency because the branches may run concurrently but the fusion step still waits for the results it requires. If a branch times out and the other produces a supported partial answer, record that as degraded operation under the application's contract. An empty successful branch and a failed branch convey different evidence about what was searched.

## 8.2.5.4 Try it when a rare identifier loses at fusion

A rightfully readable exact-ID result appears at rank one in lexical search only. A generic handbook chunk appears near the top in both branches and wins by RRF. The user explicitly requested that ID. How should the retrieval path handle it?

**Worked answer.** Resolve the exact ID within the trusted tenant and revision scope and preserve it when the task requires it. Let the ranked search provide supporting evidence for any remaining part of the question. Record which constraints selected the exact match so you can evaluate the fused candidates separately. When the user gives no exact ID, Guide may want one more pass that reads each competing question and passage together.

## Sources

- Apache Lucene 10.3.1 documents BM25's term-frequency saturation, length normalization, and term rarity weighting. [BM25Similarity](https://lucene.apache.org/core/10_3_1/core/org/apache/lucene/search/similarities/BM25Similarity.html)
- Cormack, Clarke, and Büttcher, 2009. Introduces the rank-fusion formula and evaluates it across retrieval systems. [Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)

Verified on: 2026-12-28
